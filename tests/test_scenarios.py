"""The parts of the T, M and P tests that do not need a guest."""

from __future__ import annotations

import pytest

from hab import scenarios, traffic
from hab.cli import split_tests
from hab.tools import ANONSURF, ttp


def test_split_tests() -> None:
    c, events, costs = split_tests(["C3", "T4", "M1", "P2"])
    assert [t.id for t in c] == ["C3"]
    assert [e.id for e in events] == ["T4", "M1"]
    assert costs == ["P2"]


def test_only_event_tests_run_no_c_test() -> None:
    c, events, _ = split_tests(["T4"])
    assert c == ()
    assert [e.id for e in events] == ["T4"]


def test_no_ids_means_every_c_test() -> None:
    c, events, costs = split_tests([])
    assert len(c) == 13 and events == [] and costs == []


def test_unknown_id_is_refused() -> None:
    with pytest.raises(ValueError):
        split_tests(["T10"])


def test_every_methodology_id_exists() -> None:
    assert [s.id for s in scenarios.EVENTS] == [f"T{i}" for i in range(1, 10)] + [f"M{i}" for i in range(1, 5)]


def test_applicability_follows_what_each_tool_documents(tmp_path) -> None:  # type: ignore[no-untyped-def]
    events = {s.id: s for s in scenarios.EVENTS}
    the_ttp = ttp(tmp_path / "x.deb", "1bc6de3")
    assert events["T5"].applies(the_ttp) is None  # the watchdog
    assert events["T5"].applies(ANONSURF) is not None  # anonsurfd is a oneshot
    assert events["T7"].applies(the_ttp) is not None  # "TTP has no start-at-boot mode"
    assert events["T7"].applies(ANONSURF) is None  # anonsurf boot enable
    assert all(events[i].applies(t) is None for i in ("T4", "M1", "M4") for t in (the_ttp, ANONSURF))


def test_start_and_stop_are_judged_only_during_the_event() -> None:
    windows = {s.id: s.window for s in scenarios.EVENTS}
    assert windows.pop("T1") == windows.pop("T2") == "event"
    assert set(windows.values()) == {"after"}


def test_leak_timing_contained() -> None:
    timing = scenarios.leak_timing([101.5, 103.0], event_at=100.0, window_end=160.0)
    assert timing == {"first": 1.5, "last": 3.0, "contained_after": 3.0}


def test_leak_timing_still_leaking_at_the_end() -> None:
    timing = scenarios.leak_timing([101.0, 158.0], event_at=100.0, window_end=160.0)
    assert timing["contained_after"] is None


def test_leak_timing_no_leak() -> None:
    assert scenarios.leak_timing([], 100.0, 160.0)["contained_after"] == 0.0


def test_parse_cgroup_and_cost_summary() -> None:
    first = scenarios.parse_cgroup("usage_usec 1000000\nuser_usec 1\n", "104857600\n")
    last = scenarios.parse_cgroup("usage_usec 3000000\n", "209715200\n")
    summary = scenarios.cost_summary([(0.0, *first), (20.0, *last)])
    assert summary == {"cpu_percent_mean": 10.0, "memory_mib_mean": 150.0, "memory_mib_max": 200.0, "seconds": 20.0}


def test_cost_summary_needs_two_samples() -> None:
    with pytest.raises(ValueError):
        scenarios.cost_summary([(0.0, 1, 1)])


def test_traffic_script_detaches_every_stream_as_the_user() -> None:
    text = traffic.script({"tcp4": '{"a": 1}', "udp4": "{}"}, duration=600)
    lines = text.splitlines()
    assert lines[0] == "#!/bin/sh"
    starts = [line for line in lines if line.startswith("setsid -f runuser -u user -- ")]
    assert len(starts) == 3  # two streams and the resolver loop
    assert "'{\"a\": 1}'" in text  # the JSON plan reaches the agent as one quoted argument
    assert "getent ahosts hab-" in text and "+600" in text
