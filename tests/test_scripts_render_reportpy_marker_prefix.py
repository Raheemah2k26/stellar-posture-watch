#!/usr/bin/env python3
"""Boundary tests for render_report.MARKER_PREFIX (issue #216).

MARKER_PREFIX opens the hidden state comment at the foot of a rendered issue body,
paired with MARKER_SUFFIX around a base64url JSON payload. Pinning its exact value and
line-start boundary in fit_body() ensures a regression is caught before the state marker
stops being recognised or starts being misplaced.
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


class TestMarkerPrefixBoundary(unittest.TestCase):
    """Pin the exact value and the marker boundaries that depend on MARKER_PREFIX."""

    def test_constant_exact_value_and_shape(self) -> None:
        value = render_report.MARKER_PREFIX
        self.assertIsInstance(value, str)
        self.assertEqual(value, "<!-- posture-watch:state v1 ")
        self.assertTrue(value.startswith("<!-- "))
        self.assertTrue(value.endswith(" "))
        self.assertFalse(value.endswith("  "))
        self.assertTrue(value.isascii())
        self.assertNotIn("\n", value)
        self.assertNotIn("\u2014", value)

    def test_boundary_empty_state_marker_round_trips(self) -> None:
        encoded, omitted = render_report.encode_state([])
        self.assertEqual((encoded, omitted), ("W10", 0))
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        self.assertTrue(marker.startswith(render_report.MARKER_PREFIX))
        self.assertEqual(render_report.decode_state(marker), [])

    def test_boundary_prefix_missing_trailing_space_does_not_decode(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        suffix = render_report.MARKER_SUFFIX
        valid = f"{render_report.MARKER_PREFIX}{encoded}{suffix}"
        self.assertEqual(render_report.decode_state(valid), [VALID_ENTRY])

        broken_prefixes = [
            "<!-- posture-watch:state v1",  # missing trailing space
            "<!-- posture-watch:state v2 ",  # different version
            "<!-- POSTURE-WATCH:state v1 ",  # wrong case
            "<!--  posture-watch:state v1 ",  # extra space after opener
        ]
        for prefix in broken_prefixes:
            with self.subTest(prefix=prefix):
                self.assertIsNone(render_report.decode_state(f"{prefix}{encoded}{suffix}"))

    def test_representative_finding_marker_is_located_by_prefix(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}"
        body = f"## Current findings\n\nNone.\n\n{marker}\n"
        self.assertEqual(render_report.decode_state(body), [VALID_ENTRY])

    def test_boundary_fit_body_inserts_drop_notice_before_marker_line(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker_line = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}\n"
        row = "| high | flag-drift | account | fingerprint | message |\n"
        body = "# heading\n" + row * 3000 + marker_line
        fitted, dropped = render_report.fit_body(body)
        self.assertGreater(dropped, 0)
        notice = render_report.DROP_NOTICE.format(dropped=dropped, limit=render_report.BODY_LIMIT)
        self.assertIn(notice, fitted)
        self.assertLess(fitted.index(notice), fitted.index(marker_line))
        self.assertTrue(fitted.endswith(marker_line))
        self.assertEqual(render_report.decode_state(fitted), [VALID_ENTRY])

    def test_boundary_fit_body_ignores_prefix_not_at_line_start(self) -> None:
        encoded, _ = render_report.encode_state([VALID_ENTRY])
        marker_line = f"{render_report.MARKER_PREFIX}{encoded}{render_report.MARKER_SUFFIX}\n"
        row = "| high | flag-drift | account | fingerprint | message |\n"
        body = "# heading\n" + row * 3000 + "prefix " + marker_line
        fitted, dropped = render_report.fit_body(body)
        self.assertGreater(dropped, 0)
        notice = render_report.DROP_NOTICE.format(dropped=dropped, limit=render_report.BODY_LIMIT)
        self.assertNotIn(notice, fitted)


if __name__ == "__main__":
    unittest.main()
