#!/usr/bin/env python3
"""Boundary tests for render_report.MARKER_SUFFIX (issue #217).

MARKER_SUFFIX closes the hidden state comment at the foot of a rendered issue body,
paired with MARKER_PREFIX around a base64url JSON payload. Pinning its exact value and
the decoder's whitespace boundaries ensures a regression is caught before the state
marker stops being recognised or silently re-baselines a run.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # type: ignore[import-not-found]  # noqa: E402

VALID_ENTRY: dict[str, str] = {
    "account": "GBQHXYDEJD6NEIUQ5NYDBVNTRCACJXMLO32JUQHBGO524NMVYOMIN5CP",
    "fingerprint": "a" * 64,
    "message": "a representative finding",
    "rule": "flag-drift",
    "severity": "high",
}


class TestMarkerSuffixBoundary(unittest.TestCase):
    """Pin the exact value and the marker boundaries that depend on MARKER_SUFFIX."""

    def test_constant_exact_value_and_shape(self) -> None:
        value = render_report.MARKER_SUFFIX
        self.assertIsInstance(value, str)
        self.assertEqual(value, " -->")
        self._assert_suffix_shape(value)

    def _assert_suffix_shape(self, value: str) -> None:
        self.assertTrue(value.startswith(" "))
        self.assertFalse(value.startswith("  "))
        self.assertTrue(value.endswith("-->"))
        self.assertEqual(len(value), 4)
        self.assertTrue(value.isascii())
        self.assertNotIn("\n", value)

    def test_boundary_empty_state_marker_round_trips(self) -> None:
        encoded, omitted = render_report.encode_state([])
        self.assertEqual((encoded, omitted), ("W10", 0))
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        self.assertTrue(marker.endswith(render_report.MARKER_SUFFIX))
        self.assertEqual(render_report.decode_state(marker), [])

    def test_boundary_altered_suffix_does_not_decode(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        prefix = render_report.MARKER_PREFIX
        valid = f"{prefix}{encoded}{render_report.MARKER_SUFFIX}"
        self.assertEqual(render_report.decode_state(valid), [VALID_ENTRY])

        altered_suffixes = [
            "-->",  # missing leading space
            "  -->",  # extra leading space
            " -- >",  # broken comment closer
            " ->",  # truncated closer
            "\t-->",  # tab instead of space
        ]
        for suffix in altered_suffixes:
            with self.subTest(suffix=suffix):
                self.assertIsNone(render_report.decode_state(f"{prefix}{encoded}{suffix}"))

    def test_boundary_trailing_text_after_suffix_still_decodes(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        self.assertEqual(render_report.decode_state(marker + " tail"), [VALID_ENTRY])
        self.assertEqual(render_report.decode_state(marker + " tail\n"), [VALID_ENTRY])

    def test_representative_finding_marker_ends_with_suffix(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        body = f"## Current findings\n\nNone.\n\n{marker}\n"
        self.assertTrue(marker.endswith(render_report.MARKER_SUFFIX))
        self.assertEqual(render_report.decode_state(body), [VALID_ENTRY])

    def test_boundary_suffix_in_rendered_body_survives_fit_body(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker_line = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}\n"
        row = "| high | flag-drift | account | fingerprint | message |\n"
        body = "# heading\n" + row * 3000 + marker_line
        fitted, dropped = render_report.fit_body(body)
        self.assertGreater(dropped, 0)
        self.assertTrue(fitted.endswith(marker_line))
        self.assertTrue(fitted.rstrip("\n").endswith(render_report.MARKER_SUFFIX))
        self.assertEqual(render_report.decode_state(fitted), [VALID_ENTRY])


if __name__ == "__main__":
    unittest.main()
