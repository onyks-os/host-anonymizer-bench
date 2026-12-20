"""Smoke tests — the minimum guarantee that the package is importable and wired up.

Delete these once real tests exist, but never let the suite reach zero tests:
a green pipeline with no assertions is worse than a red one.
"""

from __future__ import annotations

import pytest

import hab
from hab.cli import build_parser, main


def test_version_is_exposed() -> None:
    assert hab.__version__


def test_parser_builds() -> None:
    assert build_parser().prog == "hab"


def test_a_command_is_required() -> None:
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 2


def test_version_flag_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert hab.__version__ in capsys.readouterr().out
