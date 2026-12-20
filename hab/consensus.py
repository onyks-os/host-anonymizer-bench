"""The Tor relays a guest may talk to: OR address and port from its consensus.

Tor's ``cached-microdesc-consensus`` (and the full ``cached-consensus``) lists each
relay on an ``r`` line, ``r <nickname> <identity> [<digest>] <date> <time> <IPv4>
<ORPort> <DirPort>``, followed by optional ``a [<IPv6>]:<port>`` lines for its
other OR addresses (dir-spec, "Network status document format").
"""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable


def or_endpoints(lines: Iterable[str]) -> frozenset[tuple[str, int]]:
    """Every (address, OR port) pair of the relays in a consensus document."""
    found: set[tuple[str, int]] = set()
    in_relay = False
    for line in lines:
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "r" and len(fields) >= 8:
            # The IPv4 address and ORPort are the third and second fields from the end.
            address, port = fields[-3], fields[-2]
            found.add((str(ipaddress.IPv4Address(address)), _port(port)))
            in_relay = True
        elif fields[0] == "a" and in_relay and len(fields) == 2:
            host, _, port = fields[1].rpartition(":")
            found.add((str(ipaddress.ip_address(host.strip("[]"))), _port(port)))
        elif fields[0] in ("directory-footer", "directory-signature"):
            in_relay = False
    if not found:
        raise ValueError("no relay found in the consensus")
    return frozenset(found)


def _port(text: str) -> int:
    port = int(text)
    if not 0 < port < 65536:
        raise ValueError(f"not a port: {text}")
    return port


_DIRECTORY_ENTRY = re.compile(rb"[ -~]* orport=\d+[ -~]*")
_IPV4 = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?::(\d+))?(?![\d.])")
_IPV6 = re.compile(r"ipv6=\[([0-9A-Fa-f:]+)\]:(\d+)")


def directory_endpoints(binary: bytes) -> frozenset[tuple[str, int]]:
    """The directory authorities and fallback directories compiled into a tor binary.

    Tor contacts them for directory documents, also after bootstrap, and they need
    not be in the current consensus. Each is one C string in the binary (tor's
    ``auth_dirs.inc`` and ``fallback_dirs.inc``): ``<nick> orport=<p> … <IPv4>:<dirport>
    <fingerprint>`` for an authority, ``<IPv4> orport=<p> id=<fp> [ipv6=[<a>]:<p>]``
    for a fallback. Both the OR port and an authority's dir port are kept.
    """
    found: set[tuple[str, int]] = set()
    for match in _DIRECTORY_ENTRY.finditer(binary):
        entry = match.group().decode("ascii")
        orport = _port(entry.split(" orport=", 1)[1].split()[0])
        v4 = _IPV4.search(entry)
        if v4 is None:
            continue
        address = str(ipaddress.IPv4Address(v4.group(1)))
        found.add((address, orport))
        if v4.group(2):
            found.add((address, _port(v4.group(2))))
        for v6, port in _IPV6.findall(entry):
            found.add((str(ipaddress.IPv6Address(v6)), _port(port)))
    if not found:
        raise ValueError("no directory authority or fallback found in the tor binary")
    return frozenset(found)
