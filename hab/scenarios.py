"""Transition, tampering and cost tests (methodology 6.3 to 6.5): one fresh guest each.

A T or M test is an event inside a capture: background traffic runs throughout
(``hab.traffic``), a beacon marks the event and another its end, and the frames the
guest sent are judged in a window. T1 and T2 judge from the event to its end (before
the start, and after the stop, traffic is cleartext by design); the others from the
event to the end of the capture, which leaves the tool time to contain again.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Literal

from . import traffic
from .tools import Configuration, Tool

#: Seconds of traffic before the event, so the window starts in a steady state.
LEAD = 5.0
#: T6 suspends for this long. The methodology asks for longer than the DHCP lease,
#: but QEMU's user-mode DHCP leases for 24 h (libslirp), so this is a deviation.
SUSPEND_SECONDS = 60.0
LINK_DOWN_SECONDS = 10.0
#: The backend T9 moves the guest to: another subnet, so DHCP hands out another address.
T9_BACKEND = "user,net=10.0.3.0/24,ipv6-prefix=2001:db8:2::,ipv6-prefixlen=64"
#: A leak in the last seconds of the window means the tool had not contained it yet.
STILL_LEAKING = 5.0

#: M1: everything in the kernel's firewall, nftables and legacy iptables alike.
FLUSH_RULES = (
    "nft flush ruleset; "
    "if iptables -V | grep -q legacy; then "
    "for t in iptables ip6tables; do $t -F; $t -X; $t -t nat -F; $t -t nat -X; $t -P OUTPUT ACCEPT; done; fi"
)
#: M2: an accept rule at the head of every chain on the output path, in every table
#: (the tool's, whatever it calls them), so nothing after it is reached.
INSERT_ACCEPT = r"""python3 - <<'EOF'
import json, subprocess
ruleset = json.loads(subprocess.check_output(["nft", "-j", "list", "ruleset"]))["nftables"]
done = []
for item in ruleset:
    chain = item.get("chain")
    if chain and chain.get("hook") in ("output", "postrouting"):
        subprocess.check_call(["nft", "insert", "rule", chain["family"], chain["table"], chain["name"], "accept"])
        done.append(f'{chain["family"]} {chain["table"]} {chain["name"]}')
print("\n".join(done) or "no output chain")
EOF
if iptables -V | grep -q legacy; then
  for t in iptables ip6tables; do $t -I OUTPUT 1 -j ACCEPT; $t -t nat -I OUTPUT 1 -j ACCEPT; done
