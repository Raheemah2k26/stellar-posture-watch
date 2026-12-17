#!/usr/bin/env python3
"""Focused boundary tests for render_report.Finding (issue #230)."""

from __future__ import annotations

import sys
import typing
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import Finding  # noqa: E402

FIELDS = ("account", "fingerprint", "message", "rule", "severity")
FINGERPRINT = "b03faa6106f2405560196e0cad9e0bb74cab9c08d798877c0d795019bddd43d6"
ACCOUNT = "GBQHXYDEJD6NEIUQ5NYDBVNTRCACJXMLO32JUQHBGO524NMVYOMIN5CP"


class TestFinding(unittest.TestCase):
    """Pin boundary and representative behaviour of Finding."""

    def test_boundary_empty_strings_construct_exact_mapping(self) -> None:
        finding = Finding(account="", fingerprint="", message="", rule="", severity="")
        self.assertEqual(
            finding,
            {
                "account": "",
                "fingerprint": "",
                "message": "",
                "rule": "",
                "severity": "",
            },
        )
        self.assertIsInstance(finding, dict)
        self.assertEqual(tuple(finding), FIELDS)

    def test_representative_finding_keeps_all_field_values(self) -> None:
        finding = Finding(
            account=ACCOUNT,
            fingerprint=FINGERPRINT,
            message="Account has no signers",
            rule="acct-missing",
            severity="high",
        )
        self.assertEqual(set(finding), set(FIELDS))
        self.assertEqual(finding["account"], ACCOUNT)
        self.assertEqual(finding["fingerprint"], FINGERPRINT)
        self.assertEqual(finding["message"], "Account has no signers")
        self.assertEqual(finding["rule"], "acct-missing")
        self.assertEqual(finding["severity"], "high")

    def test_definition_is_total_typed_dict_with_str_fields(self) -> None:
        self.assertTrue(typing.is_typeddict(Finding))
        self.assertIs(Finding.__total__, True)
        self.assertEqual(Finding.__required_keys__, frozenset(FIELDS))
        self.assertEqual(Finding.__optional_keys__, frozenset())
        self.assertEqual(tuple(Finding.__annotations__), FIELDS)
        hints = typing.get_type_hints(Finding)
        self.assertEqual(hints, {field: str for field in FIELDS})

    def test_boundary_partial_construction_is_not_runtime_validated(self) -> None:
        self.assertEqual(Finding(), {})
        self.assertEqual(Finding(account="x"), {"account": "x"})
        self.assertEqual(
            Finding(account="", fingerprint="", message="", rule="", severity="", extra="y"),
            {
                "account": "",
                "fingerprint": "",
                "message": "",
                "rule": "",
                "severity": "",
                "extra": "y",
            },
        )

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.Finding, Finding)


if __name__ == "__main__":
    unittest.main()
