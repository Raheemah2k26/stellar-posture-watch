#!/usr/bin/env python3
"""Pin the boundary behaviour of DROP_NOTICE in scripts/render_report.py (issue #221).

DROP_NOTICE is the notice fit_body() inserts when finding rows are dropped to fit the
issue body ceiling. Its exact wording, markdown emphasis and newline boundaries are
pinned, along with the smallest dropped count at the issue ceiling and a representative
larger dropped count. fit_body() inserts the formatted notice immediately before the
hidden state marker, which stays last and decodable.

No production code is changed. The notice is literal markdown and never passes through
escape(); the state marker is only moved by line insertion, never rewritten.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

MARKER = f"{render_report.MARKER_PREFIX}W10{render_report.MARKER_SUFFIX}\n"
LONG_ROW = "| high | `r` | `a` | `ffffffffffff` | " + "m" * 300 + " |\n"
EXPECTED_TEMPLATE = (
    "\n_{dropped} finding row(s) were left out of this body to stay under the "
    "{limit}-character issue limit; the state marker still carries the full open set._\n"
)


def _body_over_limit_by_one() -> str:
    total = render_report.BODY_LIMIT + 1
    tail = "head\n" + LONG_ROW + MARKER
    return "x" * (total - len(tail) - 1) + "\n" + tail


class TestDropNoticeConstant(unittest.TestCase):
    def test_exact_template_is_pinned(self) -> None:
        self.assertEqual(render_report.DROP_NOTICE, EXPECTED_TEMPLATE)

    def test_boundary_minimum_dropped_one_at_issue_limit(self) -> None:
        rendered = render_report.DROP_NOTICE.format(dropped=1, limit=65_536)
        self.assertEqual(
            rendered,
            "\n_1 finding row(s) were left out of this body to stay under the "
            "65536-character issue limit; the state marker still carries the full open set._\n",
        )
        self.assertTrue(rendered.startswith("\n_"))
        self.assertTrue(rendered.endswith("._\n"))

    def test_representative_larger_dropped_count_formats_both_numbers(self) -> None:
        rendered = render_report.DROP_NOTICE.format(dropped=1234, limit=1000)
        self.assertEqual(
            rendered,
            "\n_1234 finding row(s) were left out of this body to stay under the "
            "1000-character issue limit; the state marker still carries the full open set._\n",
        )
        self.assertNotIn("{", rendered)
        self.assertNotIn("}", rendered)

    def test_fit_body_inserts_the_formatted_notice_before_the_state_marker(self) -> None:
        body = _body_over_limit_by_one()
        trimmed, dropped = render_report.fit_body(body)
        self.assertEqual(dropped, 1)
        notice = render_report.DROP_NOTICE.format(dropped=dropped, limit=render_report.BODY_LIMIT)
        self.assertEqual(trimmed.count(notice), 1)
        self.assertTrue(trimmed.endswith(notice + MARKER))
        last_line = trimmed.splitlines()[-1]
        self.assertTrue(last_line.startswith(render_report.MARKER_PREFIX))
        self.assertEqual(render_report.decode_state(last_line), [])

    def test_notice_is_not_inserted_when_nothing_is_dropped(self) -> None:
        body = "head\n" + LONG_ROW + MARKER
        trimmed, dropped = render_report.fit_body(body)
        self.assertEqual(dropped, 0)
        self.assertEqual(trimmed, body)
        self.assertNotIn("were left out of this body", trimmed)


if __name__ == "__main__":
    unittest.main()
