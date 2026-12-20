<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# HAB — External Interfaces Reference

This document is the contract between HAB and everything outside it. Any change to what
is described here is a change to the public interface and must follow
[Semantic Versioning](https://semver.org/).

## Table of Contents

1. [Command Line Interface](#1-command-line-interface)
2. [Configuration](#2-configuration)
3. [Exit Codes](#3-exit-codes)
4. [Programmatic API](#4-programmatic-api)
5. [Files & System Integration](#5-files--system-integration)
6. [External Network Endpoints](#6-external-network-endpoints)

---

## 1. Command Line Interface

| Command | Description | Requires privileges |
| :------ | :---------- | :------------------ |
| `hab run [--tools ttp,anonsurf] [--configs default,strictest] [--tests C1,…,T1,…,M1,…,P1,…] [--reps 5] [--p3-seconds 3600] [--out DIR]` | Boot a fresh guest per tool, configuration and repetition (the C tests share one; each T, M and P test has its own); run the positive controls, start the tool, run the tests, judge; write the results and print the table | No root. Needs `/dev/kvm`, QEMU, `edk2-ovmf`, and the pinned image and TTP package under `target/` |
| `hab report CAMPAIGN_DIR` | Print the results table (Markdown) of a campaign from its `result.json` files | None |

### Global Options

| Option | Type | Default | Description |
| :----- | :--- | :------ | :---------- |
| `--help` | flag | — | Show usage and exit. |
| `--version` | flag | — | Print the version and exit. |

---

## 2. Configuration

| Key | Type | Default | Description |
| :-- | :--- | :------ | :---------- |
| none | | | Everything a campaign depends on is pinned in `hab/pins.py` and the tool pages, not configurable |

Precedence: command-line flags override environment variables, which override the configuration file,
which overrides built-in defaults.

---

## 3. Exit Codes

| Code | Meaning |
| :--- | :------ |
| `0`  | Success. |
| `1`  | Generic error. |
| `2`  | Invalid usage or arguments. |

---

## 4. Programmatic API

None yet: only the command line is supported.

---

## 5. Files & System Integration

| Path | Purpose | Lifetime |
| :--- | :------ | :------- |
| `target/images/parrot-home-7.5/Parrot-home-7.5_amd64.qcow2` | The pinned guest image, read-only; its SHA-512 is checked first | Downloaded by hand ([guest-image.md](guest-image.md)) |
| `target/packages/transparent-tor-proxy_0.5.2_all.deb` | The pinned TTP package; its SHA-256 is checked first | Built by hand ([tools/ttp.md](tools/ttp.md)) |
| `target/runs/<UTC time>/campaign.json` | What the campaign was pinned to | Kept until deleted by hand |
| `target/runs/<UTC time>/<tool>-<config>-r<n>/` | One run: `result.json`, every capture (`capture-N.pcap`), the copied consensuses, the guest console and QEMU logs, the run's disk overlay | Kept until deleted by hand |

---

## 6. External Network Endpoints

`hab` itself contacts no host. The guests it boots do, through QEMU's user-mode network: the
Debian/Parrot mirrors (`apt-get update` before installing TTP), the Tor network once a tool starts,
and `check.torproject.org` to confirm the session goes through Tor. Test stimuli go only to
documentation addresses (RFC 5737, RFC 3849), which nothing on the Internet answers.

| Endpoint | Purpose | When contacted | Opt-out |
| :------- | :------ | :------------- | :------ |
| none (from the host) | | | |
