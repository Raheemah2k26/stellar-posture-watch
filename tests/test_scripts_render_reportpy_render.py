#!/usr/bin/env python3
"""Focused boundary tests for render_report.render (issue #250)."""

from __future__ import annotations

import argparse
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
PIN = "da656733fff839d5cf20f795460f4365a7254257"

if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import (  # noqa: E402
    MARKER_PREFIX,
    MARKER_SUFFIX,
    MAX_STATE_ENTRIES,
    Refused,
    decode_state,
    render,
)


def _make_args(report_path: Path, **overrides: object) -> argparse.Namespace:
    defaults: dict[str, object] = {
        "report": str(report_path),
        "out": "unused.md",
        "previous_body": "",
        "as_of": "2026-11-03",
        "config": "policy.toml",
        "gauge_repo": "posture-sec/guage",
        "gauge_ref": PIN,
        "fail_on": "high",
        "exit_code": 0,
        "max_state_entries": MAX_STATE_ENTRIES,
        "summary_out": "",
        "sarif_out": "",
    }
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


class TestRenderBoundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.render."""

    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)
        self._counter = 0

    def tearDown(self) -> None:
        self._directory.cleanup()

    def _write_json(self, payload: dict[str, object]) -> Path:
        self._counter += 1
        path = self.tmp / f"custom-{self._counter}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_representative_clean_baseline_render(self) -> None:
        args = _make_args(FIXTURES / "report-clean.json", exit_code=0)
        body, summary = render(args)

        self.assertTrue(summary["changed"])
        self.assertEqual(summary["open"], 0)
        self.assertEqual(summary["high"], 0)
        self.assertEqual(summary["warn"], 0)
        self.assertEqual(summary["accepted"], 0)
        self.assertEqual(summary["omitted"], 0)
        self.assertEqual(summary["as_of"], "2026-11-03")
        self.assertIn("This run establishes the baseline:", body)
        self.assertIn(MARKER_PREFIX, body)
        self.assertIn(MARKER_SUFFIX, body)
        self.assertEqual(decode_state(body), [])

    def test_representative_unchanged_and_resolved_transitions(self) -> None:
        findings_path = FIXTURES / "report-findings.json"
        findings_exit = json.loads(findings_path.read_text(encoding="utf-8"))["exit_code"]

        first_body, first_summary = render(_make_args(findings_path, exit_code=findings_exit))
        self.assertTrue(first_summary["changed"])
        open_count = first_summary["open"]
        self.assertIsInstance(open_count, int)
        self.assertGreater(open_count, 0)  # type: ignore[arg-type]
        self.assertEqual(first_summary["new"], open_count)
        self.assertEqual(first_summary["resolved"], 0)

        prev_path = self.tmp / "prev.md"
        prev_path.write_text(first_body, encoding="utf-8")

        second_body, second_summary = render(
            _make_args(findings_path, exit_code=findings_exit, previous_body=str(prev_path))
        )
        self.assertFalse(second_summary["changed"])
        self.assertEqual(second_summary["new"], 0)
        self.assertEqual(second_summary["resolved"], 0)
        self.assertIn("unchanged since the previous run", second_body)

        clean_body, clean_summary = render(
            _make_args(FIXTURES / "report-clean.json", exit_code=0, previous_body=str(prev_path))
        )
        self.assertTrue(clean_summary["changed"])
        self.assertEqual(clean_summary["new"], 0)
        self.assertEqual(clean_summary["resolved"], open_count)
        self.assertIn("Posture changed since the previous run:", clean_body)

    def test_boundary_exit_code_mismatch_raises_refused(self) -> None:
        args = _make_args(FIXTURES / "report-clean.json", exit_code=1)
        with self.assertRaises(Refused) as ctx:
            render(args)
        self.assertIn("exit code", str(ctx.exception))

    def test_boundary_empty_tool_version_raises_refused(self) -> None:
        data = json.loads((FIXTURES / "report-clean.json").read_text(encoding="utf-8"))
        data["tool_version"] = ""
        path = self._write_json(data)
        with self.assertRaises(Refused) as ctx:
            render(_make_args(path, exit_code=0))
        self.assertIn("tool_version", str(ctx.exception))

    def test_boundary_non_string_limits_raises_refused(self) -> None:
        for bad_limits in (None, 123, ["a"], {"a": 1}, True):
            data = json.loads((FIXTURES / "report-clean.json").read_text(encoding="utf-8"))
            data["limits"] = bad_limits
            path = self._write_json(data)
            with self.subTest(limits=bad_limits):
                with self.assertRaises(Refused) as ctx:
                    render(_make_args(path, exit_code=0))
                self.assertIn("limits", str(ctx.exception))

    def test_boundary_duplicate_open_fingerprint_raises_refused(self) -> None:
        data = json.loads((FIXTURES / "report-findings.json").read_text(encoding="utf-8"))
        account_with_findings = next(a for a in data["accounts"] if a.get("findings"))
        finding = account_with_findings["findings"][0]
        account_with_findings["findings"].append(dict(finding))
        path = self._write_json(data)
        with self.assertRaises(Refused) as ctx:
            render(_make_args(path, exit_code=data["exit_code"]))
        self.assertIn(finding["fingerprint"], str(ctx.exception))

    def test_boundary_zero_state_budget_marks_partial_and_emits_empty_marker(self) -> None:
        findings_path = FIXTURES / "report-findings.json"
        findings_exit = json.loads(findings_path.read_text(encoding="utf-8"))["exit_code"]
        body, summary = render(
            _make_args(findings_path, exit_code=findings_exit, max_state_entries=0)
        )
        self.assertEqual(summary["omitted"], summary["open"])
        self.assertIn("**Change detection is partial.**", body)
        self.assertEqual(decode_state(body), [])

    def test_boundary_missing_previous_body_path_is_baseline_and_directory_is_refused(self) -> None:
        missing = self.tmp / "does-not-exist.md"
        body, summary = render(
            _make_args(FIXTURES / "report-clean.json", exit_code=0, previous_body=str(missing))
        )
        self.assertTrue(summary["changed"])
        self.assertIn("This run establishes the baseline:", body)

        with self.assertRaises(Refused) as ctx:
            render(
                _make_args(
                    FIXTURES / "report-clean.json",
                    exit_code=0,
                    previous_body=str(self.tmp),
                )
            )
        self.assertIn("cannot read it", str(ctx.exception))

    def test_hostile_strings_preserve_escaping_and_decodable_state_marker(self) -> None:
        hostile_path = FIXTURES / "report-hostile-strings.json"
        hostile_exit = json.loads(hostile_path.read_text(encoding="utf-8"))["exit_code"]
        body, _ = render(_make_args(hostile_path, exit_code=hostile_exit))

        self.assertNotIn("@all", body)
        state = decode_state(body)
        self.assertIsNotNone(state)
        self.assertIs(render_report.render, render)


if __name__ == "__main__":
    unittest.main()
