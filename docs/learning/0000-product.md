<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# 0000 — Product

## Problem

Several tools route a whole Linux host through Tor (a "transparent" or host-level anonymizer).
Each one says it does not leak. None of them publishes measurements a third party can rerun, and
there is no shared test that runs every tool on the same system, with the same traffic, watched
the same way. A user who chooses between them has to rely on each project's own description.

## Users

- People choosing a host-level anonymizer, who want facts per behaviour (does DNS leak, what
  happens when Tor crashes) rather than a ranking.
- The maintainers of the tools under test, who get a reproducible report of each finding, with the
  capture and the one command that reproduces it.
- Authors of a new tool, who can add an adapter and get the same table.

## Existing alternatives

| Alternative | What it does well | Where this project differs | Source |
| :--- | :--- | :--- | :--- |
| Each tool's own tests (TTP's NSE-backed leak tests and VM qualification) | Deep, run in CI on every change | Covers one tool, and is written by that tool's authors | [TTP verification](https://onyks-os.github.io/ttp/) |
| Whonix leak tests | A documented catalogue of leak tests, including the FIN ACK / RST ACK transparent-proxy leak | Whonix's tests are for Whonix's gateway/workstation design; they compare nothing | [Whonix Dev/Leak Tests](https://www.whonix.org/wiki/Dev/Leak_Tests) |
| Whonix "versus Proxies" / comparison pages | Explain the architectural differences between approaches | Written by one of the projects compared, with arguments rather than measurements | [Whonix versus Proxies](https://www.whonix.org/wiki/Whonix_versus_Proxies) |
| AnonSurf documentation | Says what AnonSurf 6 does on Parrot OS | A description, not a measurement | [Parrot docs: AnonSurf](https://docs.parrotsec.org/docs/tools/anonsurf) |
| Online "check your IP / DNS leak" sites | Easy to use | Observe from the destination only: they see one probe, not what else the host sent | — |

No public, rerunnable side-by-side measurement of host-level anonymizers was found (web search,
2026-12-19).

## The tools in scope

| Tool | Approach | Source |
| :--- | :--- | :--- |
| TransparentTorProxy (TTP) | Python; its own `inet ttp` nftables table, its own Tor instance, DNS through a bind-mount overlay, a watchdog | [repository](https://github.com/onyks-os/TransparentTorProxy) |
| AnonSurf 6 | Parrot OS's tool, Go CLI driving systemd services, Qt 6 frontend; shipped with Parrot 7.4 | [Parrot docs](https://docs.parrotsec.org/docs/tools/anonsurf) |
| Hulios (later) | Rust; eBPF redirection of TCP and DNS into an embedded Arti client, with a kill switch | [Tor forum announcement](https://forum.torproject.org/t/hulios-an-ebpf-powered-transparent-tor-gateway-for-linux/21925) |

## Scope

What this project will not do, at least at first:

- No score, ranking or "better than": one result per test and per configuration.
- No browser fingerprinting or application-level anonymity (what an application puts inside the
  traffic). The question is only what leaves the host outside Tor.
- No tool that is not host-level (Tor Browser alone, a SOCKS proxy that applications opt into).
- One distribution, Parrot OS, in the first version: the one image every tool in scope runs on.

## Open questions

- Whether AnonSurf 6's source is public at a fixed tag, so the version can be pinned to a commit
  and not only to a package version.
- How the strictest configuration of each tool is chosen when its documentation does not say
  which options harden it (see [methodology](../methodology.md#configurations)).
