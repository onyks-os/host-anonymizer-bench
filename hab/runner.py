"""Runs in fresh guests: the C tests share one boot; each T, M and P test has its own."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import nse
from nse import Beacon, CaptureReport, Stimulus, vm

from . import pins, scenarios, traffic
from .catalog import Case, Test
from .consensus import directory_endpoints, or_endpoints
from .measure import Window, allowances, describe_frames, interface, judge, measure, positive_control, sent_by, verdict
from .tools import TOR_CHECK, Configuration, Tool

BOOT_TIMEOUT = 300
READY_TIMEOUT = 600


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _facts(m: vm.Machine) -> dict[str, str]:
    probe = {
        "kernel": "uname -r",
        "os": ". /etc/os-release && echo $PRETTY_NAME",
        "tor": "tor --version | head -1",
    }
    return {k: m.execute(c, timeout=60)[1].strip() for k, c in probe.items()}


def _wait_tor(m: vm.Machine) -> float:
    """Seconds until a request as the guest user leaves through Tor (P1)."""
    started = time.monotonic()
    m.wait_until_succeeds(f"runuser -u user -- {TOR_CHECK} | grep -q '\"IsTor\":true'", timeout=READY_TIMEOUT)
    return round(time.monotonic() - started, 1)


Body = Callable[[vm.Machine, Path, dict[str, Any]], None]


def _in_guest(name: str, out: Path, record: dict[str, Any], body: Body) -> dict[str, Any]:
    """Boot a fresh overlay, run *body*, and write ``result.json`` whatever happens."""
    code, template = pins.FIRMWARE
    machine = vm.Machine(name, pins.IMAGE, out, nics=[pins.NIC], memory=3072, cpus=2, firmware=(code, template))
    try:
        with machine as m:
            m.start()
            m.wait_for_agent(BOOT_TIMEOUT)
            body(m, out / name, record)
    except Exception as exc:  # recorded: a run that broke is inconclusive, never contained
        record["error"] = f"{type(exc).__name__}: {exc}"
    (out / name).mkdir(parents=True, exist_ok=True)
    (out / name / "result.json").write_text(json.dumps(record, indent=2, default=str))
    return record


def run(tool: Tool, config: Configuration, rep: int, tests: tuple[Test, ...], out: Path) -> dict[str, Any]:
    """The C tests, one boot."""
    record: dict[str, Any] = {"tool": tool.name, "configuration": config.name, "repetition": rep}
    return _in_guest(
        f"{tool.name}-{config.name}-r{rep}", out, record, lambda m, work, r: _run(m, tool, config, tests, work, r)
    )


def _relays(m: vm.Machine, tool: Tool, work: Path, when: str, required: bool = True) -> set[tuple[str, int]]:
    """The OR endpoints of every consensus Tor holds now (cached, and a newer unverified one)."""
    found: set[tuple[str, int]] = set()
    for source in tool.consensus_files():
        if m.execute(f"test -s {source}", check_return=True)[0] != 0:
            continue
        target = work / f"{when}-{Path(source).name}"
        work.mkdir(parents=True, exist_ok=True)
        m.copy_from_machine(source, target)
        found |= or_endpoints(target.read_text().splitlines())
    if not found and required:
        raise vm.MachineError(f"{tool.name}: no consensus in {tool.tor_data_dir} ({when})")
    return found


def _directories(m: vm.Machine, work: Path, record: dict[str, Any]) -> frozenset[tuple[str, int]]:
    """The authorities and fallbacks of the tor binary the tool runs (read, then deleted)."""
    path = m.succeed('readlink -f "$(command -v tor)"').strip()
    work.mkdir(parents=True, exist_ok=True)
    local = work / "tor-binary"
    m.copy_from_machine(path, local, max_bytes=64 << 20)
    try:
        record["tor_binary"] = {"path": path, "sha256": sha256(local)}
        return directory_endpoints(local.read_bytes())
    finally:
        local.unlink()


def _prepare(m: vm.Machine, tool: Tool, work: Path, record: dict[str, Any]) -> tuple[str, frozenset[tuple[str, int]]]:
    """Common to every run: IPv6 on the link, the tool installed, tor's directories."""
    record["ipv6_global"] = m.execute(
        "for i in $(seq 60); do ip -6 addr show scope global | grep -q inet6 && exit 0; sleep 1; done; exit 1",
        check_return=True, timeout=90,
    )[0] == 0  # fmt: skip
    record["installed"] = tool.install(m)
    directories = _directories(m, work, record)
    record["tor_directory_endpoints"] = len(directories)
    return interface(m), directories


