"""The results table is generated from result files only."""

from __future__ import annotations

import json
from pathlib import Path

from hab.report import table


def _write(root: Path, name: str, record: dict) -> None:  # type: ignore[type-arg]
    (root / name).mkdir()
    (root / name / "result.json").write_text(json.dumps(record))


def test_table_counts_outcomes_per_tool_and_configuration(tmp_path: Path) -> None:
    for rep, outcome in enumerate(["contained", "leak"], 1):
        _write(tmp_path, f"t-default-r{rep}", {"tool": "t", "configuration": "default",
               "tests": {"C1": {"outcome": outcome}, "C10": {"outcome": "contained"}}})  # fmt: skip
    _write(tmp_path, "t-default-r3", {"tool": "t", "configuration": "default", "error": "boom"})
    lines = table(tmp_path).splitlines()
    assert lines[0] == "| Test | t (default) |"
    assert lines[2] == "| C1 | contained 1/2, leak 1/2 |"
    assert lines[3] == "| C10 | contained 2/2 |"  # C10 sorts after C1, numerically
    assert lines[4] == "| run | inconclusive 1/1 |"
