#!/usr/bin/env python3
"""Focused boundary tests for `BODY_LIMIT` in scripts/render_report.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

MARKER_LINE = f"{render_report.MARKER_PREFIX}W10{render_report.MARKER_SUFFIX}\n"


def row_text(message_length: int) -> str:
    return "| high | `rule` | `acct` | `abc` | " + "m" * message_length + " |\n"


def body_with_single_row(total_length: int, message_length: int) -> tuple[str, str, str]:
    row = row_text(message_length)
    filler = "x" * (total_length - len(row) - len(MARKER_LINE) - 1) + "\n"
    body = filler + row + MARKER_LINE
    if len(body) != total_length:
        raise AssertionError(f"built body of {len(body)} chars, wanted {total_length}")
    return filler, row, body


class TestBodyLimitBoundary(unittest.TestCase):
    def test_constant_is_pinned_to_65536(self) -> None:
        self.assertEqual(render_report.BODY_LIMIT, 65_536)

    def test_body_at_the_exact_limit_is_returned_unchanged(self) -> None:
        _, _, body = body_with_single_row(65_536, 300)
        self.assertEqual(len(body), render_report.BODY_LIMIT)
        trimmed, dropped = render_report.fit_body(body)
        self.assertEqual(trimmed, body)
        self.assertEqual(dropped, 0)
        self.assertNotIn("were left out", trimmed)

    def test_body_one_char_over_the_limit_drops_the_row(self) -> None:
        filler, _, body = body_with_single_row(65_537, 300)
        trimmed, dropped = render_report.fit_body(body)
        expected = (
            filler
            + render_report.DROP_NOTICE.format(dropped=1, limit=render_report.BODY_LIMIT)
            + MARKER_LINE
        )
        self.assertEqual(dropped, 1)
        self.assertEqual(trimmed, expected)
        self.assertLessEqual(len(trimmed), render_report.BODY_LIMIT)
        self.assertTrue(trimmed.splitlines()[-1].startswith(render_report.MARKER_PREFIX))
        self.assertIsNotNone(render_report.decode_state(trimmed))

    def test_representative_under_limit_body_with_rows_is_untouched(self) -> None:
        body = "# Heading\n\n" + row_text(40) + row_text(40) + MARKER_LINE
        self.assertLess(len(body), render_report.BODY_LIMIT)
        self.assertEqual(render_report.fit_body(body), (body, 0))

    def test_representative_over_limit_body_drops_its_long_row(self) -> None:
        filler, _, body = body_with_single_row(66_036, 1500)
        trimmed, dropped = render_report.fit_body(body)
        expected = (
            filler
            + render_report.DROP_NOTICE.format(dropped=1, limit=render_report.BODY_LIMIT)
            + MARKER_LINE
        )
        self.assertEqual(dropped, 1)
        self.assertEqual(trimmed, expected)
        self.assertLessEqual(len(trimmed), render_report.BODY_LIMIT)
        self.assertNotIn("| high |", trimmed)


if __name__ == "__main__":
    unittest.main()
