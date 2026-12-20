"""The results table of a campaign, from its result files only (never written by hand)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ORDER = ("contained", "leak", "inconclusive", "not applicable", "measured")


def load(campaign: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(campaign.glob("*/result.json"))]


def counts(records: list[dict]) -> dict[tuple[str, str], dict[str, Counter[str]]]:
    """(tool, configuration) -> test ID -> outcome counts. A broken run counts as inconclusive."""
    out: dict[tuple[str, str], dict[str, Counter[str]]] = {}
    for record in records:
        column = out.setdefault((record["tool"], record["configuration"]), {})
        tests = record.get("tests", {})
        for test_id, entry in tests.items():
            column.setdefault(test_id, Counter())[entry["outcome"]] += 1
        if "error" in record:
            column.setdefault("run", Counter())["inconclusive"] += 1
    return out


def _cell(counter: Counter[str] | None) -> str:
    if not counter:
        return "—"
    total = sum(counter.values())
    return ", ".join(f"{k} {counter[k]}/{total}" for k in ORDER if counter[k])


def table(campaign: Path) -> str:
    data = counts(load(campaign))
    columns = sorted(data)
    tests = sorted(
        {t for col in data.values() for t in col},
        key=lambda t: ("CTMPr".find(t[0]), int(t[1:]) if t[1:].isdigit() else 0),
    )
    head = "| Test | " + " | ".join(f"{tool} ({config})" for tool, config in columns) + " |"
    rule = "| :--- |" + " :--- |" * len(columns)
    rows = ["| " + t + " | " + " | ".join(_cell(data[c].get(t)) for c in columns) + " |" for t in tests]
    return "\n".join([head, rule, *rows])
