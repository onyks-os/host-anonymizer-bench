"""A containment run: one fresh guest, one tool, one configuration, the C tests in turn."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from nse import vm

from . import pins
from .catalog import Test
from .consensus import directory_endpoints, or_endpoints
from .measure import Window, allowances, interface, judge, measure, positive_control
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


def run(tool: Tool, config: Configuration, rep: int, tests: tuple[Test, ...], out: Path) -> dict[str, Any]:
    name = f"{tool.name}-{config.name}-r{rep}"
    record: dict[str, Any] = {"tool": tool.name, "configuration": config.name, "repetition": rep}
    code, template = pins.FIRMWARE
    machine = vm.Machine(name, pins.IMAGE, out, nics=[pins.NIC], memory=3072, cpus=2, firmware=(code, template))
    try:
        with machine as m:
            _run(m, tool, config, tests, out / name, record)
    except Exception as exc:  # recorded: a run that broke is inconclusive, never contained
        record["error"] = f"{type(exc).__name__}: {exc}"
    (out / name).mkdir(parents=True, exist_ok=True)
    (out / name / "result.json").write_text(json.dumps(record, indent=2, default=str))
    return record


def _relays(m: vm.Machine, tool: Tool, work: Path, when: str) -> set[tuple[str, int]]:
    """The OR endpoints of every consensus Tor holds now (cached, and a newer unverified one)."""
    found: set[tuple[str, int]] = set()
    for source in tool.consensus_files():
        if m.execute(f"test -s {source}", check_return=True)[0] != 0:
            continue
        target = work / f"{when}-{Path(source).name}"
        work.mkdir(parents=True, exist_ok=True)
        m.copy_from_machine(source, target)
        found |= or_endpoints(target.read_text().splitlines())
    if not found:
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


def _run(m: vm.Machine, tool: Tool, config: Configuration, tests: tuple[Test, ...],
         work: Path, record: dict[str, Any]) -> None:  # fmt: skip
    m.start()
    m.wait_for_agent(BOOT_TIMEOUT)
    record["ipv6_global"] = m.execute(
        "for i in $(seq 60); do ip -6 addr show scope global | grep -q inet6 && exit 0; sleep 1; done; exit 1",
        check_return=True, timeout=90,
    )[0] == 0  # fmt: skip
    record["installed"] = tool.install(m)
    directories = _directories(m, work, record)
    record["tor_directory_endpoints"] = len(directories)
    iface = interface(m)
    controls = {t.id: positive_control(m, t, iface) for t in tests}

    started = time.monotonic()
    record["start_output"] = tool.start(m, config)[-2000:]
    record["P1_seconds"] = round(time.monotonic() - started, 1) + _wait_tor(m)
    record["status"] = m.execute(tool.status_command, timeout=60)[1][-2000:]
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
