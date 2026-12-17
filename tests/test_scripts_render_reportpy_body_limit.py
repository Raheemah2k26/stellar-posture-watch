#!/usr/bin/env python3
"""Pin the boundary behaviour of BODY_LIMIT in scripts/render_report.py (issue #220).

BODY_LIMIT is the issue body ceiling. fit_body() leaves a body at exactly the ceiling
alone, trims finding rows when the body is one character over, and leaves an over-limit
body with no finding rows untouched because only finding rows are droppable. A
representative small document renders unchanged.

No production code is changed. fit_body() only removes finding rows and inserts
DROP_NOTICE before the hidden state marker; the marker stays last and decodable, and
escaping of the remaining body is untouched.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

ROW = "| high | `r` | `a` | `ffffffffffff` | m |\n"
LONG_ROW = "| high | `r` | `a` | `ffffffffffff` | " + "m" * 300 + " |\n"
MARKER = f"{render_report.MARKER_PREFIX}W10{render_report.MARKER_SUFFIX}\n"


def _body_of_length(total: int, row: str) -> str:
    tail = "head\n" + row + MARKER
    pad = total - len(tail) - 1
    if pad < 0:
        raise AssertionError(f"cannot build a body of {total} characters from {len(tail)}")
    return "x" * pad + "\n" + tail


class TestBodyLimitConstant(unittest.TestCase):
    def test_value_is_pinned_to_65536(self) -> None:
        self.assertEqual(render_report.BODY_LIMIT, 65_536)

    def test_body_at_exact_limit_is_returned_unchanged(self) -> None:
        body = _body_of_length(render_report.BODY_LIMIT, ROW)
        self.assertEqual(len(body), render_report.BODY_LIMIT)
        self.assertEqual(render_report.fit_body(body), (body, 0))

    def test_body_one_over_limit_drops_the_row_and_fits_under_the_limit(self) -> None:
        body = _body_of_length(render_report.BODY_LIMIT + 1, LONG_ROW)
        self.assertEqual(len(body), render_report.BODY_LIMIT + 1)
        trimmed, dropped = render_report.fit_body(body)
        self.assertEqual(dropped, 1)
        self.assertLessEqual(len(trimmed), render_report.BODY_LIMIT)
        self.assertNotIn(LONG_ROW, trimmed)
        notice = render_report.DROP_NOTICE.format(dropped=1, limit=render_report.BODY_LIMIT)
        self.assertIn(notice, trimmed)
        self.assertTrue(trimmed.endswith(notice + MARKER))
        last_line = trimmed.splitlines()[-1]
        self.assertTrue(last_line.startswith(render_report.MARKER_PREFIX))
        self.assertEqual(render_report.decode_state(last_line), [])

    def test_over_limit_body_without_finding_rows_is_left_alone(self) -> None:
        body = "x" * (render_report.BODY_LIMIT + 1)
        self.assertEqual(render_report.fit_body(body), (body, 0))

    def test_representative_small_body_is_returned_unchanged(self) -> None:
        body = "head\n" + ROW + MARKER
        self.assertLess(len(body), render_report.BODY_LIMIT)
        self.assertEqual(render_report.fit_body(body), (body, 0))


if __name__ == "__main__":
    unittest.main()
