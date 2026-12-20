<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# HAB — Technical Architecture & Design

This document is the authoritative description of how HAB is built. It is written for
contributors and for reviewers assessing the design; end-user instructions live in the
[README](../README.md) and the [documentation site](https://onyks-os.github.io/hab/).

## Table of Contents

1. [Project Goal](#1-project-goal)
2. [Module Architecture](#2-module-architecture)
3. [Module Details](#3-module-details)
4. [Data & Control Flow](#4-data--control-flow)
5. [Dependencies](#5-dependencies)
6. [Project Structure](#6-project-structure)
7. [Deployment & Installation Logic](#7-deployment--installation-logic)
8. [Development & Test Environment](#8-development--test-environment)

---

## 1. Project Goal

Measure, the same way for every tool, what traffic of a Linux host leaves outside Tor while a
host-level anonymizer runs. Each result is reproducible from pinned inputs and backed by a capture
taken outside the guest.

**Non-goals:**

- No score or ranking across tests.
- No testing of the tools' Tor itself (circuits, relays): only what leaves the host.
- No guest image of our own: the official one, verified, is the base.

---

## 2. Module Architecture

```mermaid
flowchart TD
    CLI["cli"] --> Runner["runner"]
    CLI --> Report["report"]
    Runner --> Measure["measure"]
    Runner --> Tools["tools"]
    Runner --> Consensus["consensus"]
    Measure --> Catalog["catalog"]
    Runner --> NSE["NSE: vm, stimuli, exposure"]
    Measure --> NSE
```

| Layer | Modules | May depend on |
| :---- | :------ | :------------ |
| Interface | `cli`, `report` | everything below |
| Orchestration | `runner` | measure, tools, consensus, pins, NSE |
| Core | `measure`, `catalog`, `consensus`, `tools`, `pins` | NSE; `consensus` and `report` are pure |

---

## 3. Module Details

| Module | Responsibility | Fails how |
| :----- | :------------- | :-------- |
| `pins` | Image, firmware, TTP commit and package digest, methodology version | — |
| `catalog` | Tests C1–C13: each case's stimulus and whether it runs as `user` or `root` | `select()` refuses unknown IDs |
| `tools` | Per tool: install, version check, configurations, start, stop, status, Tor data directory | Version mismatch raises: a run never measures an unpinned version |
| `consensus` | OR endpoints from a consensus; authorities and fallbacks from a `tor` binary | Empty result raises: never an empty allow-list |
| `measure` | Positive control, one test's capture window (guest-sent frames only), judging into an outcome | — |
| `runner` | One run in a fresh guest, end to end; writes `result.json` | Any exception is recorded in the result as `error`: the run counts as inconclusive |
| `report` | Results table from result files | — |
| `traffic` | Background stimulus streams and a resolver loop in the guest, for T and M; a systemd unit restarts them at boot (T7) | — |
| `scenarios` | T1–T9 and M1–M4 (event, window, settle time, applicability), P helpers (cgroup sampling), leak timing | An event a tool does not document is `not applicable`, without booting a guest |
| `cli` | `hab run`, `hab report` | Image or package digest mismatch stops before any run |

---

## 4. Data & Control Flow

1. `hab run` checks the image SHA-512 and the TTP package SHA-256, and writes `campaign.json`.
2. Per repetition, tool and configuration, `runner.run` boots a fresh overlay of the image (UEFI,
   user-mode network with an IPv6 prefix) and waits for the guest agent.
3. It installs the tool and checks its version, copies the guest's `tor` binary to read its
   authorities and fallbacks, then runs every test's positive control with no tool running.
4. It starts the tool, waits until a request as `user` goes through Tor (P1), and copies the
   consensus.
5. Each test with a passing control is sent under capture; frames the guest sends are kept.
6. The consensus is copied again; every window is judged against the union of relays, the
   directories, and the local allowances.
7. The tool is stopped, guest facts recorded, `result.json` written. A failure at any step is
   recorded as `error`.

---

## 5. Dependencies

The authoritative inventory, with licenses and security justifications, is in
[`DEPENDENCIES.md`](../DEPENDENCIES.md).

---

## 6. Project Structure

```text
<!-- TODO(template): annotated tree of the repository. -->
```

---

## 7. Deployment & Installation Logic

<!-- TODO(template): document what the installer does, in order, and what it changes on the host.
     Anything that modifies system state must be listed, along with its rollback. -->

---

## 8. Development & Test Environment

| Command                  | Purpose                                        |
| :----------------------- | :--------------------------------------------- |
| `make setup`             | Bootstrap the development environment.         |
| `make test`              | Unit tests, no privileges required.            |
| `make integration-test`  | Integration tests in a container or VM.        |
| `make verify`            | Full local gate before pushing.                |

<!-- TODO(template): document the test strategy — what is mocked, what is real, and why. -->
