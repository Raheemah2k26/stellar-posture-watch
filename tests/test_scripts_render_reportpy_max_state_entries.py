#!/usr/bin/env python3
"""Focused boundary tests for `MAX_STATE_ENTRIES` in scripts/render_report.py."""

from __future__ import annotations

import base64
import hashlib
import inspect
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402


def finding(index: int) -> dict[str, str]:
    return {
        "account": "G",
        "fingerprint": hashlib.sha256(f"entry-{index}".encode()).hexdigest(),
        "message": "",
        "rule": "r",
        "severity": "high",
    }


def decode(encoded: str) -> list[dict[str, str]]:
    padding = "=" * (-len(encoded) % 4)
    entries: list[dict[str, str]] = json.loads(base64.urlsafe_b64decode(encoded + padding))
    return entries


class TestMaxStateEntriesBoundary(unittest.TestCase):
    def test_constant_is_pinned_to_200(self) -> None:
        self.assertEqual(render_report.MAX_STATE_ENTRIES, 200)

    def test_default_budget_is_the_constant(self) -> None:
        signature = inspect.signature(render_report.encode_state)
        self.assertEqual(signature.parameters["budget"].default, 200)
        args = render_report.parse_args(
            [
                "--report",
                "report.json",
                "--out",
                "body.md",
                "--as-of",
                "2026-11-03",
                "--config",
                "policy.toml",
                "--gauge-ref",
                "da656733fff839d5cf20f795460f4365a7254257",
                "--exit-code",
                "0",
            ]
        )
        self.assertEqual(args.max_state_entries, 200)

    def test_one_below_the_budget_keeps_103_of_199(self) -> None:
        findings = [finding(index) for index in range(199)]
        encoded, omitted = render_report.encode_state(findings, render_report.MAX_STATE_ENTRIES)
        self.assertEqual(omitted, 96)
        self.assertEqual(len(decode(encoded)), 103)

    def test_budget_boundary_of_200_keeps_100_of_200(self) -> None:
        findings = [finding(index) for index in range(200)]
        encoded, omitted = render_report.encode_state(findings, render_report.MAX_STATE_ENTRIES)
        entries = decode(encoded)
        self.assertEqual(omitted, 100)
        self.assertEqual(len(entries), 100)
        ordered = sorted(findings, key=lambda entry: entry["fingerprint"])
        self.assertEqual(
            [entry["fingerprint"] for entry in entries],
            [entry["fingerprint"] for entry in ordered[:100]],
        )
        marker_length = (
            len(render_report.MARKER_PREFIX) + len(encoded) + len(render_report.MARKER_SUFFIX)
        )
        self.assertEqual(marker_length, 18567)

    def test_one_above_the_budget_drops_one_more(self) -> None:
        findings = [finding(index) for index in range(201)]
        encoded, omitted = render_report.encode_state(findings, render_report.MAX_STATE_ENTRIES)
        self.assertEqual(omitted, 101)
        self.assertEqual(len(decode(encoded)), 100)

    def test_representative_small_set_is_encoded_whole(self) -> None:
        findings = [finding(index) for index in range(3)]
        encoded, omitted = render_report.encode_state(findings, render_report.MAX_STATE_ENTRIES)
        self.assertEqual(omitted, 0)
        entries = decode(encoded)
        self.assertEqual(len(entries), 3)
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        self.assertEqual(len(marker), 590)
        decoded = render_report.decode_state(marker)
        self.assertIsNotNone(decoded)
        self.assertEqual(
            [entry["fingerprint"] for entry in decoded or []],
            [
                entry["fingerprint"]
                for entry in sorted(findings, key=lambda item: item["fingerprint"])
            ],
        )


if __name__ == "__main__":
    unittest.main()
