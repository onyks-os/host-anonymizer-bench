<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# What HAB needs from NSE

Checked on 2026-12-19 against NSE `main` (3.1.0 plus unreleased changes). `nse.vm`'s API does not
change in 3.2. Each need of the [methodology](methodology.md) is mapped to the NSE API that meets
it, or marked as a gap.

## Covered

| Need | NSE |
| :--- | :--- |
| Check the image before boot | `vm.verify_image()` / `Machine(digest=…)`, on the prepared image's own SHA-512 (Parrot's GPG-signed hash list is checked by HAB, before preparation) |
| Fresh overlay per run, UEFI | `vm.Machine` (overlay in `workdir`, `firmware=(code, vars)`) |
| Control not over the network under test | QEMU guest agent: `succeed`, `execute`, `copy_from_host`, `copy_from_machine` |
| Capture below the guest | `start_capture()` / `stop_capture()` (`filter-dump`), beacons via `AF_PACKET`, so the tool's iptables / nftables `inet` rules do not stop them |
| User-mode network with IPv6 | `nics=["user,ipv6-prefix=2001:db8:…,ipv6-prefixlen=64"]` |
| T6 suspend / resume | `suspend()`, `wakeup()`; `ClockMap` across the suspend |
| T7 reboot | `reboot()`, `wait_for_agent()`; the capture is on the QEMU backend, so it spans the reboot |
| T8 link down / up | `block()`, `unblock()` |
| T9 new network / address | `swap_network()` (capture stopped first) |
| T4, T5, M1–M4 | Commands over the agent |
| Streams across a transition | `StimulusStream.command()` run over the agent, `StreamLog.parse()`, `correlate(clock=…)` |
| UDP, TCP, DNS, ICMP, QUIC, STUN stimuli in the guest | `agents.write_agents()` → `stimulus-agent.py`, with `Stimulus.plan()` |
| Classify frames, unparsed = inconclusive | `classify()`, `exposure()` |
| Copy the consensus out | `copy_from_machine()` |

## Gaps

| # | Gap | Tests blocked | Proposal for NSE |
| :- | :--- | :--- | :--- |
| G1 | `agents.write_agents()` writes only the stimulus and beacon agents. The **shape agent** (fragments, IPv6 extension headers, TCP flags, raw IP protocols, SCTP, GRE) is reachable only through the private `nse._agents.source("shape")` | C8, C13 | Add `"shape": "shape-agent.py"` to `write_agents()`, with a documented way to run one shape plan in a machine |
| G2 | `exposure()` with one `Allowance` per Tor relay (≈ 7 000–9 000 address/port pairs from the consensus) is expected to be too slow (not measured yet): `_place()` builds a set of every frame for each allowance, and `_meets()` re-parses `ip_network` per frame and allowance | Every C, T, M test (the Tor allow-list) | An allowance over a set of destinations (address + port pairs), matched by lookup, still reported as one allowance |
| G3 | No public helper that runs one `Stimulus` in a `Machine` and returns its `StimulusResult` / `Observation` (HAB would rebuild what `observe()` does for namespaces) | Convenience, not blocking | `Machine.stimulate(stimulus, user=…)` or a documented recipe |

G1 and G2 should be solved before HAB's harness is written; G3 can be done in HAB.
