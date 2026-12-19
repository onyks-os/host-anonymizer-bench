<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# TransparentTorProxy (TTP)

Source: <https://github.com/onyks-os/TransparentTorProxy>. Same maintainer as this repository.

## Version

<!-- TODO: pin at campaign start. v0.5.2 is the latest tag on 2026-12-19. -->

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
