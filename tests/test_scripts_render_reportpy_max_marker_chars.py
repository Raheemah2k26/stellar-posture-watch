#!/usr/bin/env python3
"""Focused boundary tests for `MAX_MARKER_CHARS` in scripts/render_report.py."""

from __future__ import annotations

import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402


def finding(index: int, message: str) -> dict[str, str]:
    return {
        "account": "G",
        "fingerprint": hashlib.sha256(str(index).encode()).hexdigest(),
        "message": message,
        "rule": "r",
        "severity": "high",
    }


def decode(encoded: str) -> list[dict[str, str]]:
    padding = "=" * (-len(encoded) % 4)
    entries: list[dict[str, str]] = json.loads(base64.urlsafe_b64decode(encoded + padding))
    return entries


def marker_of(encoded: str) -> str:
    return f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"


class TestMaxMarkerCharsBoundary(unittest.TestCase):
    def test_constant_is_pinned_to_20000(self) -> None:
        self.assertEqual(render_report.MAX_MARKER_CHARS, 20_000)

    def test_marker_at_the_exact_ceiling_is_kept_whole(self) -> None:
        entry = finding(0, "a" * 14836)
        encoded, omitted = render_report.encode_state([entry])
        marker = marker_of(encoded)
        self.assertEqual(len(marker), 20000)
        self.assertEqual(len(marker), render_report.MAX_MARKER_CHARS)
        self.assertEqual(omitted, 0)
        entries = decode(encoded)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["message"], "a" * 14836)
        decoded = render_report.decode_state(marker)
        self.assertIsNotNone(decoded)
        self.assertEqual((decoded or [])[0]["fingerprint"], entry["fingerprint"])

    def test_marker_over_the_ceiling_by_two_chars_drops_the_entry(self) -> None:
        entry = finding(0, "a" * 14837)
        encoded, omitted = render_report.encode_state([entry])
        self.assertEqual(encoded, "W10")
        self.assertEqual(omitted, 1)
        self.assertEqual(decode(encoded), [])
        self.assertEqual(len(marker_of(encoded)), 35)
        self.assertLessEqual(len(marker_of(encoded)), render_report.MAX_MARKER_CHARS)

    def test_representative_small_marker_is_well_under_the_ceiling(self) -> None:
        entries = [finding(0, "a" * 100), finding(1, "b" * 100)]
        encoded, omitted = render_report.encode_state(entries)
        marker = marker_of(encoded)
        self.assertEqual(omitted, 0)
        self.assertEqual(len(marker), 671)
        self.assertLess(len(marker), render_report.MAX_MARKER_CHARS)
        decoded_entries = decode(encoded)
        self.assertEqual(len(decoded_entries), 2)
        self.assertEqual(
            sorted(entry["message"] for entry in decoded_entries),
            ["a" * 100, "b" * 100],
        )


if __name__ == "__main__":
    unittest.main()
