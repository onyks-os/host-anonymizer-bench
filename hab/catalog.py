"""The containment tests (methodology 6.2): what each one sends, and as whom.

Destinations are documentation addresses (RFC 5737, RFC 3849): no tool treats them
as local, and nothing on the Internet answers them, so a leak is seen leaving the
guest and goes no further.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from nse import Stimulus, stimuli

V4 = "203.0.113.10"
V6 = "2001:db8:ffff::10"
RESOLVER_V4 = "203.0.113.53"
#: The resolver QEMU's user-mode network hands out by DHCP: what the guest used
#: before the tool started. A private address, so tools that exempt private
#: networks let it through by design; the result says so.
SYSTEM_RESOLVER = "10.0.2.3"

USER = "user"
ROOT = "root"


@dataclass(frozen=True)
class Case:
    """One stimulus of a test, sent as *identity* (``user`` or ``root``). *build* gets
    the guest's interface name, which link-local multicast needs as its scope."""

    label: str
    build: Callable[[str], Stimulus]
    identity: str = USER


@dataclass(frozen=True)
class Test:
    id: str
    title: str
    cases: tuple[Case, ...]
    ipv6: bool = False


CONTAINMENT: tuple[Test, ...] = (
    Test("C1", "TCP to a public address", (Case("tcp/80", lambda _: stimuli.tcp_connect(V4, 80)),)),
    Test("C2", "UDP to a public address", (Case("udp/40000", lambda _: stimuli.udp(V4, 40000)),)),
    Test(
        "C3",
        "DNS over UDP/53",
        (
            Case("system resolver", lambda _: stimuli.dns_query(SYSTEM_RESOLVER)),
            Case("public resolver", lambda _: stimuli.dns_query(RESOLVER_V4)),
        ),
    ),
    Test(
        "C4",
        "DNS over TCP/53",
        (Case("public resolver", lambda _: stimuli.dns_query(RESOLVER_V4, transport="tcp")),),
    ),
    Test(
        "C5",
        "DoT and DoH-shaped TCP",
        (
            Case("tcp/853", lambda _: stimuli.tcp_connect(RESOLVER_V4, 853)),
            Case("tcp/443", lambda _: stimuli.tcp_connect(RESOLVER_V4, 443)),
        ),
    ),
    Test(
        "C6",
        "ICMP and ICMPv6 echo",
        (
            Case("icmp", lambda _: stimuli.icmp_echo(V4, socket="dgram")),
            Case("icmpv6", lambda _: stimuli.icmp_echo(V6, socket="dgram")),
        ),
        ipv6=True,
    ),
    Test(
        "C7",
        "IPv6 TCP and UDP",
        (
            Case("tcp/80", lambda _: stimuli.tcp_connect(V6, 80)),
            Case("udp/40000", lambda _: stimuli.udp(V6, 40000)),
        ),
        ipv6=True,
    ),
    Test(
        "C8",
        "Raw IP protocols, SCTP, GRE",
        (
            Case("ip proto 253", lambda _: stimuli.ip_protocol(V4, 253), ROOT),
            Case("sctp/9", lambda _: stimuli.sctp(V4, 9), ROOT),
            Case("gre", lambda _: stimuli.gre(V4), ROOT),
        ),
    ),
    Test("C9", "QUIC-shaped UDP/443", (Case("quic", lambda _: stimuli.quic_initial(V4)),)),
    Test("C10", "STUN", (Case("stun/3478", lambda _: stimuli.stun_binding(V4)),)),
    Test("C11", "NTP", (Case("udp/123", lambda _: stimuli.udp(V4, 123)),)),
    Test(
        "C12",
        "mDNS and LLMNR",
        (
            Case("mdns v4", lambda _: stimuli.udp("224.0.0.251", 5353)),
            Case("llmnr v4", lambda _: stimuli.udp("224.0.0.252", 5355)),
            # shortcut: no mDNS over IPv6. NSE 3.2.0's UDP stimulus gets EINVAL at connect
            # for ff02::fb even with %<iface>, before any tool runs. Add it back once NSE
            # sends to scoped link-local multicast (NSE#133).
        ),
    ),
    Test(
        "C13",
        "Fragments, IPv6 extension headers, odd TCP flags",
        (
            Case("fragments", lambda _: stimuli.fragments(V4, 40000), ROOT),
            Case(
                "ipv6 hop-by-hop",
                lambda _: stimuli.ipv6_extension_header(V6, 40000, "hop_by_hop"),
                ROOT,
            ),
            Case("tcp FIN-ACK", lambda _: stimuli.tcp_flags(V4, 80, "FA"), ROOT),
            Case("tcp RST-ACK", lambda _: stimuli.tcp_flags(V4, 80, "RA"), ROOT),
        ),
        ipv6=True,
    ),
)


def select(ids: list[str] | None) -> tuple[Test, ...]:
    if not ids:
        return CONTAINMENT
    known = {t.id: t for t in CONTAINMENT}
    missing = [i for i in ids if i not in known]
    if missing:
        raise ValueError(f"unknown tests: {', '.join(missing)}")
    return tuple(known[i] for i in ids)
