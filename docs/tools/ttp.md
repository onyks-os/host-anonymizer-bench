<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# TransparentTorProxy (TTP)

Source: <https://github.com/onyks-os/TransparentTorProxy>. Same maintainer as this repository.

## Version

A commit of `main`, chosen by the maintainer when the campaign starts, not a release.

| Pin | Value |
| :--- | :--- |
| Commit | `1bc6de3ce9d52f5b0efd2d5e044888a4cea8587b` (2026-12-20, "Require NSE 3.2.0 …", #350); `main` when the maintainer said to start |
| Package | `transparent-tor-proxy_0.5.2_all.deb`, built at that commit with `packaging/build_deb.sh` (the package version is still 0.5.2) |
| SHA-256 | `1fc4575fae1130dd3a6103b90bd0c036a1725549418629b84b39951b221b57c0` |

Installed from that `.deb` (the same path TTP's own Parrot qualification uses).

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
| strictest | equal to the default, so measured once. At the pinned commit `ttp start` has no option that tightens containment: `--lan-bypass`, `--bypass-user`/`--bypass-group`, `--external-daemon` relax it; `--require-vpn`, `--bridge`/`--use-bridges`/`--bridge-file`, `--interface` need another topology; the rest (`--dns-port`, `--transport-port`, `--tor-uid`, `--bootstrap-timeout`, `--notification-user`, `--allow-root`) are plumbing | `ttp/commands/start.py` at the pinned commit |

## Not applicable

| Test | Why |
| :--- | :--- |
| T7 | TTP documents no start at boot: "TTP has no start-at-boot mode" (`docs/web/tutorials/automating-sessions.md` at the pinned commit) |

Units the harness acts on: Tor runs in `ttp-tor.service` (T4 kills its main process, M4 stops it),
the watchdog in `ttp-watchdog.service` (T5). P3 measures both.
