#!/usr/bin/env python3
"""Focused boundary tests for render_report.escape (issue #232)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import escape  # noqa: E402


class TestEscape(unittest.TestCase):
    """Pin boundary and representative behaviour of escape."""

    def test_boundary_empty_string_returns_empty_string(self) -> None:
        self.assertEqual(escape(""), "")

    def test_representative_plain_values_pass_through(self) -> None:
        self.assertEqual(escape("hello world"), "hello world")
        self.assertEqual(escape("flag-drift"), "flag-drift")
        self.assertEqual(escape("こんにちは"), "こんにちは")

    def test_boundary_non_string_values_are_stringified(self) -> None:
        self.assertEqual(escape(None), "None")
        self.assertEqual(escape(0), "0")
        self.assertEqual(escape(False), "False")

    def test_boundary_line_endings_collapse_to_single_space(self) -> None:
        self.assertEqual(escape("\n"), " ")
        self.assertEqual(escape("\r"), " ")
        self.assertEqual(escape("\r\n"), " ")
        self.assertEqual(escape("a\nb\rc\r\nd"), "a b c d")

    def test_boundary_markdown_specials_and_backslash_are_escaped(self) -> None:
        self.assertEqual(escape("\\"), "\\\\")
        self.assertEqual(escape("\\*_[]<>#|~`&"), r"\\\*\_\[\]\<\>\#\|\~\`\&")

    def test_boundary_mentions_are_broken_with_entity_only_when_standalone(self) -> None:
        self.assertEqual(escape("@all"), "@&#8203;all")
        self.assertEqual(escape("contact @alice"), "contact @&#8203;alice")
        self.assertEqual(escape("@"), "@")
        self.assertEqual(escape("a@b"), "a@b")
        self.assertEqual(escape("/@alice"), "/@alice")
        self.assertNotIn("\u200b", escape("@all"))

    def test_boundary_bidi_and_zero_width_characters_are_stripped(self) -> None:
        self.assertEqual(escape("a\u202eb"), "ab")
        self.assertEqual(escape("a\u200bb"), "ab")
        self.assertEqual(escape("\u2066a\u2069"), "a")

    def test_boundary_combined_hostile_input_escapes_all_constructs(self) -> None:
        self.assertEqual(escape("*bold*\n@all|pipe"), r"\*bold\* @&#8203;all\|pipe")

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.escape, escape)


if __name__ == "__main__":
    unittest.main()
