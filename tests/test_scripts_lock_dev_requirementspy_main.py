#!/usr/bin/env python3
"""Focused boundary tests for `main` in scripts/lock_dev_requirements.py (issue #215)."""

from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import lock_dev_requirements as lock_dev  # noqa: E402


class TestMainBoundary(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)
        self.req = self.tmp / "requirements-dev.txt"
        self.lock = self.tmp / "requirements-dev.lock.txt"
        self._patches = [
            patch.object(lock_dev, "REQUIREMENTS", self.req),
            patch.object(lock_dev, "LOCK", self.lock),
        ]
        for patcher in self._patches:
            patcher.start()

    def tearDown(self) -> None:
        for patcher in reversed(self._patches):
            patcher.stop()
        self._directory.cleanup()

    def run_main(self, argv: list[str]) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = lock_dev.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_check_with_stale_lock_returns_one_and_lists_problems(self) -> None:
        self.req.write_text("ruff==0.18.0\n", encoding="utf-8")
        self.lock.write_text("ruff==0.17.6 \\\n    --hash=sha256:aaaa\n", encoding="utf-8")
        with patch.object(lock_dev, "render") as mock_render:
            code, stdout, stderr = self.run_main(["--check"])
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertEqual(
            stderr,
            "lock_dev_requirements: ruff==0.18.0 is not in the lock\n"
            "lock_dev_requirements: regenerate with scripts/lock_dev_requirements.py\n",
        )
        mock_render.assert_not_called()

    def test_check_with_current_lock_returns_zero(self) -> None:
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")
        self.lock.write_text("ruff==0.17.6 \\\n    --hash=sha256:aaaa\n", encoding="utf-8")
        with patch.object(lock_dev, "render") as mock_render:
            code, stdout, stderr = self.run_main(["--check"])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout, "lock_dev_requirements: the lock covers every pin, each with a hash\n"
        )
        self.assertEqual(stderr, "")
        mock_render.assert_not_called()

    def test_boundary_check_with_no_pins_and_missing_lock_returns_zero(self) -> None:
        self.req.write_text("# nothing pinned yet\n", encoding="utf-8")
        code, stdout, stderr = self.run_main(["--check"])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout, "lock_dev_requirements: the lock covers every pin, each with a hash\n"
        )
        self.assertEqual(stderr, "")
        self.assertFalse(self.lock.exists())

    def test_boundary_check_pin_without_hash_returns_one(self) -> None:
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")
        self.lock.write_text("ruff==0.17.6\n", encoding="utf-8")
        code, stdout, stderr = self.run_main(["--check"])
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("at least one pin carries no hash", stderr)

    def test_write_path_with_missing_lock_creates_it(self) -> None:
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")
        wanted = lock_dev.HEADER + "\nruff==0.17.6 \\\n    --hash=sha256:aaaa\n"
        with patch.object(lock_dev, "render", return_value=wanted) as mock_render:
            code, stdout, stderr = self.run_main([])
        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(
            stdout,
            f"lock_dev_requirements: wrote {self.lock} ({len(wanted.splitlines())} lines)\n",
        )
        self.assertEqual(self.lock.read_text(encoding="utf-8"), wanted)
        mock_render.assert_called_once_with(self.req)

    def test_boundary_write_path_with_already_current_lock_leaves_it_untouched(self) -> None:
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")
        wanted = lock_dev.HEADER + "\nruff==0.17.6 \\\n    --hash=sha256:aaaa\n"
        self.lock.write_text(wanted, encoding="utf-8")
        with patch.object(lock_dev, "render", return_value=wanted):
            code, stdout, stderr = self.run_main([])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "lock_dev_requirements: the lock is already current\n")
        self.assertEqual(stderr, "")
        self.assertEqual(self.lock.read_text(encoding="utf-8"), wanted)

    def test_representative_drifted_lock_is_rewritten_on_write_path(self) -> None:
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")
        self.lock.write_text("ruff==0.17.5 \\\n    --hash=sha256:old0\n", encoding="utf-8")
        wanted = lock_dev.HEADER + "\nruff==0.17.6 \\\n    --hash=sha256:aaaa\n"
        with patch.object(lock_dev, "render", return_value=wanted):
            code, stdout, stderr = self.run_main([])
        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(
            stdout,
            f"lock_dev_requirements: wrote {self.lock} ({len(wanted.splitlines())} lines)\n",
        )
        self.assertEqual(self.lock.read_text(encoding="utf-8"), wanted)

    def test_boundary_unknown_option_exits_via_argparse(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            lock_dev.main(["--unknown"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
