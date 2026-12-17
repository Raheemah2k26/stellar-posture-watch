#!/usr/bin/env python3
"""Focused boundary tests for roadmap_progress.START (issue #254)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import roadmap_progress  # noqa: E402
from roadmap_progress import END, START, main, replace_block  # noqa: E402


class TestRoadmapProgressStart(unittest.TestCase):
    """Pin boundary and representative behaviour of roadmap_progress.START."""

    def setUp(self) -> None:
        self._directory = TemporaryDirectory()
        self.tmp = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def _sample_doc(self, start_marker: str = START, body: str = "stale") -> str:
        lines = [
            "# ROADMAP: test",
            "",
            "### Phase 0: Ground work",
            "",
            "- [x] **0.1** First.",
            "- [ ] **0.2** Second.",
            "",
            "## Gates",
            "",
            "- [x] **G1** Gate.",
            "",
            start_marker,
        ]
        if body:
            lines.append(body)
        lines.extend([END, "", "## Changelog", ""])
        return "\n".join(lines)

    def test_start_constant_exact_value_and_presence_in_repo_roadmap(self) -> None:
        self.assertEqual(START, "<!-- PROGRESS:START -->")
        self.assertIs(roadmap_progress.START, START)

        roadmap = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn(START, roadmap)
        self.assertLess(roadmap.index(START), roadmap.index(END, roadmap.index(START)))

    def test_representative_replace_block_and_main_roundtrip(self) -> None:
        doc = self._sample_doc(body="old row")
        replaced = replace_block(doc, "new table")
        self.assertIn(f"{START}\nnew table\n{END}", replaced)
        self.assertNotIn("old row", replaced)
        self.assertTrue(replaced.startswith("# ROADMAP: test\n"))
        self.assertTrue(replaced.endswith("\n## Changelog\n"))

        path = self.tmp / "ROADMAP.md"
        path.write_text(doc, encoding="utf-8")
        self.assertEqual(main([str(path)]), 0)
        self.assertEqual(main(["--check", str(path)]), 0)

    def test_boundary_missing_start_marker_exits_with_clear_message(self) -> None:
        doc = self._sample_doc(start_marker="", body="")
        path = self.tmp / "missing-start.md"
        path.write_text(doc, encoding="utf-8")
        with self.assertRaises(SystemExit) as ctx:
            main([str(path)])
        self.assertIn(START, str(ctx.exception))
        self.assertIn(END, str(ctx.exception))

    def test_boundary_altered_start_marker_is_not_matched(self) -> None:
        for variant in (
            "<!--  PROGRESS:START -->",
            "<!-- PROGRESS:START  -->",
            "<!-- progress:start -->",
            "<!--PROGRESS:START-->",
        ):
            with self.subTest(variant=variant):
                path = self.tmp / "variant.md"
                path.write_text(self._sample_doc(start_marker=variant), encoding="utf-8")
                with self.assertRaises(SystemExit) as ctx:
                    main(["--check", str(path)])
                self.assertIn(START, str(ctx.exception))

    def test_boundary_start_at_bof_and_adjacent_to_end(self) -> None:
        text = f"{START}\n{END}"
        replaced = replace_block(text, "body")
        self.assertEqual(replaced, f"{START}\nbody\n{END}")


if __name__ == "__main__":
    unittest.main()
