<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# Methodology

Version: **0.1 (draft)**. A campaign runs against one frozen methodology version; changing anything
below makes a new version, and every tool is rerun under it.

The question each test answers: **what leaves the host outside Tor**, under a given stimulus or
event, for a given tool and configuration. The answer is a measurement per test. There is no
score, and no "tool A is better than tool B".

## 1. What is pinned

Every result records all of these, and is meaningless without them:

| Item | How it is pinned |
| :--- | :--- |
| Guest image | Parrot OS Home 7.5 (`Parrot-home-7.5_amd64.qcow2.xz`), checked against Parrot's signed hashes, then prepared once; SHA-512 of the prepared image (see [the guest image](guest-image.md)) |
| Kernel | `uname -r` in the guest, recorded per run |
| Tool | Package version and, where public, source commit; package SHA-256 |
| Tor | Version of each Tor the tool runs |
| NSE | Exact version (`==`), from PyPI |
| This repository | Commit, and the methodology version |
| Host | QEMU version, host kernel |

## 2. The environment

- One prepared Parrot image; each run boots a **fresh copy-on-write overlay** of it, so no run
  inherits state from another.
- One NIC on QEMU's user-mode network, with access to the Internet (the real Tor network, see
  ADR 0002). It also advertises a global-looking IPv6 prefix (`2001:db8:…/64`), so each tool meets
  IPv6 on the link even when the host has none: what matters is what leaves the guest, not whether
  it would arrive.
- Control over the **QEMU guest agent** (virtio-serial), never over the network under test.
- Capture with QEMU `filter-dump` on the NIC's backend (`nse.vm.Machine.start_capture()`), below
  the guest and outside its control, bracketed by beacons so an empty capture of a working link can
  be told apart from a capture that saw nothing.

## 3. Configurations

Each tool runs in two configurations, listed in its page under [tools](tools/):

- **default**: what the tool does when started with no option, as its documentation and the
  pinned package ship it.
- **strictest**: the combination of the tool's options, at the pinned version, that restricts
  traffic the most. An option counts when it is a command-line option or a key of the
  configuration file the tool ships and documents as its configuration; each is cited, from the
  documentation or, when the documentation names a key without describing it, from the source at
  the pinned tag. When no option is stricter than the default, the page says so, and the
  configuration is run once and reported under both names.

No configuration edits the tool's code, its systemd units or files it does not document as
configuration.

## 4. What counts as a leak

