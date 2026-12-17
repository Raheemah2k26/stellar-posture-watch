#!/usr/bin/env python3
"""Focused boundary tests for render_report.SEVERITY_RANK (issue #223)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import SEVERITIES, SEVERITY_RANK, sort_findings  # noqa: E402


def _finding(severity: str, *, rule: str, account: str, fingerprint: str) -> dict[str, str]:
    return {
        "account": account,
        "fingerprint": fingerprint,
        "message": "m",
        "rule": rule,
        "severity": severity,
    }


class TestSeverityRankBoundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.SEVERITY_RANK."""

    def test_exact_mapping(self) -> None:
        self.assertIsInstance(SEVERITY_RANK, dict)
        self.assertEqual(SEVERITY_RANK, {"high": 0, "warn": 1})

    def test_keys_are_exactly_the_declared_severities(self) -> None:
        self.assertEqual(set(SEVERITY_RANK), set(SEVERITIES))

    def test_zero_is_the_lowest_boundary_rank(self) -> None:
        self.assertEqual(SEVERITY_RANK["high"], 0)
        self.assertEqual(min(SEVERITY_RANK.values()), 0)
        self.assertLess(SEVERITY_RANK["high"], SEVERITY_RANK["warn"])

    def test_warn_is_the_higher_boundary_rank(self) -> None:
        self.assertEqual(SEVERITY_RANK["warn"], 1)
        self.assertEqual(max(SEVERITY_RANK.values()), 1)

    def test_unknown_severity_raises_key_error(self) -> None:
        for value in ("info", "note", "error", "critical", "HIGH", "high ", "", None):
            with self.subTest(value=value), self.assertRaises(KeyError):
                _ = SEVERITY_RANK[value]  # type: ignore[index]

    def test_sort_findings_places_high_before_warn_by_rank(self) -> None:
        warn = _finding("warn", rule="acct-aaa", account="A", fingerprint="b" * 64)
        high = _finding("high", rule="flag-zzz", account="Z", fingerprint="c" * 64)
        ordered = sort_findings([warn, high])
        self.assertEqual([finding["severity"] for finding in ordered], ["high", "warn"])

    def test_sort_findings_breaks_ties_by_rule_account_fingerprint(self) -> None:
        later_rule = _finding("warn", rule="flag-b", account="A", fingerprint="a" * 64)
        other_account = _finding("warn", rule="acct-a", account="A", fingerprint="f" * 64)
        early_rule = _finding("warn", rule="acct-a", account="Z", fingerprint="f" * 64)
        first_fingerprint = _finding("warn", rule="acct-a", account="A", fingerprint="a" * 64)
        ordered = sort_findings([later_rule, other_account, early_rule, first_fingerprint])
        self.assertEqual(
            [(finding["rule"], finding["account"], finding["fingerprint"]) for finding in ordered],
            [
                ("acct-a", "A", "a" * 64),
                ("acct-a", "A", "f" * 64),
                ("acct-a", "Z", "f" * 64),
                ("flag-b", "A", "a" * 64),
            ],
        )

    def test_sort_findings_raises_key_error_for_unknown_severity(self) -> None:
        unknown = _finding("info", rule="acct-a", account="A", fingerprint="a" * 64)
        with self.assertRaises(KeyError):
            sort_findings([unknown])

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.SEVERITY_RANK, SEVERITY_RANK)


if __name__ == "__main__":
    unittest.main()
