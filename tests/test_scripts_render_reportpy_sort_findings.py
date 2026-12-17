#!/usr/bin/env python3
"""Focused boundary tests for `sort_findings` in scripts/render_report.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402

ACCOUNT_A = "GBQHXYDEJD6NEIUQ5NYDBVNTRCACJXMLO32JUQHBGO524NMVYOMIN5CP"
ACCOUNT_B = "GC2HHIM66CBKJFMYOHECBMKD4NWRGWJ3FEXFDPWPT4TLS7OFR43LO2II"
FP_1 = "1" * 64
FP_2 = "2" * 64
FP_9 = "9" * 64


def _finding(
    severity: str,
    rule: str,
    account: str = ACCOUNT_A,
    fingerprint: str = FP_1,
    message: str = "message",
) -> render_report.Finding:
    return {
        "account": account,
        "fingerprint": fingerprint,
        "message": message,
        "rule": rule,
        "severity": severity,
    }


class TestSortFindingsBoundary(unittest.TestCase):
    def test_empty_list_returns_empty_list(self) -> None:
        self.assertEqual(render_report.sort_findings([]), [])

    def test_single_finding_is_returned_unchanged(self) -> None:
        finding = _finding("warn", "flag-drift")
        self.assertEqual(render_report.sort_findings([finding]), [finding])

    def test_high_sorts_before_warn_regardless_of_other_fields(self) -> None:
        warn = _finding("warn", "a-rule", ACCOUNT_A, FP_1)
        high = _finding("high", "z-rule", ACCOUNT_B, FP_9)
        self.assertEqual(render_report.sort_findings([warn, high]), [high, warn])

    def test_ties_broken_by_rule_then_account_then_fingerprint(self) -> None:
        rule_b = _finding("high", "b-rule", ACCOUNT_A, FP_1)
        account_b = _finding("high", "a-rule", ACCOUNT_B, FP_9)
        fp_9 = _finding("high", "a-rule", ACCOUNT_A, FP_9)
        fp_2 = _finding("high", "a-rule", ACCOUNT_A, FP_2)
        findings = [rule_b, account_b, fp_9, fp_2]
        self.assertEqual(
            render_report.sort_findings(findings),
            [fp_2, fp_9, account_b, rule_b],
        )

    def test_rule_order_is_lexicographic_and_case_sensitive(self) -> None:
        upper = _finding("warn", "Z-rule")
        lower = _finding("warn", "a-rule")
        self.assertEqual(render_report.sort_findings([lower, upper]), [upper, lower])

    def test_input_list_is_not_mutated(self) -> None:
        findings = [
            _finding("warn", "b-rule", ACCOUNT_B, FP_2),
            _finding("high", "a-rule", ACCOUNT_A, FP_1),
        ]
        original = list(findings)
        result = render_report.sort_findings(findings)
        self.assertEqual(findings, original)
        self.assertIsNot(result, findings)

    def test_duplicate_entries_are_preserved(self) -> None:
        duplicate = _finding("warn", "flag-drift", ACCOUNT_A, FP_1)
        self.assertEqual(
            render_report.sort_findings([duplicate, dict(duplicate)]),
            [duplicate, duplicate],
        )

    def test_representative_mixed_findings_sort_by_severity_then_rule(self) -> None:
        warn_acct_flags = _finding("warn", "acct-flags", ACCOUNT_B, FP_2, "warn one")
        high_flag = _finding("high", "flag-drift", ACCOUNT_A, FP_9, "high two")
        high_acct = _finding("high", "acct-thresholds", ACCOUNT_A, FP_1, "high one")
        warn_acct = _finding("warn", "acct-thresholds", ACCOUNT_B, FP_9, "warn two")
        self.assertEqual(
            render_report.sort_findings([warn_acct_flags, high_flag, warn_acct, high_acct]),
            [high_acct, high_flag, warn_acct_flags, warn_acct],
        )


if __name__ == "__main__":
    unittest.main()
