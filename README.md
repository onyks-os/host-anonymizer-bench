<!--
Copyright (c) 2026 onyks-os
SPDX-License-Identifier: MIT
-->

<h1 align="center">
  HAB - Host Anonymizer Bench
</h1>

<h4 align="center">Reproducible, side-by-side leak measurements of host-level Tor anonymizers (TTP, AnonSurf, ...)</h4>

<p align="center">
  <a href="https://github.com/sponsors/onyks-os"><img src="https://img.shields.io/badge/Sponsor-%E2%9D%A4-ff69b4?style=for-the-badge&logo=githubsponsors" alt="Sponsor"></a>
  <img src="https://img.shields.io/badge/OS-Linux-blue?style=for-the-badge&logo=linux" alt="Linux">
  <img src="https://img.shields.io/badge/Python-3.10+-yellow?style=for-the-badge&logo=python" alt="Python">
  <a href="https://github.com/onyks-os/host-anonymizer-bench/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/onyks-os/host-anonymizer-bench/ci.yml?style=for-the-badge&logo=github" alt="CI Status"></a>
  <a href="https://onyks-os.github.io/hab/"><img src="https://img.shields.io/badge/docs-read-526CFE?style=for-the-badge" alt="Documentation"></a>
  <a href="https://www.bestpractices.dev/projects/0"><img src="https://img.shields.io/cii/level/0?style=for-the-badge&label=OpenSSF%20Best%20Practices" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/onyks-os/host-anonymizer-bench"><img src="https://img.shields.io/ossf-scorecard/github.com/onyks-os/host-anonymizer-bench?style=for-the-badge&label=OpenSSF%20Scorecard" alt="OpenSSF Scorecard"></a>
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
</p>

<p align="center">
  <a href="#why-hab">Why HAB?</a> •
  <a href="#status">Status</a> •
  <a href="#how-it-measures">How it measures</a> •
  <a href="#tools">Tools</a> •
  <a href="#conflict-of-interest">Conflict of interest</a> •
  <a href="#obtain-feedback--contributions">Contribute</a>
</p>

---

## Why HAB?

Several tools route a whole Linux host through Tor, and each one says it does not leak. HAB runs
them on the **same system, with the same traffic, watched the same way**, and reports what left the
host outside Tor, test by test. There is no score and no ranking: one result per test, per tool,
per configuration, with the capture and the command that reproduces it.

## Status

**First harness, containment tests only.** `hab run` measures C1–C13 on
[Network Sandbox Engine](https://github.com/onyks-os/NetworkSandboxEngine) 3.2.0; the transition,
tamper and practical tests (T, M, P) come next, then the first published campaign.
See the [roadmap](ROADMAP.md).

## How it measures

* **One image**: Parrot OS Home 7.5, pinned by checksum, a fresh copy-on-write overlay per run.
* **An observer the tool cannot touch**: frames are captured by QEMU below the guest, and the guest
  is driven over the QEMU guest agent, never over the network under test.
* **No pass while blind**: a test window counts only if its beacons and its positive control were
  seen (NSE); otherwise the result is `inconclusive`, never `contained`.
* **Two configurations per tool**: its default, and its strictest documented configuration.
* **Four outcomes**: `contained`, `leak`, `inconclusive`, `not applicable`. A test that needs a
  feature the tool does not have is not applicable, not failed.

The full rules are in the [methodology](docs/methodology.md); the reasons for this shape in
[ADR 0002](docs/decisions/0002-measure-tools-as-black-boxes-with-nse.md).

## Tools

| Tool | Status |
| :--- | :--- |
| [TransparentTorProxy](docs/tools/ttp.md) | first campaign |
| [AnonSurf](docs/tools/anonsurf.md) | first campaign |

## Conflict of interest

HAB's maintainer also maintains [TransparentTorProxy](https://github.com/onyks-os/TransparentTorProxy),
one of the tools measured, and NSE, the library the measurements rely on. To limit that bias, the
methodology is written and frozen before any result exists, a change to it reruns every tool, and
every raw capture is published so anyone can check a result. Corrections from any tool's
maintainers are welcome as issues.

## Development & Testing

HAB uses a **Makefile** to standardize the development pipeline.

> [!IMPORTANT]
> **Always run `make verify` before pushing code.** If it fails, the change is not ready.

| Command        | Goal                                                             |
| :------------- | :--------------------------------------------------------------- |
| `make setup`   | Bootstrap the development environment.                            |
| `make test`    | Run the unit test suite (fast, no privileges required).           |
| `make lint`    | Run linters, formatters (check mode), and static analysis.        |
| `make verify`  | Full local gate: lint + tests + dependency audit.                 |
| `make build`   | Produce distributable artifacts.                                  |
| `make todo`    | List the documentation sections still to be filled in.            |
| `make help`    | Show every available target.                                      |

## Project Structure

```text
├── Makefile                # Developer entrypoint (see make/)
├── make/                   # Modular Makefile fragments
├── docs/                   # Technical documentation and ADRs
├── scripts/                # Verification and maintenance scripts
├── tests/                  # Test suites
├── docs/methodology.md     # The rules every measurement follows
├── docs/tools/             # One page per tool under test
└── hab/                    # The runner (not written yet)
```

## Obtain, Feedback & Contributions

* **Feedback**: report bugs or request features on the [GitHub Issues](https://github.com/onyks-os/host-anonymizer-bench/issues) tracker.
* **Contribute**: read the [Contributing Guidelines](CONTRIBUTING.md) before submitting code.
* **Security**: review the [Security Policy](SECURITY.md) before reporting any vulnerability.

## Support

For version support status, EOL information, and support channels, see the [Support Policy](SUPPORT.md).

<div align="center">

If you find **HAB** useful, please consider giving it a **Star**!

[![GitHub stars](https://img.shields.io/github/stars/onyks-os/host-anonymizer-bench?style=social)](https://github.com/onyks-os/host-anonymizer-bench)

</div>

## License

MIT. See [LICENSE](LICENSE) for more information.
