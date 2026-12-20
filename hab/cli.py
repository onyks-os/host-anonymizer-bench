"""Command line entry point for HAB: ``hab run`` a campaign, ``hab report`` its table."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

from . import __version__, pins, scenarios
from .catalog import Test, select
from .report import table

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hab",
        description="Reproducible, side-by-side leak measurements of host-level Tor anonymizers",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run the containment tests in fresh guests")
    run.add_argument("--tools", default="ttp,anonsurf", help="comma-separated: ttp, anonsurf")
    run.add_argument("--configs", default="default,strictest", help="comma-separated configurations")
    run.add_argument(
        "--tests", default="", help="comma-separated test IDs: C1-C13, T1-T9, M1-M4, P1-P3 (default: all C tests)"
    )
    run.add_argument("--p3-seconds", type=int, default=3600, help="length of the P3 session (methodology: 3600)")
    run.add_argument("--reps", type=int, default=5, help="repetitions (methodology: 5)")
    run.add_argument("--out", type=Path, help="campaign directory (default: target/runs/<UTC time>)")

    report = sub.add_parser("report", help="print the results table of a campaign")
    report.add_argument("campaign", type=Path)
    return parser


def split_tests(ids: list[str]) -> tuple[tuple[Test, ...], list[scenarios.Scenario], list[str]]:
    """C tests (all of them when *ids* is empty), T and M tests, P tests."""
    if not ids:
        return select(None), [], []
    contained = [i for i in ids if i.startswith("C")]
    events, costs = scenarios.select([i for i in ids if not i.startswith("C")])
    return (select(contained) if contained else ()), events, costs


def _tools(names: list[str]):
    from .runner import sha256
    from .tools import ANONSURF, ttp

    tools = []
    for name in names:
        if name == "ttp":
            if sha256(pins.TTP_DEB) != pins.TTP_DEB_SHA256:
                raise SystemExit(f"{pins.TTP_DEB} does not match its pinned SHA-256")
            tools.append(ttp(pins.TTP_DEB.resolve(), pins.TTP_COMMIT))
        elif name == "anonsurf":
            tools.append(ANONSURF)
        else:
            raise SystemExit(f"unknown tool {name!r}")
    return tools


def _nse_source() -> dict[str, object]:
    """The NSE the campaign ran on: its version, and the commit when installed from git."""
    from importlib.metadata import distribution

    dist = distribution("network-sandbox-engine")
    direct = dist.read_text("direct_url.json")
    return {"version": dist.version, "direct_url": json.loads(direct) if direct else None}


def _run(args: argparse.Namespace) -> int:
    from nse import vm

    from .runner import run, run_cost, run_event

    tests, events, costs = split_tests([t for t in args.tests.split(",") if t])
    tools = _tools(args.tools.split(","))
    out = (args.out or Path("target/runs") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    digest = vm.verify_image(pins.IMAGE, digest=pins.IMAGE_DIGEST)
    (out / "campaign.json").write_text(json.dumps({
        "methodology": pins.METHODOLOGY, "image": str(pins.IMAGE), "image_digest": digest,
        "ttp_commit": pins.TTP_COMMIT, "ttp_deb_sha256": pins.TTP_DEB_SHA256,
        "tests": [t.id for t in tests] + [e.id for e in events] + costs, "repetitions": args.reps, "nse": _nse_source(),
    }, indent=2))  # fmt: skip
    for rep in range(1, args.reps + 1):
        for tool in tools:
            for name in args.configs.split(","):
                config = next((c for c in tool.configurations if c.name == name), None)
                if config is None:
                    # Strictest equals default for this tool (docs/tools/): run once.
                    continue
                records = [run(tool, config, rep, tests, out)] if tests else []
                records += [run_event(tool, config, rep, e, out) for e in events]
                records += [run_cost(tool, config, rep, c, out, args.p3_seconds) for c in costs]
                for record in records:
                    outcomes = {k: v.get("outcome") for k, v in record.get("tests", {}).items()}
                    print(f"{tool.name} {config.name} r{rep}: {record.get('error') or outcomes}", flush=True)
    print(table(out))
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        return _run(args)
    print(table(args.campaign))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
