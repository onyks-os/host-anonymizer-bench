<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# TransparentTorProxy (TTP)

Source: <https://github.com/onyks-os/TransparentTorProxy>. Same maintainer as this repository.

## Version

**0.5.3** (not released yet: the first TTP release on NSE 3.2). Record the tag's commit and the
`.deb`'s SHA-256 here when it is out.

Installed from the release's native `.deb` (the same path TTP's own Parrot qualification uses),
with its checksum checked.

## Commands

| Action | Command |
| :--- | :--- |
| Start | `sudo ttp start` (+ the configuration's options) |
| Stop | `sudo ttp stop` |
| Status (recorded, not evidence) | `ttp status --json` |

## Configurations

| Name | Options | Backing |
| :--- | :--- | :--- |
| default | none: watchdog on, IPv6 blocked, LAN bypass off | TTP README and changelog (0.5.x: #318, #335, #329) |
| strictest | <!-- TODO: confirm at the pinned version --> Expected to equal the default: every documented option either relaxes containment (`--lan-bypass`, `--ipv6`, `--no-watchdog`, bypass user/group) or needs another topology (`--require-vpn`, bridges) | — |

## Not applicable

<!-- TODO: fill at pin time. Expected: none of C, T, M. T5 targets the watchdog. -->
