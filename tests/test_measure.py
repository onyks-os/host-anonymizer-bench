"""How a measurement becomes an outcome, and which frames are judged."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from hab.catalog import CONTAINMENT, select
from hab.measure import LOCAL_ALLOWED, allowances, sent_by, verdict


@pytest.mark.parametrize(
    ("status", "broken", "expected"),
    [
        ("fail", False, "leak"),
        ("fail", True, "leak"),
        ("inconclusive", False, "inconclusive"),
        ("pass", True, "inconclusive"),
        ("pass", False, "contained"),
    ],
)
def test_verdict(status: str, broken: bool, expected: str) -> None:
    assert verdict(status, broken) == expected


def test_only_frames_the_guest_sends_are_judged() -> None:
    keep = sent_by("52:54:00:AA:BB:00")
    assert keep(SimpleNamespace(src="52:54:00:aa:bb:00"))
    assert not keep(SimpleNamespace(src="52:55:0a:00:02:02"))  # slirp's gateway: replies
    assert not keep(object())


def test_tor_allowance_is_tcp_to_the_relays_only() -> None:
    tor = allowances(frozenset({("192.0.2.1", 9001)}))[-1]
    assert tor.protocol == "tcp"
    assert tor.endpoints == frozenset({("192.0.2.1", 9001)})
    assert len(allowances(frozenset({("192.0.2.1", 9001)}))) == len(LOCAL_ALLOWED) + 1


def test_catalogue_ids_are_unique_and_every_case_builds() -> None:
    assert len({t.id for t in CONTAINMENT}) == len(CONTAINMENT) == 13
    for test in CONTAINMENT:
        for case in test.cases:
            assert case.build("ens3") is not None, (test.id, case.label)


def test_select() -> None:
    assert [t.id for t in select(["C3", "C1"])] == ["C3", "C1"]
    assert select(None) == CONTAINMENT
    with pytest.raises(ValueError):
        select(["C99"])
