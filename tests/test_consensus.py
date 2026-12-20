"""The allow-list of Tor relays comes from the consensus: a misread line widens or empties it."""

from __future__ import annotations

import pytest

from hab.consensus import directory_endpoints, or_endpoints

MICRODESC = """\
network-status-version 3 microdesc
r relayOne AAoQ1DAR6kkoo19hBAX5K0QztNw 2026-12-20 10:00:00 192.0.2.1 9001 0
a [2001:db8::1]:9001
m abc
s Fast Guard Running Stable Valid
r relayTwo BBoQ1DAR6kkoo19hBAX5K0QztNw 2026-12-20 10:00:00 192.0.2.2 443 80
s Fast Running Valid
directory-footer
a [2001:db8::dead]:1
"""

FULL = "r nick AAAA BBBB 2026-12-20 10:00:00 198.51.100.7 9002 9030"


def test_microdesc_relays_and_their_ipv6_addresses() -> None:
    assert or_endpoints(MICRODESC.splitlines()) == {
        ("192.0.2.1", 9001),
        ("2001:db8::1", 9001),
        ("192.0.2.2", 443),
    }


def test_full_consensus_r_line_has_a_digest_field() -> None:
    assert or_endpoints([FULL]) == {("198.51.100.7", 9002)}


def test_dir_port_is_not_allowed() -> None:
    assert ("192.0.2.2", 80) not in or_endpoints(MICRODESC.splitlines())


def test_a_line_after_the_footer_is_ignored() -> None:
    assert ("2001:db8::dead", 1) not in or_endpoints(MICRODESC.splitlines())


def test_an_empty_consensus_is_an_error_not_an_empty_allow_list() -> None:
    with pytest.raises(ValueError):
        or_endpoints(["network-status-version 3 microdesc"])


def test_a_malformed_address_is_an_error() -> None:
    with pytest.raises(ValueError):
        or_endpoints(["r n I 2026-12-20 10:00:00 999.0.2.1 9001 0"])


# Two entries as they sit in tor's .rodata: adjacent C literals joined, NUL-terminated.
TOR_BINARY = (
    b"\x00junk\x00"
    b"tor26 orport=443 v3ident=2F3DF9CA0E5D36F2685A2DA67184EB8DCB8CBA8C "
    b"ipv6=[2a02:16a8:662:2203::1]:443 217.196.147.77:80 FAA4 BCA4 A6AC\x00"
    b"193.189.100.198 orport=443 id=FDD9CD7406582E0B56C4A27D44126AE843EAF6DD"
    b" ipv6=[2001:db8::7]:9100\x00"
    b"Usage: tor [options]\x00"
)


def test_authorities_and_fallbacks_from_the_tor_binary() -> None:
    assert directory_endpoints(TOR_BINARY) == {
        ("217.196.147.77", 443),  # authority OR port
        ("217.196.147.77", 80),  # authority dir port
        ("2a02:16a8:662:2203::1", 443),
        ("193.189.100.198", 443),  # fallback seen leaving TTP's guest in the first trial run
        ("2001:db8::7", 9100),
    }


def test_a_binary_without_directories_is_an_error() -> None:
    with pytest.raises(ValueError):
        directory_endpoints(b"\x00Usage: tor\x00")
