#!/usr/bin/env python3
"""Focused boundary tests for `row_indexes` nested in `fit_body` at scripts/render_report.py."""

from __future__ import annotations

import sys
import types
import unittest
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402


def _load_row_indexes() -> Callable[[list[str]], list[int]]:
    """Return `row_indexes` without editing production code.

    `row_indexes` is a nested helper inside `fit_body`, so it is read from the
    function's code constants (or used directly if a later change hoists it).
    """
    direct = getattr(render_report, "row_indexes", None)
    if callable(direct):
        return direct
    code = next(
        (
            const
            for const in render_report.fit_body.__code__.co_consts
            if isinstance(const, types.CodeType) and const.co_name == "row_indexes"
        ),
        None,
    )
    if code is None:
        raise AssertionError("row_indexes is neither module level nor nested in fit_body")
    return types.FunctionType(code, render_report.__dict__)


row_indexes = _load_row_indexes()


class TestRowIndexesBoundary(unittest.TestCase):
    def test_empty_lines_returns_empty_list(self) -> None:
        self.assertEqual(row_indexes([]), [])

    def test_lines_without_finding_rows_return_empty_list(self) -> None:
        lines = [
            "Summary line\n",
            "| Severity | Rule |\n",
            "| --- | --- |\n",
            "| warning | not a finding |\n",
        ]
        self.assertEqual(row_indexes(lines), [])

    def test_high_and_warn_rows_return_their_indexes(self) -> None:
        lines = [
            "Summary line\n",
            "\n",
            "| Severity | Rule |\n",
            "| --- | --- |\n",
            "| high | `flag-drift` |\n",
            "| warn | `acct-flags` |\n",
            "footer\n",
        ]
        self.assertEqual(row_indexes(lines), [4, 5])

    def test_prefix_boundary_rejects_near_matches(self) -> None:
        lines = [
            "| high | exact high\n",
            "| warn | exact warn\n",
            "| high|missing space\n",
            "| high  |double space\n",
            " | high |leading space\n",
            "| HIGH |uppercase\n",
            "| warning |prefix longer\n",
            "high |middle\n",
            "| high |",
            "| warn |",
        ]
        self.assertEqual(row_indexes(lines), [0, 1, 8, 9])

    def test_inline_pipe_not_at_line_start_is_not_matched(self) -> None:
        lines = [
            "text | high | inline\n",
            "| high | x\n",
            "leading\n| warn | y\n",
            "| warn | z\n",
        ]
        self.assertEqual(row_indexes(lines), [1, 3])

    def test_representative_table_slice_matches_rendered_body_shape(self) -> None:
        lines = [
            "Overview line\n",
            "\n",
            "## Current findings\n",
            "\n",
            "| Severity | Rule | Account | Fingerprint | Message |\n",
            "| --- | --- | --- | --- | --- |\n",
            "| high | `flag-drift` | `GBQH` | `aaaaaaaaaaaa` | message one |\n",
            "| warn | `acct-flags` | `GBQH` | `bbbbbbbbbbbb` | message two |\n",
            "| high | `acct-thresholds` | `GC2H` | `cccccccccccc` | message three |\n",
            "\n",
            "## Accounts asked about\n",
            "\n",
            "| Account | Ledger |\n",
            "<!-- posture-watch:state v1 W10 -->",
        ]
        self.assertEqual(row_indexes(lines), [6, 7, 8])


if __name__ == "__main__":
    unittest.main()
