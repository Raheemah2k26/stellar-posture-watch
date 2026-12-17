#!/usr/bin/env python3
"""Boundary tests for render_report.MENTION (issue #227).

MENTION is the regex used by escape() and fenced() to break GitHub @mentions with a
zero-width space entity so hostile chain strings cannot notify users or @all. Pinning
its lookbehind and 1..39 character length boundaries catches regressions before they
reach a rendered tracking issue.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # type: ignore[import-not-found]  # noqa: E402


def _rewrite(text: str) -> str:
    return render_report.MENTION.sub(lambda m: "@&#8203;" + m.group(1), text)


class TestMentionBoundary(unittest.TestCase):
    """Pin boundary and non-boundary matching for MENTION."""

    def test_boundary_zero_word_chars_does_not_match(self) -> None:
        for sample in ("@", "@ ", "@!", "@-user", "@."):
            with self.subTest(sample=sample):
                self.assertIsNone(render_report.MENTION.search(sample))
                self.assertEqual(_rewrite(sample), sample)

    def test_boundary_single_word_char_matches(self) -> None:
        for handle in ("a", "1", "_"):
            with self.subTest(handle=handle):
                match = render_report.MENTION.search(f"@{handle}")
                self.assertIsNotNone(match)
                assert match is not None
                self.assertEqual(match.group(1), handle)
                self.assertEqual(_rewrite(f"@{handle}"), f"@&#8203;{handle}")

    def test_boundary_39_char_handle_matches_in_full(self) -> None:
        handle = "a" * 39
        match = render_report.MENTION.search(f"@{handle}")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.group(1), handle)
        self.assertEqual(match.span(), (0, 40))

    def test_boundary_40_char_handle_caps_at_39_chars(self) -> None:
        handle = "a" * 40
        match = render_report.MENTION.search(f"@{handle}")
        self.assertIsNotNone(match)
        assert match is not None
        self.assertEqual(match.group(1), "a" * 39)
        self.assertEqual(match.span(), (0, 40))
        self.assertEqual(_rewrite(f"@{handle}"), "@&#8203;" + "a" * 40)

    def test_boundary_preceded_by_word_char_or_slash_does_not_match(self) -> None:
        for sample in ("user@example.com", "a@b", "9@team", "_@ops", "org/@team", "/@alice"):
            with self.subTest(sample=sample):
                self.assertIsNone(render_report.MENTION.search(sample))
                self.assertEqual(_rewrite(sample), sample)

    def test_boundary_preceded_by_non_word_non_slash_matches(self) -> None:
        cases = [
            ("@all", "@&#8203;all"),
            ("hi @alice", "hi @&#8203;alice"),
            ("(@bob)", "(@&#8203;bob)"),
            ("[@carol]", "[@&#8203;carol]"),
            ("-@dave", "-@&#8203;dave"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(_rewrite(raw), expected)

    def test_non_boundary_plain_text_and_empty_string_unchanged(self) -> None:
        for sample in ("", "stellar posture watch", "no mentions here 123"):
            with self.subTest(sample=sample):
                self.assertIsNone(render_report.MENTION.search(sample))
                self.assertEqual(_rewrite(sample), sample)

    def test_multiple_mentions_in_one_string(self) -> None:
        raw = "ping @all and @alice, not ops@example.com or org/@team"
        expected = "ping @&#8203;all and @&#8203;alice, not ops@example.com or org/@team"
        self.assertEqual(_rewrite(raw), expected)


if __name__ == "__main__":
    unittest.main()
