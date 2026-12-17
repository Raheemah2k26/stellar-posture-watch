#!/usr/bin/env python3
"""Focused boundary tests for `render` in scripts/lock_dev_requirements.py (issue #214)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import lock_dev_requirements as lock_dev  # noqa: E402


def _json_response(payload: object) -> io.BytesIO:
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


class TestRenderBoundary(unittest.TestCase):
    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)
        self.req = self.tmp / "requirements-dev.txt"
        self.req.write_text("ruff==0.17.6\n", encoding="utf-8")

    def tearDown(self) -> None:
        self._directory.cleanup()

    def test_empty_resolution_returns_header_verbatim(self) -> None:
        with (
            patch.object(lock_dev, "resolve", return_value=[]) as mock_resolve,
            patch.object(lock_dev, "hashes_for") as mock_hashes,
        ):
            self.assertEqual(lock_dev.render(self.req), lock_dev.HEADER)
        mock_resolve.assert_called_once_with(self.req)
        mock_hashes.assert_not_called()

    def test_single_package_single_digest_has_no_continuation_backslash(self) -> None:
        with (
            patch.object(lock_dev, "resolve", return_value=[("ruff", "0.17.6")]),
            patch.object(lock_dev, "hashes_for", return_value=["aaaa"]),
        ):
            self.assertEqual(
                lock_dev.render(self.req),
                lock_dev.HEADER + "\nruff==0.17.6 \\\n    --hash=sha256:aaaa\n",
            )

    def test_multiple_digests_continue_every_hash_line_but_the_last(self) -> None:
        with (
            patch.object(lock_dev, "resolve", return_value=[("mypy", "2.4.0")]),
            patch.object(lock_dev, "hashes_for", return_value=["1111", "2222", "3333"]),
        ):
            self.assertEqual(
                lock_dev.render(self.req),
                lock_dev.HEADER
                + "\nmypy==2.4.0 \\\n"
                + "    --hash=sha256:1111 \\\n"
                + "    --hash=sha256:2222 \\\n"
                + "    --hash=sha256:3333\n",
            )

    def test_representative_two_package_resolution_pins_exact_layout(self) -> None:
        payloads = {
            "mypy": {"urls": [{"digests": {"sha256": "2222"}}, {"digests": {"sha256": "1111"}}]},
            "ruff": {"urls": [{"digests": {"sha256": "aaaa"}}]},
        }
        report = {
            "install": [
                {"metadata": {"name": "ruff", "version": "0.17.6"}},
                {"metadata": {"name": "mypy", "version": "2.4.0"}},
            ]
        }
        fake = subprocess.CompletedProcess(
            args=["pip"],
            returncode=0,
            stdout=json.dumps(report),
            stderr="",
        )

        def _urlopen(url: str, timeout: int) -> io.BytesIO:
            self.assertEqual(timeout, 30)
            name = url.split("/")[4]
            return _json_response(payloads[name])

        with (
            patch.object(lock_dev.subprocess, "run", return_value=fake),
            patch.object(lock_dev.urllib.request, "urlopen", side_effect=_urlopen) as mock_open,
        ):
            rendered = lock_dev.render(self.req)

        self.assertEqual(
            rendered,
            lock_dev.HEADER
            + "\nmypy==2.4.0 \\\n"
            + "    --hash=sha256:1111 \\\n"
            + "    --hash=sha256:2222\n"
            + "\nruff==0.17.6 \\\n"
            + "    --hash=sha256:aaaa\n",
        )
        self.assertEqual(
            [call.args[0] for call in mock_open.call_args_list],
            [
                "https://pypi.org/pypi/mypy/2.4.0/json",
                "https://pypi.org/pypi/ruff/0.17.6/json",
            ],
        )

    def test_symbol_is_exported_on_module(self) -> None:
        self.assertTrue(callable(lock_dev.render))


if __name__ == "__main__":
    unittest.main()
