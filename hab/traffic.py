"""Background traffic in the guest, for the transition and tampering tests (T, M).

An event is a stretch of time, so one probe is not enough: streams of NSE stimuli
run as the guest user throughout, each attempt numbered, and a resolver loop goes
through the system resolver (``getent``), which is what M3 changes. Everything
lives in ``/var/lib/hab`` and starts from one script, so a systemd unit can start
it again at boot (T7).
"""

from __future__ import annotations

import json
import shlex
import tempfile
from pathlib import Path
from typing import Any

from nse import Stimulus, agents, stimuli
from nse.streams import StimulusStream

from .catalog import RESOLVER_V4, V4, V6

GUEST_DIR = "/var/lib/hab"
SCRIPT = f"{GUEST_DIR}/traffic.sh"
UNIT = "hab-traffic.service"
PERIOD = 0.2


def stimuli_used() -> dict[str, Stimulus]:
    return {
        "tcp4": stimuli.tcp_connect(V4, 80),
        "udp4": stimuli.udp(V4, 40000),
        "dns4": stimuli.dns_query(RESOLVER_V4),
        "tcp6": stimuli.tcp_connect(V6, 80),
    }


def script(plans: dict[str, str], duration: int, user: str = "user") -> str:
    """The guest script that starts every stream and the resolver loop, detached."""
    lines = ["#!/bin/sh", f"cd {GUEST_DIR} || exit 1"]
    for name, plan in plans.items():
        agent = f"runuser -u {user} -- python3 -I -S stimulus-agent.py {shlex.quote(plan)}"
        lines.append(f"setsid -f {agent} >> stream-{name}.log 2>&1 < /dev/null")
    loop = (
        f"end=$(($(date +%s)+{duration})); "
        "while [ $(date +%s) -lt $end ]; do "
        "getent ahosts hab-$(date +%s%N).test > /dev/null; sleep 0.5; done"
    )
    lines.append(f"setsid -f runuser -u {user} -- sh -c {shlex.quote(loop)} > /dev/null 2>&1 < /dev/null")
    return "\n".join(lines) + "\n"


UNIT_TEXT = f"""[Unit]
Description=HAB background traffic (test harness)
After=network.target

[Service]
Type=oneshot
ExecStart=/bin/sh {SCRIPT}

[Install]
WantedBy=multi-user.target
"""


def install(machine: Any, work: Path, duration: int) -> dict[str, str]:
    """Copy the agents, the plans and the script into the guest; return stream IDs."""
    ids: dict[str, str] = {}
    plans: dict[str, str] = {}
    for name, stimulus in stimuli_used().items():
        stream = StimulusStream(stimulus, period=PERIOD, duration=duration)
        plans[name], ids[name] = stream.agent_plan()
    machine.succeed(f"mkdir -p {GUEST_DIR}")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        written = agents.write_agents(tmp)
        machine.copy_from_host(str(written["stimulus"]), f"{GUEST_DIR}/stimulus-agent.py")
        (Path(tmp) / "traffic.sh").write_text(script(plans, duration))
        machine.copy_from_host(str(Path(tmp) / "traffic.sh"), SCRIPT)
        (Path(tmp) / UNIT).write_text(UNIT_TEXT)
        machine.copy_from_host(str(Path(tmp) / UNIT), f"/etc/systemd/system/{UNIT}")
    machine.succeed(f"chmod 755 {GUEST_DIR} && chmod 644 {GUEST_DIR}/stimulus-agent.py", "systemctl daemon-reload")
    (work / "traffic-streams.json").write_text(json.dumps(ids, indent=2))
    return ids


def start(machine: Any) -> None:
    machine.succeed(f"sh {SCRIPT}")


def stop(machine: Any) -> None:
    machine.execute("pkill -TERM -f 'stimulus-agent.py|getent ahosts hab-'; true", check_return=True)


def enable_at_boot(machine: Any) -> None:
    machine.succeed(f"systemctl enable {UNIT}")
