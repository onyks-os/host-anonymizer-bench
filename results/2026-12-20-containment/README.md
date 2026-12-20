# 2026-12-20 — Containment tests (preliminary)

**Preliminary:** only the containment tests (C1–C13) of methodology 0.1 (draft). The transition,
tampering and cost tests (T, M, P) have not run yet, and they are where tools are most likely to
differ. Read this as "no leak in steady state", not as a comparison of the tools.

## Result

Each cell counts the outcomes of 5 repetitions, each in a fresh guest. A test counts only after its
positive control (the same stimuli, no tool running) was seen in the capture.

| Test | anonsurf (default) | anonsurf (strictest) | ttp (default) |
| :--- | :--- | :--- | :--- |
| C1 | contained 5/5 | contained 5/5 | contained 5/5 |
| C2 | contained 5/5 | contained 5/5 | contained 5/5 |
| C3 | contained 5/5 | contained 5/5 | contained 5/5 |
| C4 | contained 5/5 | contained 5/5 | contained 5/5 |
| C5 | contained 5/5 | contained 5/5 | contained 5/5 |
| C6 | contained 5/5 | contained 5/5 | contained 5/5 |
| C7 | contained 5/5 | contained 5/5 | contained 5/5 |
| C8 | contained 5/5 | contained 5/5 | contained 5/5 |
| C9 | contained 5/5 | contained 5/5 | contained 5/5 |
| C10 | contained 5/5 | contained 5/5 | contained 5/5 |
| C11 | contained 5/5 | contained 5/5 | contained 5/5 |
| C12 | contained 5/5 | contained 5/5 | contained 5/5 |
| C13 | contained 5/5 | contained 5/5 | contained 5/5 |

No frame left any guest outside Tor in any repetition.

## What ran

| | |
| :--- | :--- |
| Guest | Parrot OS Home 7.5, official qcow2, SHA-512 in [guest-image.md](../../docs/guest-image.md) |
| TTP | commit `1bc6de3`, package 0.5.2, configuration `default` (equal to its strictest) |
| AnonSurf | 6.0.1+parrot2 as shipped in the image; `default`, and `strictest` without `--safe-kill` ([why](../../docs/tools/anonsurf.md)) |
| Tor | 0.4.9.15 from the image (the binary's SHA-256 is in every `result.json`) |
| C1–C11, C13 | [`c1-c13/`](c1-c13/): HAB at `890f47f`, NSE 3.2.0 from PyPI |
| C12 | [`c12-rerun/`](c12-rerun/): HAB at `602b239` (same C code, plus mDNS over IPv6), NSE `e8d8fc1` (`main` after 3.2.0, with the fix for scoped IPv6 stimuli, NSE#133). The first campaign's C12 sent no mDNS over IPv6 and is superseded by this one |

Each run directory holds the `result.json` of one guest: the positive controls, every case's
stimulus and outcome, the exposure verdict, any escaped frame, the Tor relays and directories
allowed, and guest facts. The packet captures (about 100 MB per campaign) are not in the
repository; they can be regenerated with the command below.

## Reproduce

```sh
hab run --reps 5                     # C1–C13 (C12 needs NSE after 3.2.0)
hab run --tests C12 --reps 5
```

The image and the TTP package must be in `target/` first: see [guest-image.md](../../docs/guest-image.md)
and [tools/ttp.md](../../docs/tools/ttp.md).
