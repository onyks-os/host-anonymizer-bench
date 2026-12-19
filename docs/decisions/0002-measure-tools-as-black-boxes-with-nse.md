<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# ADR 0002: Measure tools as black boxes with NSE, in a repository of their own

## Status

Accepted (before v0.1.0)

## Context

The comparison between TransparentTorProxy (TTP) and AnonSurf was first planned inside TTP
(TTP#344) or as a `benchmarks/` folder in Network Sandbox Engine (NSE). A comparison hosted by one
of the tools it compares is less credible, and NSE is a general-purpose measurement library that
should not carry one study. The comparison needs:

- the same system for every tool (one Parrot OS image), the same stimuli, the same capture;
- an observer the tools under test cannot influence;
- a verdict that cannot be "no leak" while the measurement is blind;
- room for more tools later (Hulios was named).

The project was scaffolded from TemplateRepository (OpenSSFTemplate v0.2.0), Python profile, with
the `mkdocs` and `citation` modules.

## Decision

1. **A repository of its own**, `onyks-os/host-anonymizer-bench`. Its README states that the
   maintainer also maintains TTP and NSE.
2. **Python, with NSE as a pinned dependency.** The VM (`nse.vm.Machine`), the stimuli, the capture
   bracketed by beacons, `observe()`, `classify()` and `shape_absent()` come from NSE. Nothing is
   copied from TTP's harness: what NSE lacks is proposed upstream to NSE.
3. **Black-box measurement.** Every verdict comes from frames captured by QEMU's `filter-dump`
   below the guest, and from commands run over the QEMU guest agent. A tool's own status output is
   recorded but never used as evidence.
4. **Declarative tool adapters.** Each tool is one file under `tools/` (planned): pinned version and
   how it is installed, start / stop / status commands, and its configurations. The runner knows no
   tool by name.
5. **The real Tor network**, not a private one. A leak is a frame to a destination that is not a
   relay in the consensus the guest's Tor used, nor an allowed local exchange (see the
   methodology). A private network (chutney) would have to change each tool's Tor configuration,
   which is exactly what is being measured.
6. **Four outcomes, no score.** `contained`, `leak`, `inconclusive`, `not applicable`, per test, per
   tool, per configuration.
7. **Nothing runs before NSE 3.2** is published; the methodology is written first.

### Alternatives Considered

| Alternative | Why it was rejected |
| :---------- | :------------------ |
| Inside TTP (`benchmarks/`) | Hosted by one of the tools compared; TTP#344 already keeps the comparison out |
| An extra or folder of NSE | Ties a general library to one study and its release cadence |
| Copy TTP's two-VM harness | Two copies drift; the shared part belongs in NSE (`nse.vm` exists for this reason) |
| Capture inside the guest (tcpdump in the VM) | The tool under test controls the guest's firewall and could hide or alter what is captured |
| Private Tor network (chutney) | Deterministic, but needs edits to each tool's Tor configuration, so no tool would run in its default configuration |
| A single score per tool | Hides which behaviour differs and invites "better than" claims |

## Consequences

- **Pros**:
  - The same observer and the same verdict rules for every tool.
  - A new tool needs an adapter, not new code.
- **Cons**:
  - The real Tor network adds variance (bootstrap time, relay churn); runs are repeated and
    reported as counts.
  - Needs KVM and a prepared Parrot image: CI runs are scheduled, not per pull request.
- **Neutral / follow-up work**:
  - The maintainer of the repository also maintains TTP: disclosed in the README; the methodology
    is versioned and frozen before each campaign.

## References

- TTP#344 (TTP-only benchmark; the comparison kept outside TTP).
- NSE blind-instrument benchmark (NSE#58), the model for "no pass while blind".
- [methodology](../methodology.md), [product study](../learning/0000-product.md).
