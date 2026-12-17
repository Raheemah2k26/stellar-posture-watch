#!/usr/bin/env python3
"""Boundary tests for render_report.NO_CHANGE_SUMMARY (issue #229).

NO_CHANGE_SUMMARY is the phrase render_report.main() prepends to its stdout summary
when the current report matches the previous tracking issue's hidden state comment
(summary["changed"] is False). Pinning both the constant value and its conditional
emission keeps operator logs and downstream assertions stable.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # type: ignore[import-not-found]  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
PIN = "da656733fff839d5cf20f795460f4365a7254257"


class TestNoChangeSummaryBoundary(unittest.TestCase):
    """Pin constant value and changed vs unchanged stdout boundaries for NO_CHANGE_SUMMARY."""

    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)
        self._n = 0

    def tearDown(self) -> None:
        self._directory.cleanup()

    def _run_main(self, fixture: str, previous: Path | None = None) -> tuple[int, str, Path]:
        self._n += 1
        out = self.tmp / f"body-{self._n}.md"
        exit_code = json.loads((FIXTURES / fixture).read_text(encoding="utf-8"))["exit_code"]
        argv = [
            "--report",
            str(FIXTURES / fixture),
            "--out",
            str(out),
            "--as-of",
            "2026-11-03",
            "--config",
            "policy.toml",
            "--gauge-ref",
            PIN,
            "--exit-code",
            str(exit_code),
        ]
        if previous is not None:
            argv += ["--previous-body", str(previous)]
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = render_report.main(argv)
        self.assertEqual(stderr.getvalue(), "")
        return code, stdout.getvalue(), out

    def test_constant_exact_value_and_shape(self) -> None:
        value = render_report.NO_CHANGE_SUMMARY
        self.assertIsInstance(value, str)
        self.assertEqual(value, "no change since the previous run")
        self.assertEqual(value, value.strip())
        self.assertTrue(value.isascii())
        self.assertEqual(value, value.lower())
        self.assertNotIn("\n", value)
        self.assertNotIn("\u2014", value)

    def test_boundary_unchanged_clean_run_emits_no_change_summary(self) -> None:
        code1, stdout1, first_body = self._run_main("report-clean.json")
        self.assertEqual(code1, 0)
        self.assertNotIn(render_report.NO_CHANGE_SUMMARY, stdout1)

        code2, stdout2, _ = self._run_main("report-clean.json", previous=first_body)
        self.assertEqual(code2, 0)
        self.assertIn(
            f"{render_report.NO_CHANGE_SUMMARY} (0 open, 0 high, 0 warn, 0 accepted)",
            stdout2,
        )

    def test_boundary_unchanged_findings_run_emits_no_change_summary(self) -> None:
        code1, _, first_body = self._run_main("report-findings.json")
        self.assertEqual(code1, 0)

        code2, stdout2, _ = self._run_main("report-findings.json", previous=first_body)
        self.assertEqual(code2, 0)
        self.assertIn(f"{render_report.NO_CHANGE_SUMMARY} (", stdout2)

    def test_non_boundary_changed_run_omits_no_change_summary(self) -> None:
        code1, _, clean_body = self._run_main("report-clean.json")
        self.assertEqual(code1, 0)

        code2, stdout2, _ = self._run_main("report-findings.json", previous=clean_body)
        self.assertEqual(code2, 0)
        self.assertNotIn(render_report.NO_CHANGE_SUMMARY, stdout2)
        self.assertIn("open,", stdout2)


if __name__ == "__main__":
    unittest.main()
