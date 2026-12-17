#!/usr/bin/env python3
"""Focused boundary tests for render_report.HEX64 (issue #225)."""

from __future__ import annotations

import base64
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import (  # noqa: E402
    HEX64,
    MARKER_PREFIX,
    MARKER_SUFFIX,
    Refused,
    collect_findings,
    decode_state,
)

VALID = "0123456789abcdef" * 4


def _marker(fingerprint: str) -> str:
    entry = {
        "account": "GABC",
        "fingerprint": fingerprint,
        "rule": "flag-drift",
        "severity": "high",
    }
    payload = json.dumps([entry], separators=(",", ":"), sort_keys=True)
    encoded = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return f"{MARKER_PREFIX}{encoded}{MARKER_SUFFIX}"


def _report(fingerprint: object) -> dict[str, object]:
    return {
        "accounts": [
            {
                "snapshot": {"id": "GABC"},
                "findings": [
                    {
                        "severity": "high",
                        "fingerprint": fingerprint,
                        "rule_id": "flag-drift",
                        "message": "m",
                    }
                ],
            }
        ]
    }


class TestHex64Boundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.HEX64."""

    def test_exact_pattern(self) -> None:
        self.assertEqual(HEX64.pattern, r"^[0-9a-f]{64}$")

    def test_boundary_63_characters_is_rejected(self) -> None:
        self.assertIsNone(HEX64.match("a" * 63))

    def test_boundary_64_characters_is_accepted(self) -> None:
        for value in ("0" * 64, "f" * 64, VALID, "a" * 64):
            with self.subTest(value=value):
                self.assertIsNotNone(HEX64.match(value))

    def test_boundary_65_characters_is_rejected(self) -> None:
        self.assertIsNone(HEX64.match("a" * 65))

    def test_every_lowercase_hex_digit_is_accepted(self) -> None:
        for char in "0123456789abcdef":
            with self.subTest(char=char):
                self.assertIsNotNone(HEX64.match(char * 64))

    def test_uppercase_and_non_hex_characters_are_rejected(self) -> None:
        for value in ("A" * 64, "a" * 63 + "G", "g" * 64, "a" * 63 + " ", "a" * 63 + "-"):
            with self.subTest(value=value):
                self.assertIsNone(HEX64.match(value))

    def test_empty_and_short_inputs_are_rejected(self) -> None:
        for value in ("", "a", "abc123", "0" * 63):
            with self.subTest(value=value):
                self.assertIsNone(HEX64.match(value))

    def test_anchors_refuse_leading_and_trailing_noise(self) -> None:
        for value in (" " + "a" * 64, "a" * 64 + " ", "a" * 64 + "b", "x" + "a" * 63):
            with self.subTest(value=value):
                self.assertIsNone(HEX64.match(value))

    def test_dollar_anchor_matches_before_a_single_trailing_newline(self) -> None:
        # Python's `$` also matches immediately before a final newline, so this pins the
        # current anchored-pattern contract and makes any change to the anchor visible.
        self.assertIsNotNone(HEX64.match("a" * 64 + "\n"))
        self.assertIsNone(HEX64.match("a" * 64 + "\n\n"))

    def test_collect_findings_accepts_64_hex_and_refuses_boundary_fingerprints(self) -> None:
        findings = collect_findings(_report(VALID), Path("policy.toml"))
        self.assertEqual(findings[0]["fingerprint"], VALID)
        for value in ("a" * 63, "a" * 65, "A" * 64, "g" * 64, "", None):
            with self.subTest(value=value):
                with self.assertRaises(Refused) as ctx:
                    collect_findings(_report(value), Path("policy.toml"))
                self.assertIn("64-character fingerprint", str(ctx.exception))

    def test_decode_state_accepts_64_hex_and_refuses_boundary_fingerprints(self) -> None:
        decoded = decode_state(_marker(VALID))
        self.assertIsNotNone(decoded)
        assert decoded is not None
        self.assertEqual(decoded[0]["fingerprint"], VALID)
        for value in ("a" * 63, "a" * 65, "A" * 64, "g" * 64, ""):
            with self.subTest(value=value):
                with self.assertRaises(Refused) as ctx:
                    decode_state(_marker(value))
                self.assertIn("fingerprint field is not valid", str(ctx.exception))

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.HEX64, HEX64)


if __name__ == "__main__":
    unittest.main()
