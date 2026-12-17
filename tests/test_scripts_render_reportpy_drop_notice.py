#!/usr/bin/env python3
"""Focused boundary tests for `DROP_NOTICE` in scripts/render_report.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

TEMPLATE = (
    "\n_{dropped} finding row(s) were left out of this body to stay under the "
    "{limit}-character issue limit; the state marker still carries the full open set._\n"
)
MARKER_LINE = f"{render_report.MARKER_PREFIX}W10{render_report.MARKER_SUFFIX}\n"


def body_with_single_row(total_length: int) -> str:
    row = "| high | `rule` | `acct` | `abc` | " + "m" * 300 + " |\n"
    filler = "x" * (total_length - len(row) - len(MARKER_LINE) - 1) + "\n"
    body = filler + row + MARKER_LINE
    if len(body) != total_length:
        raise AssertionError(f"built body of {len(body)} chars, wanted {total_length}")
    return body


class TestDropNoticeBoundary(unittest.TestCase):
    def test_constant_is_the_expected_template(self) -> None:
        self.assertIsInstance(render_report.DROP_NOTICE, str)
        self.assertEqual(render_report.DROP_NOTICE, TEMPLATE)

    def test_boundary_zero_dropped_at_the_limit_renders_exactly(self) -> None:
        expected = (
            "\n_0 finding row(s) were left out of this body to stay under the "
            "65536-character issue limit; the state marker still carries the full open set._\n"
        )
        self.assertEqual(
            render_report.DROP_NOTICE.format(dropped=0, limit=render_report.BODY_LIMIT),
            expected,
        )

    def test_representative_notice_renders_exactly(self) -> None:
        expected = (
            "\n_7 finding row(s) were left out of this body to stay under the "
            "65536-character issue limit; the state marker still carries the full open set._\n"
        )
        self.assertEqual(
            render_report.DROP_NOTICE.format(dropped=7, limit=65_536),
            expected,
        )

    def test_fit_body_at_the_limit_emits_no_notice(self) -> None:
        body = body_with_single_row(render_report.BODY_LIMIT)
        trimmed, dropped = render_report.fit_body(body)
        self.assertEqual((trimmed, dropped), (body, 0))
        self.assertNotIn("were left out", trimmed)

    def test_fit_body_over_the_limit_emits_the_formatted_notice(self) -> None:
        body = body_with_single_row(render_report.BODY_LIMIT + 1)
        trimmed, dropped = render_report.fit_body(body)
        notice = render_report.DROP_NOTICE.format(dropped=1, limit=render_report.BODY_LIMIT)
        self.assertEqual(dropped, 1)
        self.assertEqual(trimmed.count(notice), 1)
        self.assertIn(notice, trimmed)
        self.assertLess(trimmed.index(notice), trimmed.index(MARKER_LINE))


if __name__ == "__main__":
    unittest.main()
