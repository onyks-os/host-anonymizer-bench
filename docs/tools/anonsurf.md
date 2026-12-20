<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# AnonSurf

Parrot OS's host-level anonymizer, maintained by the Parrot Security team. GPL-3.0.

- Documentation: <https://docs.parrotsec.org/docs/tools/anonsurf>, and `anonsurf(1)` (source:
  `debian/anonsurf.1`).
- Source: <https://gitlab.com/parrotsec/packages/anonsurf>.

## Version

| Item | Pin |
| :--- | :--- |
| Release | **6.0.1+parrot2**, the latest on 2026-12-19 (Parrot archive and source tag) |
| Source tag | `debian/6.0.1+parrot2`, commit `7185a7846cfc11765736df7792fd8df38c41bd30` (2026-09-25) |
| Packages | `anonsurf`, `anonsurf-cli` `6.0.1+parrot2` amd64, from `deb.parrot.sh/parrot/pool/main/a/anonsurf/`. Preinstalled in the pinned guest image, so the image's SHA-512 ([guest-image.md](../guest-image.md)) pins them; `hab` checks the installed version before each run |
| Tor | The distribution's `tor` (`tor@default.service`); version recorded per run |

The only later commit on `master` (2026-12-18) changes the license text, not the code.

Installed as shipped with the Parrot image if its version matches the pin; otherwise the pinned
packages are installed from the archive during image preparation. The version is checked before
each run.

## How it works (from the source at the pinned tag)

- `anonsurf` is a Go CLI; `anonsurfd.service` is a `oneshot` unit (`RemainAfterExit=yes`) that runs
  `/usr/lib/anonsurf/anondaemon start|stop`. There is no long-running supervisor process.
- `anonsurf-recovery.service` restores state from an interrupted session at boot, before Tor starts.
- Firewall: replaces the iptables `filter` and `nat` tables, restored from a backup on stop
  (`src/internal/firewall/`).
- DNS: rewrites `/etc/resolv.conf` (backup in `/etc/anonsurf/resolv.conf.bak`); IPv6 settings are
  saved to `/run/anonsurf/ipv6.state` and restored.
- Tor: generates `/etc/tor/torrc` (backup in `/var/lib/anonsurf/torrc.backup`) and drives the
  system Tor.
- Documented limits (README, "Connection handling"): existing direct TCP/UDP connections to public
  IPv4 destinations are blocked, not migrated; Tor carries TCP and DNS, not arbitrary UDP;
  private-network and loopback exceptions stay in effect.

## Commands

| Action | Command |
| :--- | :--- |
| Start | `sudo anonsurf start` (strictest: `sudo anonsurf start --safe-kill`) |
| Stop | `sudo anonsurf stop` |
| Status (recorded, not evidence) | `anonsurf status --json` (`anonsurf_active`, `tor_active`, `dns_state`, `dns_addresses`) |
| Enable at boot (T7) | `sudo anonsurf boot enable` |

## Configurations

Settings live in `/etc/anonsurf/anonsurf.cfg` (listed in `anonsurf(1)`, FILES; shipped as
`configs/anonsurf.cfg`). The keys are not described in the manual page: their effect below is read
from `src/internal/tor/torrc.go` at the pinned tag.

| Name | Settings | Backing |
| :--- | :--- | :--- |
| default | the shipped `anonsurf.cfg`: `use_sandbox=false`, `use_safe_sock=false`, `reject_plain_port=false`, no bridges, no proxy; `anonsurf start` | `configs/anonsurf.cfg` |
| strictest | `use_sandbox=true` (Tor `Sandbox 1`), `use_safe_sock=true` (Tor `SafeSocks 1`), `reject_plain_port=true` (Tor `RejectPlaintextPorts` for `23,109,110,143`); started with `--safe-kill` | `torrc.go`; `anonsurf(1)` for `--safe-kill` |

None of the strictest settings changes the firewall: they harden Tor itself, and `--safe-kill`
kills a fixed list of applications (`src/internal/safekill/`) and cleans caches with BleachBit
before start.

**Deviation in the harness:** `hab` starts the strictest configuration without `--safe-kill`. Run
through the QEMU guest agent, outside any graphical session, `anonsurf start --safe-kill` fails at
"clear application caches" (BleachBit asks for `xhost si:localuser:root` on Wayland) and the start
is aborted. Since `--safe-kill` changes neither the firewall nor Tor, leaving it out does not change
what the containment tests measure. Running it inside a desktop session is left for later.

Bridges and the HTTP proxy are left out: they change how Tor connects, not what
leaks, and they are a topology of their own.

## Not applicable

| Test | Why |
| :--- | :--- |
| T5 | No long-running supervisor process to kill (`anonsurfd` is `oneshot`) |

Units the harness acts on: Tor runs in `tor@default.service` (T4 kills its main process, M4 stops it;
P3 measures it).
| M1–M4, "time to contain" only | AnonSurf does not document tamper detection; the frames leaked after each change are still measured and reported |
