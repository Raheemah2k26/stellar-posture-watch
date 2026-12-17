#!/usr/bin/env python3
"""Focused boundary tests for render_report.SARIF_LEVEL (issue #224)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
PIN = "da656733fff839d5cf20f795460f4365a7254257"
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import SARIF_LEVEL, SEVERITIES, render_sarif  # noqa: E402


def _sarif(report_name: str) -> dict[str, object]:
    report = json.loads((FIXTURES / report_name).read_text(encoding="utf-8"))
    return render_sarif(report, PIN, "posture-sec/guage", "policy.toml")


def _levels(report_name: str) -> list[str]:
    runs = _sarif(report_name)["runs"]
    assert isinstance(runs, list)
    results = runs[0]["results"]
    assert isinstance(results, list)
    return [str(result["level"]) for result in results]


class TestSarifLevelBoundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.SARIF_LEVEL."""

    def test_exact_mapping(self) -> None:
        self.assertIsInstance(SARIF_LEVEL, dict)
        self.assertEqual(SARIF_LEVEL, {"high": "error", "warn": "warning"})

    def test_keys_are_exactly_the_declared_severities(self) -> None:
        self.assertEqual(set(SARIF_LEVEL), set(SEVERITIES))

    def test_boundary_high_maps_to_sarif_error(self) -> None:
        self.assertEqual(SARIF_LEVEL["high"], "error")

    def test_boundary_warn_maps_to_sarif_warning(self) -> None:
        self.assertEqual(SARIF_LEVEL["warn"], "warning")

    def test_mapping_is_one_way_between_severity_and_sarif_names(self) -> None:
        self.assertNotIn("high", SARIF_LEVEL.values())
        self.assertNotIn("warn", SARIF_LEVEL.values())
        self.assertNotIn("error", SARIF_LEVEL)
        self.assertNotIn("warning", SARIF_LEVEL)

    def test_unknown_severity_falls_back_to_note(self) -> None:
        for value in ("info", "note", "critical", "HIGH", "", None):
            with self.subTest(value=value):
                self.assertEqual(SARIF_LEVEL.get(value, "note"), "note")

    def test_direct_lookup_of_unknown_severity_raises_key_error(self) -> None:
        for value in ("info", "HIGH", ""):
            with self.subTest(value=value), self.assertRaises(KeyError):
                _ = SARIF_LEVEL[value]

    def test_render_sarif_maps_fixture_severities_to_levels(self) -> None:
        self.assertEqual(_levels("report-findings.json"), ["error"])
        self.assertEqual(_levels("report-warn.json"), ["warning"])
        self.assertEqual(_levels("report-clean.json"), [])

    def test_render_sarif_keeps_rule_and_location_beside_level(self) -> None:
        runs = _sarif("report-warn.json")["runs"]
        assert isinstance(runs, list)
        results = runs[0]["results"]
        assert isinstance(results, list)
        result = results[0]
        self.assertEqual(result["level"], "warning")
        self.assertTrue(result["ruleId"])
        logical = result["locations"][0]["logicalLocations"][0]
        self.assertEqual(logical["kind"], "account")

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.SARIF_LEVEL, SARIF_LEVEL)


if __name__ == "__main__":
    unittest.main()
