#!/usr/bin/env python3
"""Focused boundary tests for render_report.main (issue #253)."""

from __future__ import annotations

import contextlib
import io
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
from render_report import NO_CHANGE_SUMMARY, decode_state, main  # noqa: E402


class TestMainBoundary(unittest.TestCase):
    """Pin boundary and representative behaviour of render_report.main."""

    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def _base_argv(
        self,
        *,
        report: Path | None = None,
        out: Path | None = None,
        as_of: str = "2026-11-03",
        gauge_ref: str = PIN,
        exit_code: int = 0,
        extra: list[str] | None = None,
    ) -> list[str]:
        argv = [
            "--report",
            str(report or (FIXTURES / "report-clean.json")),
            "--out",
            str(out or (self.tmp / "body.md")),
            "--as-of",
            as_of,
            "--config",
            "policy.toml",
            "--gauge-ref",
            gauge_ref,
            "--exit-code",
            str(exit_code),
        ]
        if extra:
            argv.extend(extra)
        return argv

    def test_representative_clean_run_writes_body_summary_and_sarif(self) -> None:
        body_path = self.tmp / "body.md"
        summary_path = self.tmp / "summary.json"
        sarif_path = self.tmp / "out.sarif"
        code, stdout, stderr = self._run_main(
            self._base_argv(
                out=body_path,
                extra=[
                    "--summary-out",
                    str(summary_path),
                    "--sarif-out",
                    str(sarif_path),
                ],
            )
        )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stderr, "")
        self.assertIn("render_report: wrote", stdout)
        self.assertIn("wrote SARIF", stdout)

        body = body_path.read_text(encoding="utf-8")
        self.assertEqual(decode_state(body), [])
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertTrue(summary["changed"])
        self.assertEqual(summary["open"], 0)
        sarif = json.loads(sarif_path.read_text(encoding="utf-8"))
        self.assertEqual(sarif["version"], "2.1.0")

    def test_representative_release_tag_and_unchanged_run(self) -> None:
        first_body = self.tmp / "first.md"
        code1, _, err1 = self._run_main(self._base_argv(out=first_body, gauge_ref="v1.2.3"))
        self.assertEqual(code1, 0, err1)

        second_body = self.tmp / "second.md"
        code2, out2, err2 = self._run_main(
            self._base_argv(
                out=second_body,
                gauge_ref="v1.2.3",
                extra=["--previous-body", str(first_body)],
            )
        )
        self.assertEqual(code2, 0, err2)
        self.assertIn(NO_CHANGE_SUMMARY, out2)

    def test_boundary_invalid_and_non_canonical_as_of_return_2(self) -> None:
        out_path = self.tmp / "body.md"
        code_bad, _, err_bad = self._run_main(self._base_argv(out=out_path, as_of="not-a-date"))
        self.assertEqual(code_bad, 2)
        self.assertIn("--as-of", err_bad)
        self.assertFalse(out_path.exists())

        code_non_canon, _, err_non_canon = self._run_main(
            self._base_argv(out=out_path, as_of="20261103")
        )
        self.assertEqual(code_non_canon, 2)
        self.assertIn("canonical ISO date", err_non_canon)
        self.assertFalse(out_path.exists())

    def test_boundary_invalid_gauge_ref_returns_2(self) -> None:
        out_path = self.tmp / "body.md"
        for bad_ref in ("da65673", "main", "A" * 40, "v1.2", "1.2.3"):
            with self.subTest(gauge_ref=bad_ref):
                code, _, err = self._run_main(self._base_argv(out=out_path, gauge_ref=bad_ref))
                self.assertEqual(code, 2)
                self.assertIn("--gauge-ref", err)
                self.assertFalse(out_path.exists())

    def test_boundary_max_state_entries_negative_vs_zero(self) -> None:
        out_neg = self.tmp / "neg.md"
        code_neg, _, err_neg = self._run_main(
            self._base_argv(out=out_neg, extra=["--max-state-entries", "-1"])
        )
        self.assertEqual(code_neg, 2)
        self.assertIn("--max-state-entries", err_neg)
        self.assertFalse(out_neg.exists())

        findings_path = FIXTURES / "report-findings.json"
        findings_exit = json.loads(findings_path.read_text(encoding="utf-8"))["exit_code"]
        out_zero = self.tmp / "zero.md"
        code_zero, _, err_zero = self._run_main(
            self._base_argv(
                report=findings_path,
                out=out_zero,
                exit_code=findings_exit,
                extra=["--max-state-entries", "0"],
            )
        )
        self.assertEqual(code_zero, 0, err_zero)
        self.assertEqual(decode_state(out_zero.read_text(encoding="utf-8")), [])

    def test_boundary_refused_and_unwritable_output_return_2(self) -> None:
        out_path = self.tmp / "refused.md"
        code_refused, _, err_refused = self._run_main(self._base_argv(out=out_path, exit_code=1))
        self.assertEqual(code_refused, 2)
        self.assertIn("render_report: refused:", err_refused)
        self.assertFalse(out_path.exists())

        dir_target = self.tmp / "dir-as-out"
        dir_target.mkdir()
        code_os, _, err_os = self._run_main(self._base_argv(out=dir_target))
        self.assertEqual(code_os, 2)
        self.assertIn("cannot write", err_os)
        self.assertIs(render_report.main, main)


if __name__ == "__main__":
    unittest.main()