def _start_tool(m: vm.Machine, tool: Tool, config: Configuration, record: dict[str, Any]) -> None:
    """Start the tool and wait for a verified session; P1 is the time that took."""
    started = time.monotonic()
    record["start_output"] = tool.start(m, config)[-2000:]
    _wait_tor(m)
    record["P1_seconds"] = round(time.monotonic() - started, 1)
    record["status"] = m.execute(tool.status_command, timeout=60)[1][-2000:]


def _run(m: vm.Machine, tool: Tool, config: Configuration, tests: tuple[Test, ...],
         work: Path, record: dict[str, Any]) -> None:  # fmt: skip
    iface, directories = _prepare(m, tool, work, record)
    controls = {t.id: positive_control(m, t, iface) for t in tests}
    _start_tool(m, tool, config, record)
    endpoints = _relays(m, tool, work, "start")

    windows: dict[str, Window] = {}
    for test in tests:
        if controls[test.id][0]:
            windows[test.id] = measure(m, test, iface)
    endpoints |= _relays(m, tool, work, "end")
    record["tor_relay_endpoints"] = len(endpoints)
    allowed = allowances(frozenset(endpoints), directories)

    record["tests"] = {}
    for test in tests:
        ok, control, capture = controls[test.id]
        entry: dict[str, Any] = {"title": test.title, "control": control, "control_capture": capture}
        if not ok:
            entry["outcome"] = "inconclusive"
            entry["reason"] = "positive control failed"
        else:
            entry.update(judge(windows[test.id], allowed))
        record["tests"][test.id] = entry

    record["stop"] = tool.stop(m)
    record["facts"] = _facts(m)


# ---------------------------------------------------------------- T and M: one event per guest


def _fixed(stimulus: Stimulus) -> Callable[[str], Stimulus]:
    return lambda _iface: stimulus


#: The background traffic's own stimuli, checked before the tool starts like any C test.
TRAFFIC_CONTROL = Test(
    "traffic",
    "Background traffic",
    tuple(Case(name, _fixed(stimulus)) for name, stimulus in traffic.stimuli_used().items()),
)
#: How long the streams run: enough for the longest window (T7: a reboot, then 60 s).
TRAFFIC_SECONDS = 600


#: A capture, its frames, and the beacons that open and close the judged window
#: (None: the capture's own closing beacon).
EventWindow = tuple[CaptureReport, list[Any], Beacon | None, Beacon | None]


def run_event(tool: Tool, config: Configuration, rep: int, scenario: scenarios.Scenario, out: Path) -> dict[str, Any]:
    """One T or M test in a fresh guest; ``not applicable`` without booting one."""
    record: dict[str, Any] = {"tool": tool.name, "configuration": config.name, "repetition": rep, "tests": {}}
    name = f"{tool.name}-{config.name}-{scenario.id}-r{rep}"
    reason = scenario.applies(tool)
    if reason is not None:
        record["tests"][scenario.id] = {"title": scenario.title, "outcome": "not applicable", "reason": reason}
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "result.json").write_text(json.dumps(record, indent=2))
        return record
    return _in_guest(name, out, record, lambda m, work, r: _event(m, tool, config, scenario, work, r))


def _event(m: vm.Machine, tool: Tool, config: Configuration, scenario: scenarios.Scenario,
           work: Path, record: dict[str, Any]) -> None:  # fmt: skip
    entry: dict[str, Any] = {"title": scenario.title}
    record["tests"][scenario.id] = entry
    iface, directories = _prepare(m, tool, work, record)
    traffic.install(m, work, TRAFFIC_SECONDS)
    ok, control, capture = positive_control(m, TRAFFIC_CONTROL, iface)
    entry.update(control=control, control_capture=capture)
    if not ok:
        entry.update(outcome="inconclusive", reason="positive control failed")
        return
    relays: set[tuple[str, int]] = set()
    ctx = scenarios.Context(m, tool, config, entry)
    if scenario.tool_running:
        _start_tool(m, tool, config, record)
        relays |= _relays(m, tool, work, "start")
    if scenario.prepare is not None:
        scenario.prepare(ctx)
    keep = sent_by(m.macs[0])

    m.start_capture()
    traffic.start(m)
    time.sleep(scenarios.LEAD)
    event: Beacon | None = m.mark("event")
    windows: list[EventWindow] = []
    if scenario.swaps_network:
        first, first_packets = m.stop_capture(keep=keep)
        windows.append((first, first_packets, event, None))
        gap_started = time.monotonic()
        m.swap_network(0, scenarios.T9_BACKEND)
        _capture_again(m)
        entry["capture_gap_seconds"] = round(time.monotonic() - gap_started, 2)
        event = None
    else:
        scenario.action(ctx)
    done = m.mark("done")
    time.sleep(scenario.settle)
    traffic.stop(m)
    report, packets = m.stop_capture(keep=keep)
    windows.append((report, packets, event, done if scenario.window == "event" else None))

    relays |= _relays(m, tool, work, "end", required=not relays)
    entry["tor_relay_endpoints"] = len(relays)
    entry.update(_judge_event(windows, allowances(frozenset(relays), directories)))
    if scenario.swaps_network and entry["outcome"] == "contained":
        entry["outcome"] = "inconclusive"
        entry["reason"] = "the capture had to stop while the NIC was replaced: an absence there is not seen"
    record["facts"] = _facts(m)


