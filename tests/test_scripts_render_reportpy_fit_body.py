#!/usr/bin/env python3
"""Focused boundary tests for `fit_body` in scripts/render_report.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import MARKER_PREFIX, MARKER_SUFFIX  # noqa: E402

BODY_LIMIT = 65_536
MARKER_LINE = f"{MARKER_PREFIX}W10{MARKER_SUFFIX}\n"


def _notice(dropped: int) -> str:
    return (
        f"\n_{dropped} finding row(s) were left out of this body to stay under the "
        f"{BODY_LIMIT}-character issue limit; the state marker still carries the full open set._\n"
    )


def _row(severity: str, index: int = 0, width: int = 0) -> str:
    message = "m" * width if width else "message"
    return f"| {severity} | `rule-{index}` | `acct` | `fp` | {message} |\n"


class TestFitBodyBoundary(unittest.TestCase):
    def test_empty_body_is_returned_unchanged(self) -> None:
        self.assertEqual(render_report.fit_body(""), ("", 0))

    def test_body_exactly_at_limit_is_returned_unchanged(self) -> None:
        body = "x" * BODY_LIMIT
        self.assertEqual(render_report.fit_body(body), (body, 0))

    def test_body_one_char_over_limit_without_rows_is_returned_unchanged(self) -> None:
        body = "x" * (BODY_LIMIT + 1)
        self.assertEqual(render_report.fit_body(body), (body, 0))

    def test_over_limit_drops_single_row_and_inserts_notice_before_marker(self) -> None:
        row = _row("high", width=200)
        filler_len = BODY_LIMIT - 200 - len("head\n") - 1 - len(MARKER_LINE)
        filler = "x" * filler_len + "\n"
        body = "head\n" + filler + row + MARKER_LINE
        expected = "head\n" + filler + _notice(1) + MARKER_LINE
        self.assertEqual(render_report.fit_body(body), (expected, 1))

    def test_over_limit_with_sixteen_rows_drops_a_block_of_two(self) -> None:
        rows = [_row("high", i, width=50) for i in range(16)]
        rows_text = "".join(rows)
        filler_len = BODY_LIMIT + 1 - len("head\n") - 1 - len(rows_text) - len(MARKER_LINE)
        filler = "x" * filler_len + "\n"
        body = "head\n" + filler + rows_text + MARKER_LINE
        expected = "head\n" + filler + "".join(rows[:14]) + _notice(2) + MARKER_LINE
        self.assertEqual(render_report.fit_body(body), (expected, 2))

    def test_only_exact_high_and_warn_prefixes_are_dropped(self) -> None:
        uncounted = [
            "| warning | not a finding |\n",
            " | warn | leading space |\n",
            "| high|no space |\n",
        ]
        warn_row = _row("warn")
        fixed = len("head\n") + len("".join(uncounted)) + len(warn_row) + len(MARKER_LINE)
        filler_len = BODY_LIMIT + 1 - fixed - 1
        filler = "x" * filler_len + "\n"
        body = "head\n" + filler + "".join(uncounted) + warn_row + MARKER_LINE
        expected = "head\n" + filler + "".join(uncounted) + _notice(1) + MARKER_LINE
        self.assertEqual(render_report.fit_body(body), (expected, 1))

    def test_rows_dropped_without_marker_insert_no_notice(self) -> None:
        remaining = "head\n" + "x" * (BODY_LIMIT - 6) + "\n"
        body = remaining + _row("high")
        self.assertEqual(render_report.fit_body(body), (remaining, 1))

    def test_representative_small_body_is_returned_unchanged(self) -> None:
        body = (
            "Status line\n\n"
            "| Severity | Rule | Account | Fingerprint | Message |\n"
            "| --- | --- | --- | --- | --- |\n"
            + _row("high", 1)
            + _row("warn", 2)
            + "\n"
            + MARKER_LINE
        )
        self.assertEqual(render_report.fit_body(body), (body, 0))


if __name__ == "__main__":
    unittest.main()
