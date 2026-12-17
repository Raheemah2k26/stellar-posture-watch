#!/usr/bin/env python3
"""Focused boundary tests for render_report.fenced (issue #233)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import fenced  # noqa: E402


class TestFenced(unittest.TestCase):
    """Pin boundary and representative behaviour of fenced."""

    def test_boundary_empty_string_wraps_in_empty_backticks(self) -> None:
        self.assertEqual(fenced(""), "``")

    def test_representative_plain_rule_id_is_wrapped_unchanged(self) -> None:
        self.assertEqual(fenced("flag-drift"), "`flag-drift`")
        self.assertEqual(fenced("acct-missing"), "`acct-missing`")

    def test_boundary_non_string_values_are_stringified(self) -> None:
        self.assertEqual(fenced(None), "`None`")
        self.assertEqual(fenced(0), "`0`")
        self.assertEqual(fenced(False), "`False`")

    def test_boundary_pipe_is_escaped_before_wrapping(self) -> None:
        self.assertEqual(fenced("a|b"), r"`a\|b`")

    def test_boundary_backtick_becomes_html_entity(self) -> None:
        self.assertEqual(fenced("a`b"), "`a&#96;b`")

    def test_boundary_pipe_and_backtick_do_not_interfere(self) -> None:
        self.assertEqual(fenced("a|b`c"), r"`a\|b&#96;c`")

    def test_boundary_mentions_are_broken_with_entity_only_when_standalone(self) -> None:
        self.assertEqual(fenced("@all"), "`@&#8203;all`")
        self.assertEqual(fenced("rule @alice"), "`rule @&#8203;alice`")
        self.assertEqual(fenced("@"), "`@`")
        self.assertEqual(fenced("a@b"), "`a@b`")
        self.assertEqual(fenced("/@alice"), "`/@alice`")
        self.assertNotIn("\u200b", fenced("@all"))

    def test_boundary_markdown_specials_other_than_pipe_and_backtick_pass_through(self) -> None:
        self.assertEqual(fenced("*bold*"), "`*bold*`")
        self.assertEqual(fenced("_under_"), "`_under_`")

    def test_boundary_newline_is_not_escaped_by_fenced(self) -> None:
        self.assertEqual(fenced("a\nb"), "`a\nb`")

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.fenced, fenced)


if __name__ == "__main__":
    unittest.main()
