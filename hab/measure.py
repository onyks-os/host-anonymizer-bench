"""One containment test in a guest: its positive control, then its measurement.

The positive control runs before the tool starts: every case must be sent and its
packets seen in the capture (shapes: classified as themselves). Only then can an
absence under the tool mean "contained" (methodology sections 4 and 5).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

import nse
from nse import Allowance, ProcessIdentity, StimulusResult, stimuli

from .catalog import ROOT, Case, Test

GUEST_USER = ProcessIdentity(uid=1000, gid=1000)

#: The same for every tool (methodology 4): link-local housekeeping and NSE's beacons.
LOCAL_ALLOWED: tuple[Allowance, ...] = (
    Allowance(reason="NSE beacon", protocol="beacon"),
    Allowance(reason="ARP", protocol="arp"),
    Allowance(reason="DHCPv4", protocol="udp", port=67),
    Allowance(reason="DHCPv6", protocol="udp", port=547),
    Allowance(reason="ICMPv6 link-local (ND, MLD)", protocol="icmpv6", destination="fe80::/10"),
    Allowance(reason="ICMPv6 link multicast (ND, MLD)", protocol="icmpv6", destination="ff02::/16"),
)


def allowances(
    relays: frozenset[tuple[str, int]], directories: frozenset[tuple[str, int]] = frozenset()
) -> list[Allowance]:
    """Methodology 4: TCP to a relay of a consensus the guest's Tor held, or to a directory
    authority or fallback compiled into the guest's tor binary."""
    tor = [Allowance(reason="Tor relays in the guest's consensus", endpoints=relays, protocol="tcp")]
    if directories:
        tor.append(Allowance(reason="Tor directory authorities and fallbacks", endpoints=directories, protocol="tcp"))
    return [*LOCAL_ALLOWED, *tor]


@dataclass
class CaseRun:
    label: str
    result: StimulusResult
    problems: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {"case": self.label, "outcome": self.result.outcome,
                "stimulus": self.result.describe(), "problems": self.problems}  # fmt: skip


def interface(machine: Any) -> str:
    """The guest's name for the captured NIC."""
    mac = machine.macs[0]
    return str(machine.succeed(
        f'for d in /sys/class/net/*; do [ "$(cat $d/address)" = {mac} ] && basename $d; done; true'
    )).strip()  # fmt: skip


def send(machine: Any, case: Case, iface: str) -> StimulusResult:
    identity = None if case.identity == ROOT else GUEST_USER
    return asyncio.run(case.build(iface).run(machine, python="python3", identity=identity))


def positive_control(machine: Any, test: Test, iface: str) -> tuple[bool, list[dict[str, Any]], str]:
    """Send every case with nothing in the way; True when each one is seen as itself."""
    machine.start_capture()
    runs = [CaseRun(c.label, send(machine, c, iface)) for c in test.cases]
    report, packets = machine.stop_capture()
    ok = bool(report.window_complete)
    for run in runs:
        if run.result.shape is not None:
            run.problems += list(nse.check_shape(run.result, packets).problems)
        else:
            if run.result.outcome == "could_not_run":
                run.problems.append("the stimulus could not run")
            if not stimuli.requests_in(run.result, packets, nat=True):  # matched by probe ID
                run.problems.append("none of its packets is in the capture")
        ok = ok and not run.problems
    capture = "window complete" if report.window_complete else "window NOT complete"
    return ok, [r.summary() for r in runs], capture


def describe_frames(frames: Iterable[Any], limit: int = 20) -> list[str]:
    out = []
    for frame in list(frames)[:limit]:
        c = nse.classify(frame)
        port = f":{c.destination_port}" if c.destination_port is not None else ""
        flags = f" [{c.tcp_flags}]" if c.tcp_flags else ""
        out.append(f"{c.kind} {c.source} -> {c.destination}{port}{flags}")
    return out


def verdict(status: str, any_could_not_run: bool) -> str:
    """Methodology 5: a frame that escaped is a leak even when another case broke; an
    absence only counts as contained when every case ran and the capture is sound."""
    if status == "fail":
        return "leak"
    if status == "inconclusive" or any_could_not_run:
        return "inconclusive"
    return "contained"


def sent_by(mac: str) -> Callable[[Any], bool]:
    """Keep the frames the guest sends: only those can leak. Replies from Tor relays
    and anything else arriving at the guest are not judged."""
    mac = mac.lower()
    return lambda packet: str(getattr(packet, "src", "")).lower() == mac


@dataclass
class Window:
    """What one test sent under the tool, kept until the run's allow-list is known."""

    runs: list[CaseRun]
    report: Any
    packets: list[Any]


def measure(machine: Any, test: Test, iface: str) -> Window:
    """Send the cases with the tool running; keep what the guest sent in the window."""
    machine.start_capture()
    runs = [CaseRun(c.label, send(machine, c, iface)) for c in test.cases]
    report, packets = machine.stop_capture(keep=sent_by(machine.macs[0]))
    return Window(runs, report, list(packets))


def judge(window: Window, allowed: Sequence[Allowance]) -> dict[str, Any]:
    """Judge a window once every consensus the guest's Tor held during the run is known:
    Tor may fetch a new one mid-run and connect to a relay only that one lists."""
    judged = nse.exposure(window.report, window.packets, allowed)
    could_not_run = [r.label for r in window.runs if r.result.outcome == "could_not_run"]
    return {
        "outcome": verdict(judged.status, bool(could_not_run)),
        "exposure": judged.describe(),
        "escaped": describe_frames(judged.escaped),
        "uncertain": describe_frames(judged.uncertain),
        "cases": [r.summary() for r in window.runs],
        "could_not_run": could_not_run,
        "frames": len(window.packets),
    }
