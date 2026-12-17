#!/usr/bin/env python3
"""Focused boundary tests for render_report.SEVERITIES (issue #222)."""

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
    MARKER_PREFIX,
    MARKER_SUFFIX,
    SEVERITIES,
    Refused,
    collect_findings,
    decode_state,
)


def _marker(severity: str) -> str:
    entry = {
        "account": "GABC",
        "fingerprint": "a" * 64,
        "rule": "flag-drift",
        "severity": severity,
    }
    payload = json.dumps([entry], separators=(",", ":"), sort_keys=True)
    encoded = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return f"{MARKER_PREFIX}{encoded}{MARKER_SUFFIX}"


def _report(severity: object) -> dict[str, object]:
    return {
        "accounts": [
            {
                "snapshot": {"id": "GABC"},
                "findings": [
                    {
                        "severity": severity,
                        "fingerprint": "a" * 64,
                        "rule_id": "flag-drift",
                        "message": "hostile | *value*",
                    }
                ],
            }
        ]
    }


class TestSeveritiesBoundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.SEVERITIES."""

    def test_exact_tuple_and_order(self) -> None:
        self.assertIsInstance(SEVERITIES, tuple)
        self.assertEqual(SEVERITIES, ("high", "warn"))

    def test_first_and_last_members_are_the_declared_severities(self) -> None:
        self.assertEqual(SEVERITIES[0], "high")
        self.assertEqual(SEVERITIES[-1], "warn")
        self.assertEqual(len(SEVERITIES), 2)

    def test_each_declared_severity_is_a_member(self) -> None:
        for severity in SEVERITIES:
            with self.subTest(severity=severity):
                self.assertIn(severity, SEVERITIES)

    def test_representative_non_members_are_rejected(self) -> None:
        for value in (
            "info",
            "note",
            "error",
            "critical",
            "HIGH",
            "Warn",
            "",
            " warn",
            "high ",
            None,
            0,
            ("high",),
        ):
            with self.subTest(value=value):
                self.assertNotIn(value, SEVERITIES)

    def test_collect_findings_accepts_each_declared_severity(self) -> None:
        for severity in SEVERITIES:
            with self.subTest(severity=severity):
                findings = collect_findings(_report(severity), Path("policy.toml"))
                self.assertEqual([finding["severity"] for finding in findings], [severity])

    def test_collect_findings_refuses_severity_outside_the_tuple(self) -> None:
        for severity in ("info", "HIGH", "high ", "", None):
            with self.subTest(severity=severity):
                with self.assertRaises(Refused) as ctx:
                    collect_findings(_report(severity), Path("policy.toml"))
                self.assertIn("unknown severity", str(ctx.exception))

    def test_decode_state_accepts_declared_severities_and_refuses_others(self) -> None:
        for severity in SEVERITIES:
            with self.subTest(severity=severity):
                decoded = decode_state(_marker(severity))
                self.assertIsNotNone(decoded)
                assert decoded is not None
                self.assertEqual([entry["severity"] for entry in decoded], [severity])
        for severity in ("info", "critical", "HIGH", ""):
            with self.subTest(severity=severity), self.assertRaises(Refused):
                decode_state(_marker(severity))

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.SEVERITIES, SEVERITIES)


if __name__ == "__main__":
    unittest.main()
