#!/usr/bin/env python3
"""Pin the boundary behaviour of MAX_STATE_ENTRIES in scripts/render_report.py (issue #218).

MAX_STATE_ENTRIES is the default entry budget for encode_state() and the default of the
--max-state-entries flag. These tests pin its value, its use as the default budget, and
the exact entry-count boundary: a full budget is kept and one entry over is omitted.
The character ceiling is raised with a patch in the count-boundary tests so they isolate
the entry count from MAX_MARKER_CHARS.

No production code is changed. The hidden state marker keeps its base64url payload and
the round trip through decode_state() is pinned to leave a hostile message untouched.
"""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402


def _finding(index: int, message: str = "") -> render_report.Finding:
    return {
        "account": "a",
        "fingerprint": f"{index:064x}",
        "message": message,
        "rule": "r",
        "severity": "high",
    }


def _marker(encoded: str) -> str:
    return f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"


class TestMaxStateEntriesConstant(unittest.TestCase):
    def test_value_is_pinned_to_200(self) -> None:
        self.assertEqual(render_report.MAX_STATE_ENTRIES, 200)

    def test_boundary_exactly_max_state_entries_is_kept_in_full(self) -> None:
        findings = [_finding(i) for i in range(render_report.MAX_STATE_ENTRIES)]
        with patch.object(render_report, "MAX_MARKER_CHARS", 1_000_000):
            encoded, omitted = render_report.encode_state(findings)
        self.assertEqual(omitted, 0)
        decoded = render_report.decode_state(_marker(encoded))
        self.assertIsNotNone(decoded)
        self.assertEqual(len(decoded), render_report.MAX_STATE_ENTRIES)  # type: ignore[arg-type]
        self.assertEqual(
            [f["fingerprint"] for f in decoded],  # type: ignore[union-attr]
            [f["fingerprint"] for f in findings],
        )

    def test_boundary_one_over_max_state_entries_omits_the_excess(self) -> None:
        findings = [_finding(i) for i in range(render_report.MAX_STATE_ENTRIES + 1)]
        with patch.object(render_report, "MAX_MARKER_CHARS", 1_000_000):
            encoded, omitted = render_report.encode_state(findings)
        self.assertEqual(omitted, 1)
        decoded = render_report.decode_state(_marker(encoded))
        self.assertIsNotNone(decoded)
        self.assertEqual(len(decoded), render_report.MAX_STATE_ENTRIES)  # type: ignore[arg-type]
        kept = {f["fingerprint"] for f in decoded}  # type: ignore[union-attr]
        self.assertNotIn(findings[-1]["fingerprint"], kept)

    def test_default_budget_is_the_constant(self) -> None:
        default = inspect.signature(render_report.encode_state).parameters["budget"].default
        self.assertEqual(default, render_report.MAX_STATE_ENTRIES)
        findings = [_finding(i) for i in range(render_report.MAX_STATE_ENTRIES + 1)]
        with patch.object(render_report, "MAX_MARKER_CHARS", 1_000_000):
            _, omitted = render_report.encode_state(findings)
        self.assertEqual(omitted, 1)

    def test_cli_default_max_state_entries_is_the_constant(self) -> None:
        args = render_report.parse_args(
            [
                "--report",
                "report.json",
                "--out",
                "body.md",
                "--as-of",
                "2026-11-03",
                "--config",
                "gauge.toml",
                "--gauge-ref",
                "da656733fff839d5cf20f795460f4365a7254257",
                "--exit-code",
                "0",
            ]
        )
        self.assertEqual(args.max_state_entries, render_report.MAX_STATE_ENTRIES)

    def test_representative_non_boundary_input_keeps_every_finding(self) -> None:
        findings = [_finding(i) for i in range(3)]
        encoded, omitted = render_report.encode_state(findings)
        self.assertEqual(omitted, 0)
        self.assertRegex(encoded, r"^[A-Za-z0-9_-]+$")
        decoded = render_report.decode_state(_marker(encoded))
        self.assertIsNotNone(decoded)
        self.assertEqual(
            [f["fingerprint"] for f in decoded],  # type: ignore[union-attr]
            [f["fingerprint"] for f in findings],
        )

    def test_hostile_message_round_trips_inside_state_marker(self) -> None:
        message = "--> | `x` *bold* @all\r\nnewline " + chr(0x202E) + "end"
        finding = _finding(0, message)
        encoded, omitted = render_report.encode_state([finding])
        self.assertEqual(omitted, 0)
        self.assertRegex(encoded, r"^[A-Za-z0-9_-]+$")
        decoded = render_report.decode_state(_marker(encoded))
        self.assertIsNotNone(decoded)
        self.assertEqual(decoded[0]["message"], message)  # type: ignore[index]


if __name__ == "__main__":
    unittest.main()
