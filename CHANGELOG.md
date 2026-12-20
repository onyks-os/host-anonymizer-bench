<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial project scaffold generated from
  [OpenSSFTemplate](https://github.com/onyks-os/OpenSSFTemplate).
- Methodology draft (`docs/methodology.md`), tool pages for TTP and AnonSurf,
  ADR 0002 and the threat model draft.
- `hab run` and `hab report`: containment tests C1–C13 in fresh Parrot 7.5 guests on NSE 3.2.0,
  with a positive control per test, Tor allowed by consensus relays plus the authorities and
  fallbacks of the guest's own `tor` binary, and only frames the guest sends judged.
- Preliminary results of the containment tests, `results/2026-12-20-containment/`.
- Transition, tampering and cost tests (T1–T9, M1–M4, P1–P3) in `hab run --tests`, not yet run.
- `campaign.json` records the NSE the campaign ran on, with its commit when installed from git.
- Pins: TTP commit `1bc6de3`, the Parrot image used without preparation, NSE `==3.2.0`.

### Changed

- CI no longer enforces a coverage floor: the guest-driving code is checked by real runs.

### Deprecated

### Removed

### Fixed

### Security

## [0.1.0] - 2026-12-19

### Added

- First release.

[Unreleased]: https://github.com/onyks-os/host-anonymizer-bench/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/onyks-os/host-anonymizer-bench/releases/tag/v0.1.0
