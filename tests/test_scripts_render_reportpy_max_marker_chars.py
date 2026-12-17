#!/usr/bin/env python3
"""Pin the boundary behaviour of MAX_MARKER_CHARS in scripts/render_report.py (issue #219).

MAX_MARKER_CHARS is the character ceiling of the hidden state marker. A single finding
whose marker is exactly at the ceiling is kept in full; one character more pushes the
marker over the ceiling and encode_state() sheds the entry, returning the empty marker
and counting it as omitted. A representative small input fits untouched.

No production code is changed and escaping is not touched: encode_state() serialises and
base64url-encodes the state marker, and decode_state() returns the original message.
"""

from __future__ import annotations

import base64
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

# Largest single-finding message whose marker is exactly MAX_MARKER_CHARS long.
EXACT_MESSAGE_LEN = 14_836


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


def _raw_marker(findings: list[render_report.Finding]) -> str:
    payload = json.dumps(findings, separators=(",", ":"), sort_keys=True)
    encoded = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return _marker(encoded)


class TestMaxMarkerCharsConstant(unittest.TestCase):
    def test_value_is_pinned_to_20000(self) -> None:
        self.assertEqual(render_report.MAX_MARKER_CHARS, 20_000)

    def test_marker_at_exact_character_limit_is_kept(self) -> None:
        finding = _finding(0, "m" * EXACT_MESSAGE_LEN)
        raw = _raw_marker([finding])
        self.assertEqual(len(raw), render_report.MAX_MARKER_CHARS)
        encoded, omitted = render_report.encode_state([finding])
        self.assertEqual(omitted, 0)
        self.assertEqual(_marker(encoded), raw)
        decoded = render_report.decode_state(raw)
        self.assertIsNotNone(decoded)
        self.assertEqual(len(decoded), 1)  # type: ignore[arg-type]
        self.assertEqual(decoded[0]["message"], "m" * EXACT_MESSAGE_LEN)  # type: ignore[index]

    def test_one_character_over_limit_is_shed_to_the_empty_marker(self) -> None:
        finding = _finding(0, "m" * (EXACT_MESSAGE_LEN + 1))
        raw = _raw_marker([finding])
        self.assertGreater(len(raw), render_report.MAX_MARKER_CHARS)
        encoded, omitted = render_report.encode_state([finding])
        self.assertEqual(omitted, 1)
        self.assertEqual(encoded, "W10")
        marker = _marker(encoded)
        self.assertLessEqual(len(marker), render_report.MAX_MARKER_CHARS)
        self.assertEqual(render_report.decode_state(marker), [])

    def test_zero_findings_produces_the_empty_marker(self) -> None:
        encoded, omitted = render_report.encode_state([])
        self.assertEqual(omitted, 0)
        self.assertEqual(encoded, "W10")
        marker = _marker(encoded)
        self.assertLess(len(marker), render_report.MAX_MARKER_CHARS)
        self.assertEqual(render_report.decode_state(marker), [])

    def test_representative_small_input_is_unchanged(self) -> None:
        findings = [_finding(i, f"message {i}") for i in range(3)]
        encoded, omitted = render_report.encode_state(findings)
        self.assertEqual(omitted, 0)
        self.assertEqual(_marker(encoded), _raw_marker(findings))
        self.assertLess(len(_marker(encoded)), render_report.MAX_MARKER_CHARS)
        decoded = render_report.decode_state(_marker(encoded))
        self.assertIsNotNone(decoded)
        self.assertEqual(
            [f["message"] for f in decoded],  # type: ignore[union-attr]
            [f["message"] for f in findings],
        )

    def test_multi_entry_shrink_stays_within_the_character_limit(self) -> None:
        findings = [_finding(i, "m" * 2000) for i in range(20)]
        self.assertGreater(len(_raw_marker(findings)), render_report.MAX_MARKER_CHARS)
        encoded, omitted = render_report.encode_state(findings)
        self.assertGreater(omitted, 0)
        marker = _marker(encoded)
        self.assertLessEqual(len(marker), render_report.MAX_MARKER_CHARS)
        decoded = render_report.decode_state(marker)
        self.assertIsNotNone(decoded)
        self.assertEqual(len(decoded) + omitted, len(findings))  # type: ignore[arg-type]
        kept = [f["fingerprint"] for f in decoded]  # type: ignore[union-attr]
        self.assertEqual(kept, sorted(kept))
        self.assertEqual(
            kept,
            [f["fingerprint"] for f in findings][: len(kept)],
        )


if __name__ == "__main__":
    unittest.main()
