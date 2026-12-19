<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# AnonSurf

Parrot OS's host-level anonymizer. Documentation: <https://docs.parrotsec.org/docs/tools/anonsurf>.
Source: Parrot's GitLab (<https://gitlab.com/parrotsec>) <!-- TODO: exact project URL -->.

## Version

<!-- TODO: pin at campaign start. AnonSurf 6 (Go CLI, systemd services, Qt 6 frontend) ships with
     Parrot 7.4; record the package version and SHA-256, and the source tag if one exists. -->

Installed as shipped in the Parrot image (no extra install step); the package version is checked
against the pin before each run.

## Commands

<!-- TODO: from AnonSurf 6's documentation at the pinned version. -->

| Action | Command |
| :--- | :--- |
| Start | TODO |
| Stop | TODO |
| Status (recorded, not evidence) | TODO |

## Configurations

| Name | Options | Backing |
| :--- | :--- | :--- |
| default | TODO | TODO |
| strictest | TODO: the documented options that restrict traffic further, if any | TODO |

## Not applicable

<!-- TODO: fill at pin time, from what AnonSurf documents. Candidates to check, not assumptions:
     T5 (no separate supervisor?), T7 (boot service documented?), the M "time to contain" figures
     (does it claim tamper detection?). -->
