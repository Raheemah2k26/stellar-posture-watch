#!/usr/bin/env python3
"""Focused boundary tests for render_report.check_snapshot_scalars (issue #248)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import Refused, check_snapshot_scalars  # noqa: E402


class TestCheckSnapshotScalars(unittest.TestCase):
    """Pin boundary and representative behaviour of check_snapshot_scalars."""

    def test_representative_valid_snapshot_returns_none(self) -> None:
        snapshot = {
            "ledger": 5551541,
            "thresholds": {"low": 1, "medium": 2, "high": 3},
        }
        self.assertIsNone(check_snapshot_scalars(snapshot, "accounts[0]"))

    def test_zero_boundary_ledger_and_thresholds_are_accepted(self) -> None:
        snapshot = {
            "ledger": 0,
            "thresholds": {"low": 0, "medium": 0, "high": 0},
        }
        self.assertIsNone(check_snapshot_scalars(snapshot, "accounts[0]"))

    def test_omitted_or_none_thresholds_default_to_zero_and_pass(self) -> None:
        for snapshot in (
            {"ledger": 10},
            {"ledger": 10, "thresholds": None},
            {"ledger": 10, "thresholds": {}},
            {"ledger": 10, "thresholds": {"high": 5}},
        ):
            with self.subTest(snapshot=snapshot):
                self.assertIsNone(check_snapshot_scalars(snapshot, "accounts[0]"))

    def test_missing_or_non_integer_ledger_is_refused(self) -> None:
        cases = [
            ({}, "NoneType"),
            ({"ledger": None}, "NoneType"),
            ({"ledger": True}, "bool"),
            ({"ledger": False}, "bool"),
            ({"ledger": "5551541"}, "str"),
            ({"ledger": 5551541.0}, "float"),
            ({"ledger": [1]}, "list"),
        ]
        for snapshot, expected_type in cases:
            with self.subTest(snapshot=snapshot):
                with self.assertRaises(Refused) as ctx:
                    check_snapshot_scalars(snapshot, "accounts[GABC]")
                message = str(ctx.exception)
                self.assertIn("accounts[GABC]", message)
                self.assertIn("snapshot.ledger", message)
                self.assertIn(expected_type, message)

    def test_non_integer_or_boolean_threshold_is_refused_for_each_level(self) -> None:
        bad_values = [
            (True, "bool"),
            (False, "bool"),
            ("1", "str"),
            (None, "NoneType"),
            (1.5, "float"),
        ]
        for level in ("low", "medium", "high"):
            for bad_value, expected_type in bad_values:
                thresholds: dict[str, object] = {"low": 0, "medium": 0, "high": 0}
                thresholds[level] = bad_value
                snapshot = {"ledger": 42, "thresholds": thresholds}
                with self.subTest(level=level, bad_value=bad_value):
                    with self.assertRaises(Refused) as ctx:
                        check_snapshot_scalars(snapshot, "accounts[GXYZ]")
                    message = str(ctx.exception)
                    self.assertIn("accounts[GXYZ]", message)
                    self.assertIn(f"snapshot.thresholds.{level}", message)
                    self.assertIn(expected_type, message)

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.check_snapshot_scalars, check_snapshot_scalars)


if __name__ == "__main__":
    unittest.main()