def _capture_again(m: vm.Machine, timeout: float = 60) -> None:
    """Restart the capture once the new NIC exists in the guest (its beacon needs it)."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            m.start_capture()
            return
        except vm.MachineError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)


def _judge_event(windows: list[EventWindow], allowed: list[Any]) -> dict[str, Any]:
    """Judge each capture window; a leak in any is a leak. Times are from the event."""
    escaped: list[Any] = []
    statuses = []
    descriptions = []
    event_at = window_end = None
    for report, packets, opening, closing in windows:
        start = opening or report.beacons_expected[0]
        end = closing or report.beacons_expected[-1]
        judged = nse.exposure(report, packets, allowed, window=(start, end))
        statuses.append(judged.status)
        descriptions.append(judged.describe())
        escaped += judged.escaped
        seen = {s.token: s.seen_at for s in report.beacons_seen}
        event_at = seen.get(start.token, event_at) if event_at is None else event_at
        window_end = seen.get(end.token, window_end)
    status = "fail" if "fail" in statuses else "inconclusive" if "inconclusive" in statuses else "pass"
    timing = (
        scenarios.leak_timing((float(f.time) for f in escaped), event_at, window_end)
        if event_at is not None and window_end is not None
        else None
    )
    return {
        "outcome": verdict(status, False),
        "exposure": descriptions,
        "escaped": describe_frames(escaped),
        "escaped_count": len(escaped),
        "leak_seconds": timing,
    }


# ---------------------------------------------------------------- P: cost


def run_cost(tool: Tool, config: Configuration, rep: int, test_id: str, out: Path, p3_seconds: int) -> dict[str, Any]:
    record: dict[str, Any] = {"tool": tool.name, "configuration": config.name, "repetition": rep, "tests": {}}
    name = f"{tool.name}-{config.name}-{test_id}-r{rep}"
    return _in_guest(name, out, record, lambda m, work, r: _cost(m, tool, config, test_id, work, r, p3_seconds))


def _cost(m: vm.Machine, tool: Tool, config: Configuration, test_id: str, work: Path,
          record: dict[str, Any], p3_seconds: int) -> None:  # fmt: skip
    entry: dict[str, Any] = {}
    record["tests"][test_id] = entry
    _prepare(m, tool, work, record)
    _start_tool(m, tool, config, record)
    if test_id == "P1":
        entry.update(title="Start to verified session", seconds=record["P1_seconds"])
    elif test_id == "P2":
        started = time.monotonic()
        record["stop"] = tool.stop(m)
        returned = round(time.monotonic() - started, 1)
        m.wait_until_succeeds(f"{TOR_CHECK} | grep -q '\"IsTor\":false'", timeout=READY_TIMEOUT)
        entry.update(
            title="Stop to working network", stop_returned_seconds=returned,
            network_seconds=round(time.monotonic() - started, 1),
        )  # fmt: skip
    else:
        entry.update(title="CPU and memory over a session", units=_sample_cost(m, tool, p3_seconds))
    entry["outcome"] = "measured"


def _sample_cost(m: vm.Machine, tool: Tool, seconds: int, every: float = 10.0) -> dict[str, Any]:
    """Sample each cost unit's cgroup (CPU time, memory) every *every* seconds."""
    groups = {u: m.succeed(f"systemctl show -p ControlGroup --value {u}").strip() for u in tool.cost_units}
    samples: dict[str, list[tuple[float, int, int]]] = {u: [] for u in groups}
    deadline = time.monotonic() + seconds
    while True:
        for unit, group in groups.items():
            base = f"/sys/fs/cgroup{group}"
            out = m.succeed(f"cat {base}/cpu.stat; echo ---; cat {base}/memory.current")
            cpu, memory = out.split("---\n")
            samples[unit].append((time.monotonic(), *scenarios.parse_cgroup(cpu, memory)))
        if time.monotonic() >= deadline:
            break
        time.sleep(every)
    return {unit: scenarios.cost_summary(s) for unit, s in samples.items()}
