<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# HAB — Security Assessment & Threat Model

**Status: draft.** No code exists yet; every threat below is `open` until the harness that
addresses it is built and tested.

This is the single source of truth for the HAB threat model. Operational reporting
procedures live in [`SECURITY.md`](../SECURITY.md).

## Table of Contents

1. [Security Objectives](#1-security-objectives)
2. [Trust Boundaries & Assets](#2-trust-boundaries--assets)
3. [Threat Model (STRIDE)](#3-threat-model-stride)
4. [Known Limitations & Residual Risks](#4-known-limitations--residual-risks)
5. [Supply Chain Security](#5-supply-chain-security)
6. [Security Controls Summary](#6-security-controls-summary)
7. [Out of Scope](#7-out-of-scope)

---

## 1. Security Objectives

HAB is a measuring instrument. Its threats are mostly threats to the **truth of a result**: a
result that is wrong, unfair to a tool, or impossible to check.

| # | Objective | Rationale |
| :- | :-------- | :-------- |
| O1 | HAB never reports `contained` while its capture was blind or incomplete | A false "no leak" is the most harmful error a leak benchmark can make |
| O2 | Every tool is measured under the same image, stimuli, capture and classification rules | Fairness is the point of a side-by-side comparison |
| O3 | Every published result can be rerun from the repository, with the same pins | Lets a third party, or a tool's maintainers, check it |
| O4 | Running HAB changes nothing on the host outside its working directory | The benchmark runs untrusted-by-design configurations of network tools |

---

## 2. Trust Boundaries & Assets

### 2.1 Trust Boundaries

| Boundary | Untrusted side | Trusted side | Validation performed |
| :------- | :------------- | :----------- | :------------------- |
| B1 | Guest VM (the tool under test runs as root there) | Host runner | Control only through the QEMU guest agent; capture taken by QEMU outside the guest; guest output parsed as data |
| B2 | Captured frames | Classifier and verdict | NSE's own frame reader; an unparsed frame makes the test inconclusive |
| B3 | Downloaded guest image and tool packages | The pinned campaign | SHA-512 / SHA-256 against the pins; upstream signature check for the image |
| B4 | Contributions (adapters, tests) | Methodology | Review; methodology version frozen per campaign |

### 2.2 Protected Assets

| Asset | Confidentiality | Integrity | Availability |
| :---- | :-------------- | :-------- | :----------- |
| Published results and raw data | Public | **High** | Medium |
| Methodology (frozen version) | Public | **High** | Low |
| The host running the benchmark | — | High | Medium |
| Undisclosed vulnerability in a measured tool | **High** until reported | — | — |

---

## 3. Threat Model (STRIDE)

### 3.1 Measurement and verdict

| STRIDE | Threat | Severity | Mitigation | Status |
| :----- | :----- | :------- | :--------- | :----- |
| T | The tool under test (root in the guest) hides traffic from a capture taken inside the guest | High | Capture with QEMU `filter-dump` outside the guest (ADR 0002) | open |
| I | A blind capture (died, started late, wrong link) yields "nothing seen" read as `contained` | High | Beacon-bracketed windows and positive controls from NSE; incomplete window → `inconclusive` | open |
| T | An allow-list wider than needed lets a leak pass as Tor or local traffic | High | One allow-list for all tools, from the consensus the guest used; unused allowances reported | open |
| S | Guest output (status, logs) spoofed or misleading, taken as evidence | Medium | Tool output is recorded, never used as evidence | open |
| R | A result cannot be traced to the pins it ran with | Medium | Every run records image, kernel, tool, Tor, NSE, commit, methodology version | open |

### 3.2 Fairness and bias

| STRIDE | Threat | Severity | Mitigation | Status |
| :----- | :----- | :------- | :--------- | :----- |
| T | Tests chosen or changed after seeing results, to favour one tool (the maintainer also maintains TTP) | High | Methodology versioned and frozen before a campaign; any change reruns every tool; conflict disclosed in README | open |
| T | A tool misconfigured or run in a configuration it does not document | High | Configurations only from documented options, each cited, in `docs/tools/` | open |
| T | A missing feature reported as a failure | Medium | `not applicable` rule in methodology 6.1 | open |

### 3.3 Host and supply chain

| STRIDE | Threat | Severity | Mitigation | Status |
| :----- | :----- | :------- | :--------- | :----- |
| E | Guest escapes into the host through QEMU | Medium | QEMU unprivileged (NSE's `vm` needs no root), KVM; host kept up to date | open |
| T | Tampered guest image or tool package | Medium | Checksums against pins; upstream image signature | open |
| I | Publishing a vulnerability of a measured tool before its maintainers can fix it | Medium | Private report to the tool's security contact first (methodology 7) | open |

---

## 4. Known Limitations & Residual Risks

| Risk | Severity | Why it is accepted | Compensating control |
| :--- | :------- | :----------------- | :------------------- |
| Real Tor network adds variance | Low | A private network would change each tool's configuration | Repetitions; counts per outcome |
| One maintainer for HAB, TTP and NSE | Medium | Small project | Disclosure, frozen methodology, raw data published |

---

## 5. Supply Chain Security

### 5.1 Release Artifact Integrity

- Every release ships a `SHA256SUMS` file covering all artifacts.
- Artifacts are signed with Sigstore keyless signing via the release workflow.
- Where the project publishes SBOMs, one per artifact, signed with it (`docs/sbom.md`).
- Verification instructions: [`docs/verification.md`](verification.md).

### 5.2 Dependency Monitoring

- Dependabot monitors the manifests and the GitHub Actions workflows.
- `make audit` runs the vulnerability scanner in CI on every pull request.
- Remediation thresholds: [`SCA_POLICY.md`](../SCA_POLICY.md).

### 5.3 Trusted Code Paths

- All GitHub Actions are pinned to full commit SHAs.
- `GITHUB_TOKEN` permissions are declared read-only at workflow level and elevated per job only when
  required.
- Branch protection requires review and passing status checks before merge.

---

## 6. Security Controls Summary

| Control | Type | Where implemented | Verified by |
| :------ | :--- | :---------------- | :---------- |
| Input validation | Preventive | <!-- TODO --> | <!-- TODO --> |
| Least privilege | Preventive | <!-- TODO --> | <!-- TODO --> |
| Fail-closed defaults | Preventive | <!-- TODO --> | <!-- TODO --> |
| Static analysis | Detective | CodeQL, linter | CI |
| Dependency scanning | Detective | Dependabot, `make audit` | CI |
| Fuzzing | Detective | `make fuzz` | CI (weekly) |

---

## 7. Out of Scope

- Application-level anonymity (fingerprinting, what an application sends inside Tor).
- The security of the tools under test themselves, beyond what the tests observe.
