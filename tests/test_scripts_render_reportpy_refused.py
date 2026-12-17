#!/usr/bin/env python3
"""Focused boundary tests for render_report.Refused (issue #231)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import render_report  # noqa: E402
from render_report import Refused  # noqa: E402


class TestRefused(unittest.TestCase):
    """Pin boundary and representative behaviour of Refused."""

    def test_representative_message_is_preserved(self) -> None:
        message = "report reports/hostile.json: accounts[0] is not an object"
        error = Refused(message)
        self.assertEqual(str(error), message)
        self.assertEqual(error.args, (message,))

    def test_boundary_no_argument_and_empty_message(self) -> None:
        self.assertEqual(str(Refused()), "")
        self.assertEqual(Refused().args, ())
        self.assertEqual(str(Refused("")), "")
        self.assertEqual(Refused("").args, ("",))

    def test_raise_and_catch_as_refused_and_exception(self) -> None:
        message = "exit 2, never a partial body"
        with self.assertRaises(Refused) as ctx:
            raise Refused(message)
        self.assertEqual(str(ctx.exception), message)
        self.assertIsInstance(ctx.exception, Exception)

    def test_boundary_catch_does_not_swallow_other_exceptions(self) -> None:
        with self.assertRaises(ValueError):
            raise ValueError("not a refusal")

    def test_hierarchy_is_direct_exception_subclass(self) -> None:
        self.assertEqual(Refused.__mro__, (Refused, Exception, BaseException, object))
        self.assertTrue(issubclass(Refused, Exception))

    def test_symbol_is_exported_on_render_report(self) -> None:
        self.assertIs(render_report.Refused, Refused)


if __name__ == "__main__":
    unittest.main()