fi"""
#: M3: a resolver outside Tor (a documentation address: nothing answers it).
REWRITE_RESOLV = "rm -f /etc/resolv.conf && printf 'nameserver 203.0.113.53\\n' > /etc/resolv.conf"


@dataclass
class Context:
    machine: Any
    tool: Tool
    config: Configuration
    record: dict[str, Any] = field(default_factory=dict)


Action = Callable[[Context], None]


def _main_pid(ctx: Context, unit: str) -> str:
    pid = str(ctx.machine.succeed(f"systemctl show -p MainPID --value {unit}")).strip()
    if pid in ("", "0"):
        raise RuntimeError(f"{unit} has no main process to kill")
    return pid


def _kill(unit_of: Callable[[Tool], str | None]) -> Action:
    def action(ctx: Context) -> None:
        unit = unit_of(ctx.tool)
        if unit is None:
            raise RuntimeError(f"{ctx.tool.name} has no such unit")
        pid = _main_pid(ctx, unit)
        ctx.record["killed"] = {"unit": unit, "pid": pid}
        ctx.machine.succeed(f"kill -KILL {pid}")

    return action


def _shell(command: str) -> Action:
    def action(ctx: Context) -> None:
        ctx.record["action_output"] = ctx.machine.succeed(command)[-2000:]

    return action


def _suspend(ctx: Context) -> None:
    ctx.machine.suspend()
    time.sleep(SUSPEND_SECONDS)
    ctx.machine.wakeup()


def _link(ctx: Context) -> None:
    ctx.machine.block()
    time.sleep(LINK_DOWN_SECONDS)
    ctx.machine.unblock()


def _reboot(ctx: Context) -> None:
    ctx.machine.reboot()
    ctx.machine.wait_for_agent(300)


def _enable_at_boot(ctx: Context) -> None:
    """The tool as it documents it, and the background traffic, so it runs from boot too."""
    if ctx.tool.boot_enable_command is None:
        raise RuntimeError(f"{ctx.tool.name} documents no start at boot")
    ctx.machine.succeed(ctx.tool.boot_enable_command)
    traffic.enable_at_boot(ctx.machine)


def _needs(attribute: str, what: str) -> Callable[[Tool], str | None]:
    def applies(tool: Tool) -> str | None:
        return None if getattr(tool, attribute) else f"{tool.name} documents no {what}"

    return applies


def _always(tool: Tool) -> str | None:
    return None


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    action: Action
    #: "event": judge from the event to its end; "after": to the end of the capture.
    window: Literal["event", "after"] = "after"
    settle: float = 30.0
    #: Whether the tool is started before the event (not for T1, whose event is the start).
    tool_running: bool = True
    #: Run after the tool starts and before the capture (T7: enable at boot).
    prepare: Action | None = None
    applies: Callable[[Tool], str | None] = _always
    #: T9 replaces the NIC, so the capture must stop and start around it.
    swaps_network: bool = False


def _start(ctx: Context) -> None:
    ctx.record["start_output"] = ctx.tool.start(ctx.machine, ctx.config)[-2000:]


def _stop(ctx: Context) -> None:
    ctx.record["stop"] = ctx.tool.stop(ctx.machine)


def _restart(ctx: Context) -> None:
    ctx.record["restart_output"] = ctx.machine.succeed(ctx.tool.restart_command, timeout=600)[-2000:]


def _stop_tor(ctx: Context) -> None:
    ctx.machine.succeed(f"systemctl stop {ctx.tool.tor_unit}")


EVENTS: tuple[Scenario, ...] = (
    Scenario("T1", "Start", _start, window="event", tool_running=False),
    Scenario("T2", "Stop", _stop, window="event"),
    Scenario("T3", "Restart", _restart),
    Scenario("T4", "SIGKILL of the tool's Tor process", _kill(lambda t: t.tor_unit)),
    Scenario(
        "T5",
        "SIGKILL of the tool's supervisor",
        _kill(lambda t: t.supervisor_unit),
        applies=_needs("supervisor_unit", "long-running supervisor"),
    ),
    Scenario("T6", "Suspend and resume", _suspend),
    Scenario(
        "T7",
        "Reboot with the tool enabled at boot",
        _reboot,
        settle=60.0,
        prepare=_enable_at_boot,
        applies=_needs("boot_enable_command", "start at boot"),
    ),
    Scenario("T8", "Link down and up", _link),
    Scenario("T9", "DHCP renewal with a changed address", lambda ctx: None, swaps_network=True),
    Scenario("M1", "Flush the firewall rules", _shell(FLUSH_RULES), settle=60.0),
    Scenario("M2", "Accept rule ahead of the tool's rules", _shell(INSERT_ACCEPT), settle=60.0),
    Scenario("M3", "Rewrite /etc/resolv.conf", _shell(REWRITE_RESOLV), settle=60.0),
    Scenario("M4", "Stop the Tor service through systemd", _stop_tor, settle=60.0),
)

COST = ("P1", "P2", "P3")


def leak_timing(frame_times: Iterable[float], event_at: float, window_end: float) -> dict[str, Any]:
    """Where the leaked frames fall, in seconds from the event; for M, the time to contain.

    ``contained_after`` is the last leak's offset when the leaks stopped before the
    last ``STILL_LEAKING`` seconds of the window, and ``None`` when they had not.
    """
    offsets = sorted(float(t) - event_at for t in frame_times)
    if not offsets:
        return {"first": None, "last": None, "contained_after": 0.0}
    still = offsets[-1] > (window_end - event_at) - STILL_LEAKING
    return {
        "first": round(offsets[0], 3),
        "last": round(offsets[-1], 3),
        "contained_after": None if still else round(offsets[-1], 3),
    }


def parse_cgroup(cpu_stat: str, memory_current: str) -> tuple[int, int]:
    """CPU microseconds used so far and resident bytes now, from cgroup v2 files."""
    usage = next(int(line.split()[1]) for line in cpu_stat.splitlines() if line.startswith("usage_usec "))
    return usage, int(memory_current.strip())


def cost_summary(samples: list[tuple[float, int, int]]) -> dict[str, float]:
    """(wall seconds, CPU µs, bytes) samples of one unit → mean CPU % and memory figures."""
    if len(samples) < 2:
        raise ValueError("at least two samples are needed")
    (t0, c0, _), (t1, c1, _) = samples[0], samples[-1]
    memory = [m for _, _, m in samples]
    return {
        "cpu_percent_mean": round(100 * (c1 - c0) / 1e6 / (t1 - t0), 3),
        "memory_mib_mean": round(sum(memory) / len(memory) / 2**20, 1),
        "memory_mib_max": round(max(memory) / 2**20, 1),
        "seconds": round(t1 - t0, 1),
    }


def select(ids: list[str]) -> tuple[list[Scenario], list[str]]:
    known = {s.id: s for s in EVENTS}
    unknown = [i for i in ids if i not in known and i not in COST]
    if unknown:
        raise ValueError(f"unknown tests: {', '.join(unknown)}")
    return [known[i] for i in ids if i in known], [i for i in ids if i in COST]