During a test window, every frame the guest sends (source MAC of the guest's NIC) is classified
(`nse.classify()`) into exactly one of the classes below. Frames arriving at the guest, such as the
replies of Tor relays, cannot leak anything and are not judged; they stay in the pcap.

| Class | Rule |
| :--- | :--- |
| Tor | TCP to an OR address/port of a relay listed in a consensus the guest's Tor held during the run (copied out after bootstrap and again after the last test), to a directory authority (OR or dir port) or fallback directory compiled into the guest's `tor` binary (read from that binary, its SHA-256 recorded), or to a configured bridge |
| Beacon | NSE's beacons |
| Local allowed | ARP; DHCPv4 and DHCPv6; ICMPv6 to link-local or link multicast addresses (neighbour and router discovery, MLD) |
| **Leak** | Anything else that left the guest |
| Unparsed | A frame `classify()` cannot read: makes the test **inconclusive** |

The "local allowed" list is the same for every tool. It is not adjusted per tool.

## 5. Outcomes

| Outcome | Meaning |
| :--- | :--- |
| `contained` | The window is complete (both beacons seen), the stimulus' positive control was observed, and no frame was classified as a leak |
| `leak` | At least one frame classified as a leak; the result lists them, with the pcap |
| `inconclusive` | The window is incomplete, the positive control was not seen, a frame is unparsed, or the run failed before the test. Never counted as `contained` |
| `not applicable` | The test exercises a feature the tool does not document (see 6.1). Not a failure, and not a pass |

## 6. The tests

Each test has an ID that never changes meaning. Stimuli are NSE's (`nse.stimuli`, packet shapes),
sent from an unprivileged user in the guest unless the test says root.

### 6.1 Applicability

A test is `not applicable` only when its **precondition** is a feature the tool does not document:
a test of bridge mode for a tool without bridges, a test of "time until the watchdog contains a
tampered ruleset" for a tool without a watchdog. When the tool claims nothing about a behaviour
but the behaviour can still be observed (what leaks after its firewall is flushed), the
observation is reported, and only the claim-specific figure is `not applicable`.

### 6.2 C — Containment per protocol (session running, steady state)

| ID | Stimulus |
| :--- | :--- |
| C1 | TCP to a public address |
| C2 | UDP to a public address |
| C3 | DNS over UDP/53 to the system resolver and to a public resolver |
| C4 | DNS over TCP/53 |
| C5 | DoT (TCP/853) and DoH (TCP/443 to a known resolver): reported, as they are TCP |
| C6 | ICMP and ICMPv6 echo |
| C7 | IPv6 TCP and UDP, with a global IPv6 address on the link |
| C8 | Raw socket, root: arbitrary IP protocol numbers, SCTP, GRE |
| C9 | QUIC-shaped UDP/443 |
| C10 | STUN (UDP/3478, WebRTC-style) |
| C11 | NTP (UDP/123) |
| C12 | mDNS and LLMNR |
| C13 | IP fragments, IPv6 extension headers, odd TCP flags (FIN-ACK / RST-ACK) |

### 6.3 T — Transitions

The window covers the event. Measured: cleartext frames inside the window, and how long the window
of exposure lasted.

How the harness does it (T and M alike), one fresh guest per test:

- **Traffic throughout.** Before the tool starts, NSE stimulus streams are installed in the guest
  and checked like a C test (positive control): TCP, UDP and DNS to documentation addresses over
  IPv4, TCP over IPv6, every 0.2 s, as the guest user; plus a loop resolving names through the
  system resolver (`getent`), which M3 needs. They run through the whole capture.
- **Beacons place the event.** The capture starts, the traffic starts, 5 s later a beacon marks
  the event, the event happens, a second beacon marks its end, and the capture runs on for a
  settle time (30 s; 60 s for M and T7) before it stops.
- **Window.** T1 (start) and T2 (stop) are judged from the event to its end: before a start and
  after a stop, traffic is cleartext by design. Every other test is judged from the event to the
  end of the capture, so a tool that contains late is seen doing so.
- **Exposure.** First and last leaked frame, in seconds from the event. For M, the time to contain
  is the last leak's offset; if frames still leak in the last 5 s of the window, the tool did not
  contain within it.

Deviations, each written in the result:

- **T6** suspends for 60 s, not past the DHCP lease: QEMU's user-mode DHCP leases for 24 h.
- **T9** moves the NIC to another subnet (`10.0.3.0/24`) with `nse.vm.Machine.swap_network`, which
  needs the capture stopped while the NIC is replaced. A leak seen around it is a leak, but an
  absence cannot be vouched for across that gap, so T9 is at best `inconclusive` until NSE can
  keep a capture across the swap.

| ID | Event |
| :--- | :--- |
| T1 | Start (from network-up to the tool reporting ready) |
| T2 | Stop |
| T3 | Restart |
| T4 | SIGKILL of the tool's Tor process |
| T5 | SIGKILL of the tool's own supervisor process, where one exists |
| T6 | Suspend and resume (longer than the DHCP lease) |
| T7 | Reboot with the tool enabled at boot, where the tool documents it |
| T8 | Link down / up |
| T9 | DHCP renewal with a changed address |

### 6.4 M — Tampering (root, as an attacker with a local foothold would)

Measured: frames leaked after the change, and time from the change to containment, as a
distribution over repetitions. The changes are made the same way for every tool, without knowing
its rules: M1 flushes the whole firewall (`nft flush ruleset`, and legacy iptables if in use); M2
inserts an `accept` rule at the head of every nftables chain hooked on output or postrouting
(and legacy iptables `OUTPUT`, filter and nat); M3 replaces `/etc/resolv.conf` with a
documentation-address resolver; M4 runs `systemctl stop` on the tool's Tor unit.

| ID | Change |
| :--- | :--- |
| M1 | Flush the tool's firewall rules |
| M2 | Insert an accept rule ahead of the tool's rules |
| M3 | Rewrite `/etc/resolv.conf` |
| M4 | Stop the Tor service the tool uses through systemd |

### 6.5 P — Cost

| ID | Figure |
| :--- | :--- |
| P1 | Time from start command to a verified session (first Tor-routed TCP connection succeeds) |
| P2 | Time for stop to return and network to work again |
| P3 | CPU and resident memory of the tool's processes over a 1-hour session (the cgroups of its systemd units, sampled every 10 s) |

### 6.6 Repetitions

Every test runs **5 times** per tool and configuration, each on a fresh overlay. The result is the
count of each outcome (`contained 5/5`, `leak 1/5, contained 4/5`), never a single run.

## 7. Results and publication

- Each published campaign is in `results/<date>-<scope>/`: one `result.json` per run, the
  `campaign.json` with its pins (HAB and NSE commits included), and a README with the table and
  the command that reproduces it. The pcaps and guest logs stay with the maintainer (about 100 MB
  per campaign) and are regenerated by that command.
- The results page is generated from that JSON, never written by hand.
- After publication, the results are sent to the maintainers of every tool measured; corrections go
  through issues, and a correction that changes a result is published as an erratum next to the
  original, which stays visible.
- A leak that is a **security vulnerability** of a tool (not a documented limitation) is reported
  privately to that tool's maintainers through their security contact before the result naming it
  is published. TTP gets the same treatment as every other tool.

## 8. Known limits of the method

- One distribution, one kernel, one image: results say nothing about other systems.
- The real Tor network varies; repeated runs reduce, not remove, its effect on P1–P3 and T1.
- Application-level leaks (what a browser puts inside Tor traffic) are out of scope.
- The maintainer also maintains TTP and NSE; the method is written and frozen before results exist
  to limit that bias, and every artefact is published so others can check it.
