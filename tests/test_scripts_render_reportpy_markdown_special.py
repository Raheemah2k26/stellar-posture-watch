#!/usr/bin/env python3
"""Boundary tests for render_report.MARKDOWN_SPECIAL (issue #226).

MARKDOWN_SPECIAL is the regex that escape() uses to backslash-escape GitHub-flavored
markdown characters from chain-derived strings. Pinning its exact character class and
capture-group contract ensures a regression is caught before hostile text reaches a
rendered tracking issue.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # type: ignore[import-not-found]  # noqa: E402

EXPECTED_SPECIAL_CHARS = r"\*_[]<>#|~`&"


class TestMarkdownSpecialBoundary(unittest.TestCase):
    """Pin boundary and non-boundary matching for MARKDOWN_SPECIAL."""

    def test_each_special_character_is_matched_and_captured(self) -> None:
        for ch in EXPECTED_SPECIAL_CHARS:
            with self.subTest(char=ch):
                match = render_report.MARKDOWN_SPECIAL.search(ch)
                self.assertIsNotNone(match)
                assert match is not None
                self.assertEqual(match.group(1), ch)
                self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", ch), f"\\{ch}")

    def test_exact_printable_ascii_character_class(self) -> None:
        matched = {
            chr(code)
            for code in range(32, 127)
            if render_report.MARKDOWN_SPECIAL.search(chr(code)) is not None
        }
        self.assertEqual(matched, set(EXPECTED_SPECIAL_CHARS))

    def test_boundary_empty_string_has_no_match(self) -> None:
        self.assertIsNone(render_report.MARKDOWN_SPECIAL.search(""))
        self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", ""), "")

    def test_boundary_all_specials_adjacent(self) -> None:
        result = render_report.MARKDOWN_SPECIAL.sub(r"\\\1", EXPECTED_SPECIAL_CHARS)
        expected = "".join(f"\\{ch}" for ch in EXPECTED_SPECIAL_CHARS)
        self.assertEqual(result, expected)

    def test_boundary_repeated_specials_are_each_escaped(self) -> None:
        self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", "**"), r"\*\*")
        self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", r"\\"), r"\\\\")
        self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", "||"), r"\|\|")

    def test_non_boundary_plain_text_passes_through_unchanged(self) -> None:
        samples = [
            "hello world 123",
            "example.com/path?a=1-2+3",
            "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN7",
            "(),.:;'\"!@$%^-+=/",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertIsNone(render_report.MARKDOWN_SPECIAL.search(sample))
                self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", sample), sample)

    def test_mixed_text_escapes_only_special_characters(self) -> None:
        raw = "[click](https://example.com) *bold* & <b>tag</b> | cell"
        expected = r"\[click\](https://example.com) \*bold\* \& \<b\>tag\</b\> \| cell"
        self.assertEqual(render_report.MARKDOWN_SPECIAL.sub(r"\\\1", raw), expected)


if __name__ == "__main__":
    unittest.main()
