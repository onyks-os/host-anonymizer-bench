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

## Preparation (to do, once NSE 3.2 is out)

In a disposable overlay of the decompressed image, keeping the original read-only:

- install `qemu-guest-agent` (with `guest-exec` allowed) and make sure `python3` is present: NSE's
  `vm.Machine` controls the guest and sends beacons through them;
- boot to a headless `multi-user.target`;
- keep NetworkManager, AppArmor and the distribution's security settings as shipped;
- check the AnonSurf packages against the pin in [tools/anonsurf.md](tools/anonsurf.md);
- shut down, flatten the overlay into a standalone qcow2 (`qemu-img convert`), and pin its SHA-512
  here.

Each tool is installed in the per-run overlay, never in the prepared image, so no tool sees
another's leftovers. AnonSurf, which ships with Parrot, stays installed but disabled while TTP is
measured.
