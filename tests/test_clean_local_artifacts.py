from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from clean_local_artifacts import collect_candidates, remove_candidate  # noqa: E402


class ArtifactCleanupTests(unittest.TestCase):
    def test_active_environment_and_project_ancestor_never_selected(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            env = root / "env"
            env.mkdir()
            (env / "keep").touch()
            stale = root / "stale"
            stale.mkdir()
            before = collect_candidates(root, cutoff=float("inf"))
            selected = next(row for row in before if row.path == env)
            with patch.object(sys, "prefix", str(env)):
                self.assertEqual([row.path for row in collect_candidates(root, float("inf"))], [stale])
                with self.assertRaises(ValueError):
                    remove_candidate(selected)
            self.assertTrue((env / "keep").is_file())

    def test_equal_size_and_timestamp_do_not_authorize_a_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "log"
            path.write_bytes(b"old")
            os.utime(path, (10, 10))
            candidate, = collect_candidates(root, cutoff=20)
            path.rename(root / "old")
            path.write_bytes(b"new")
            os.utime(path, (10, 10))
            with self.assertRaises(ValueError):
                remove_candidate(candidate)
            self.assertEqual(path.read_bytes(), b"new")

    def test_ancestor_redirect_is_rejected_at_discovery_and_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            original, alias = root / "original", root / "alias"
            (original / "runs").mkdir(parents=True)
            data = original / "runs/report"
            data.write_bytes(b"retain")
            try:
                alias.symlink_to(original, target_is_directory=True)
            except OSError:
                self.skipTest("directory links unavailable")
            with self.assertRaises(ValueError):
                collect_candidates(alias / "runs", float("inf"))
            candidate, = collect_candidates(original / "runs", float("inf"))
            original.rename(root / "retained")
            original.symlink_to(root / "retained", target_is_directory=True)
            with self.assertRaises(ValueError):
                remove_candidate(candidate)
            self.assertEqual(data.read_bytes(), b"retain")

    def test_refuses_linked_root_and_changed_content_after_scan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            run = root / "run"
            run.mkdir()
            marker = run / "evidence"
            marker.write_bytes(b"old")
            candidate, = collect_candidates(root, cutoff=float("inf"))
            marker.write_bytes(b"current evidence")
            with self.assertRaises(ValueError):
                remove_candidate(candidate)
            self.assertTrue(marker.exists())
            link = root / "redirect"
            try:
                link.symlink_to(run, target_is_directory=True)
            except OSError:
                self.skipTest("directory links unavailable")
            with self.assertRaises(ValueError):
                collect_candidates(link, cutoff=float("inf"))
            self.assertEqual(marker.read_bytes(), b"current evidence")

    def test_selects_only_entries_whose_newest_content_is_old(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            old = root / "old-run"
            old.mkdir()
            old_file = old / "report.json"
            old_file.write_text("{}\n", encoding="utf-8")
            recent = root / "recent-run"
            recent.mkdir()
            recent_file = recent / "report.json"
            recent_file.write_text("{}\n", encoding="utf-8")
            os.utime(old, (10, 10))
            os.utime(old_file, (10, 10))
            os.utime(recent, (100, 100))
            os.utime(recent_file, (100, 100))

            candidates = collect_candidates(root, cutoff=50)

            self.assertEqual([candidate.path.name for candidate in candidates], ["old-run"])

    def test_removes_selected_directory_without_touching_sibling(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            selected = root / "selected"
            selected.mkdir()
            (selected / "output.txt").write_text("output", encoding="utf-8")
            sibling = root / "keep"
            sibling.mkdir()

            candidate = next(
                item
                for item in collect_candidates(root, cutoff=float("inf"))
                if item.path == selected
            )
            remove_candidate(candidate)

            self.assertFalse(selected.exists())
            self.assertTrue(sibling.exists())


if __name__ == "__main__":
    unittest.main()
