#!/usr/bin/env python3
"""Boundary tests for render_report.LINE_BREAK (issue #228).

LINE_BREAK is the regex used by cell() to collapse LF and CRLF along with surrounding
spaces and horizontal tabs into a single space, preventing a chain-derived value from
ending a markdown table row or opening an indented markdown block. Pinning its exact
boundaries ensures a regression is caught directly.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # type: ignore[import-not-found]  # noqa: E402


class TestLineBreakBoundary(unittest.TestCase):
    """Pin boundary and non-boundary matching for LINE_BREAK."""

    def test_boundary_bare_lf_and_crlf_collapse_to_single_space(self) -> None:
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "\n"), " ")
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "\r\n"), " ")

    def test_boundary_surrounding_spaces_and_tabs_are_consumed(self) -> None:
        cases = [
            ("a   \n   b", "a b"),
            ("a\t\n\tb", "a b"),
            ("a \t \r\n \t b", "a b"),
            ("  \n\t", " "),
            ("\t\r\n  ", " "),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(render_report.LINE_BREAK.sub(" ", raw), expected)

    def test_boundary_bare_cr_without_lf_does_not_match(self) -> None:
        # Bare CR is handled by _NEWLINE in escape(), not by LINE_BREAK.
        self.assertIsNone(render_report.LINE_BREAK.search("a\rb"))
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "a\rb"), "a\rb")

    def test_boundary_double_cr_before_lf_preserves_leading_cr(self) -> None:
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "a\r\r\nb"), "a\r b")

    def test_boundary_consecutive_line_breaks_each_replace_separately(self) -> None:
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "a\n\nb"), "a  b")
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "a\r\n\r\nb"), "a  b")

    def test_boundary_vertical_tab_and_form_feed_are_not_consumed(self) -> None:
        self.assertEqual(render_report.LINE_BREAK.sub(" ", "a\v\n\fb"), "a\v \fb")

    def test_non_boundary_single_line_and_empty_string_unchanged(self) -> None:
        for sample in ("", "hello world", "leading  \t  trailing"):
            with self.subTest(sample=sample):
                self.assertIsNone(render_report.LINE_BREAK.search(sample))
                self.assertEqual(render_report.LINE_BREAK.sub(" ", sample), sample)

    def test_non_boundary_multiline_table_row_injection_is_flattened(self) -> None:
        raw = "first line  \n\t| injected | cell |"
        self.assertEqual(render_report.LINE_BREAK.sub(" ", raw), "first line | injected | cell |")


if __name__ == "__main__":
    unittest.main()
