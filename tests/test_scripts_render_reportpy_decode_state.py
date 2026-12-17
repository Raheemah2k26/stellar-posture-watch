#!/usr/bin/env python3
"""Focused boundary tests for `decode_state` in scripts/render_report.py."""

from __future__ import annotations

import base64
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import MARKER_PREFIX, MARKER_SUFFIX, Refused  # noqa: E402

ACCOUNT = "GBQHXYDEJD6NEIUQ5NYDBVNTRCACJXMLO32JUQHBGO524NMVYOMIN5CP"
FP_A = "a" * 64
FP_B = "b" * 64


def _marker(entries: object) -> str:
    payload = json.dumps(entries, separators=(",", ":"), sort_keys=True)
    encoded = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    return f"{MARKER_PREFIX}{encoded}{MARKER_SUFFIX}"


def _entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "account": ACCOUNT,
        "fingerprint": FP_A,
        "rule": "flag-drift",
        "severity": "high",
    }
    entry.update(overrides)
    return entry


class TestDecodeStateBoundary(unittest.TestCase):
    def test_empty_text_returns_none(self) -> None:
        self.assertIsNone(render_report.decode_state(""))

    def test_body_without_marker_returns_none(self) -> None:
        body = "# Issue\n\nSome prose with no hidden state comment.\n"
        self.assertIsNone(render_report.decode_state(body))

    def test_empty_marker_payload_returns_none(self) -> None:
        self.assertIsNone(render_report.decode_state(f"{MARKER_PREFIX}{MARKER_SUFFIX}"))

    def test_non_list_payload_returns_none(self) -> None:
        self.assertIsNone(render_report.decode_state(_marker({"not": "a list"})))

    def test_non_dict_entry_returns_none(self) -> None:
        self.assertIsNone(render_report.decode_state(_marker(["not-a-dict"])))

    def test_missing_required_field_returns_none(self) -> None:
        entry = _entry()
        del entry["severity"]
        self.assertIsNone(render_report.decode_state(_marker([entry])))

    def test_empty_list_payload_returns_empty_list(self) -> None:
        self.assertEqual(render_report.decode_state(_marker([])), [])

    def test_unpadded_base64_payload_decodes(self) -> None:
        body = f"text\n{MARKER_PREFIX}W10{MARKER_SUFFIX}\n"
        self.assertEqual(render_report.decode_state(body), [])

    def test_last_marker_wins(self) -> None:
        first = _marker([_entry(fingerprint=FP_A)])
        second = _marker([_entry(fingerprint=FP_B)])
        body = f"{first}\nbetween\n{second}\n"
        self.assertEqual(
            render_report.decode_state(body),
            [
                {
                    "account": ACCOUNT,
                    "fingerprint": FP_B,
                    "message": "",
                    "rule": "flag-drift",
                    "severity": "high",
                }
            ],
        )

    def test_invalid_severity_raises_refused_with_message(self) -> None:
        body = _marker([_entry(severity="critical")])
        with self.assertRaises(Refused) as ctx:
            render_report.decode_state(body)
        self.assertEqual(str(ctx.exception), "state marker: severity field is not valid")

    def test_invalid_fingerprint_raises_refused_with_message(self) -> None:
        body = _marker([_entry(fingerprint="not-hex")])
        with self.assertRaises(Refused) as ctx:
            render_report.decode_state(body)
        self.assertEqual(str(ctx.exception), "state marker: fingerprint field is not valid")

    def test_representative_marker_returns_findings(self) -> None:
        entries = [
            _entry(message="home domain points at a mixer"),
            _entry(fingerprint=FP_B, rule="acct-thresholds", severity="warn"),
        ]
        body = f"# Issue\n\nProse above the footer.\n\n{_marker(entries)}\n"
        self.assertEqual(
            render_report.decode_state(body),
            [
                {
                    "account": ACCOUNT,
                    "fingerprint": FP_A,
                    "message": "home domain points at a mixer",
                    "rule": "flag-drift",
                    "severity": "high",
                },
                {
                    "account": ACCOUNT,
                    "fingerprint": FP_B,
                    "message": "",
                    "rule": "acct-thresholds",
                    "severity": "warn",
                },
            ],
        )

    def test_round_trips_encode_state_payload(self) -> None:
        finding = {
            "account": ACCOUNT,
            "fingerprint": FP_A,
            "message": "signer threshold is 1 of 1",
            "rule": "acct-thresholds",
            "severity": "high",
        }
        payload, omitted = render_report.encode_state([finding])
        self.assertEqual(omitted, 0)
        body = f"body\n{MARKER_PREFIX}{payload}{MARKER_SUFFIX}\n"
        self.assertEqual(render_report.decode_state(body), [finding])


if __name__ == "__main__":
    unittest.main()
