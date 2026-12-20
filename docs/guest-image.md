<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

# The guest image

Every run boots a fresh overlay of one prepared Parrot OS image. This page records where the image
comes from, how it was checked, and how it is prepared. Images live under `target/images/`, which
git ignores.

## Source

| Item | Value |
| :--- | :--- |
| Edition | Parrot OS Home 7.5, amd64, QCOW2 (released 2026-12-03) |
| File | `Parrot-home-7.5_amd64.qcow2.xz` |
| URL | <https://deb.parrot.sh/parrot/iso/7.5/Parrot-home-7.5_amd64.qcow2.xz> |
| Signed hash list | <https://deb.parrot.sh/parrot/iso/7.5/signed-hashes.txt> |
| SHA-512 (compressed) | `df6143f772b1856976988d15829d2135c4dfd5310754955fba6f603efe1762c375adaaba107083ddf33313c45f11808829deed73c61d1aaf9afdcf99521705d1` |

## Verification

Following Parrot's [hash and key verification](https://docs.parrotsec.org/docs/configuration/hash-and-key-verification/)
guide, in a throwaway GnuPG home:

1. Import `https://deb.parrot.sh/parrot/misc/parrotsec.gpg`.
2. Check the primary key fingerprint: `B711822346552E4D92DA02DF7A8286AF0E81EE4A`, "Parrot Project
   (2024-2026) <team@parrotsec.org>", expiring 2028-11. It is the same fingerprint TTP pinned for
   Home 7.4.
3. `gpg --verify signed-hashes.txt`: good signature by that key, made 2026-12-05.
4. Check the SHA-512 of the downloaded `.xz` against the signed list. Only then decompress it.

Done on 2026-12-19: all four steps passed. The decompressed image:

| Item | Value |
| :--- | :--- |
| File | `Parrot-home-7.5_amd64.qcow2` (5.2 GiB on disk, QCOW2, 64 GiB virtual, no backing file) |
| SHA-512 | `129ff8d139e4f007f6e4d4ce139cdc49bd21680e96a17d412a4158c1ab29a3b6a3d2d2ef375f41f83c45091fd2a233b0078212008a761d86ee5b26f103eda9b8` |

## Preparation: none

The verified official image is the base as is. Checked on 2026-12-20, it already has what NSE's
`vm.Machine` needs: the QEMU guest agent runs at boot with `guest-exec` allowed, and Python 3.13.5
and `setpriv` are present. It boots only with UEFI (OVMF, `edk2-ovmf` on the host) in about 12 s,
to `graphical.target`, with AppArmor on and NetworkManager managing the NIC. It ships AnonSurf
6.0.1+parrot2 and tor 0.4.9.15; the kernel is `7.2.11+parrot7.1-amd64`.

Not changing the image means there is no prepared image to trust: anyone can repeat the campaign
from the download and the checksum above. `hab run` checks that SHA-512 before every campaign.

Each tool is installed in the per-run overlay, never in the base image, so no tool sees
another's leftovers. AnonSurf, which ships with Parrot, stays installed but disabled while TTP is
measured.
