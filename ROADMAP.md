# HAB Development Roadmap

This document outlines the **realistic, near-term** development plan for Host Anonymizer Bench. Items
beyond this scope are tracked as ideas in
[GitHub Issues](https://github.com/onyks-os/host-anonymizer-bench/issues) rather than as committed
release dates.

---

## Current Status (before v0.1.0)

Delivered:

- Project scaffold, CI pipeline, and governance documents.
- [Product study](docs/learning/0000-product.md), [ADR 0002](docs/decisions/0002-measure-tools-as-black-boxes-with-nse.md),
  draft [methodology](docs/methodology.md) and [threat model](docs/security-assessment.md).

**Blocked on NSE 3.2** being published. No harness code is written before then.

---

## v0.1.0 — First campaign: TTP and AnonSurf

**Goal:** every test of the methodology run 5 times on TTP and AnonSurf, default and strictest
configuration, with the results page generated from raw data.

| Item | Description |
| :--- | :---------- |
| **Pin** | Fill `docs/tools/ttp.md` and `docs/tools/anonsurf.md`: versions, commands, configurations, not-applicable tests |
| **Image** | Prepare the verified Parrot Home 7.5 image (see `docs/guest-image.md`) and pin its SHA-512 |
| **Runner** | One command per test, tool and configuration, on `nse.vm`; JSON per run, pcaps, logs |
| **Classifier rules** | The Tor / beacon / local-allowed / leak classes from the consensus the guest used |
| **Freeze** | Tag the methodology version before the campaign |
| **Results page** | Generated from `results/`, published on the docs site |
| **Scheduled CI** | A weekly job on a runner with KVM, not per pull request |

---

## Next — More tools

**Goal:** add more host-level tools, each with an adapter and no change to the runner.

| Item | Description |
| :--- | :---------- |
| **Further tools** | One adapter and one tool page each |
| **Other distributions** | Only for tools that support them, with one image each |

---

## Explicitly Out of Scope

- A score, ranking or "better than" statement.
- Application-level anonymity (fingerprinting, what an application puts inside Tor).
- Tools that are not host-level.

---

## How to Influence the Roadmap

Open an issue describing the use case you are blocked on. Roadmap items are prioritized by the number
of users affected and by alignment with the project's stated goals, not by request order.
