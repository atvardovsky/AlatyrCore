from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DiskGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.target = (Path(self.temporary.name) / "target").resolve()
        self.target.mkdir()
        self.temp_root = (Path(self.temporary.name) / "temp").resolve()
        self.temp_root.mkdir()

    def write(self, path: Path, size: int, age_days: float) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * size)
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        os.utime(path.parent, (stamp, stamp))
        return path

    def cli(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools/disk_guard.py"), *arguments],
            capture_output=True,
            text=True,
            check=False,
        )

    def audit(self, *arguments: str):
        result = self.cli("audit", "--target", str(self.target), "--json", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_fresh_directory_with_old_contents_is_not_stale(self):
        file = self.write(self.target / ".runtime-builds" / "fresh" / "artifact", 32, 30)
        os.utime(file.parent, None)
        report = self.audit("--target-root", ".runtime-builds")
        self.assertEqual(report["candidates"], [])

    def test_audit_selects_old_builds_and_nested_caches(self) -> None:
        old_build = self.write(self.target / ".runtime-builds" / "old" / "artifact", 4096, 10)
        new_build = self.write(self.target / ".runtime-builds" / "new" / "artifact", 4096, 1)
        runtime = self.target / ".ai/local/runtime-state" / "demo" / "preview"
        old_next = self.write(runtime / ".next" / "cache", 8192, 20)
        old_modules = self.write(runtime / "node_modules" / "package", 4096, 20)
        evidence = self.write(
            self.target / ".ai/local/runtime-state" / "demo" / "evidence.json", 128, 20
        )
        payload = self.audit(
            "--target-root",
            ".runtime-builds",
            "--cache-root",
            ".ai/local/runtime-state",
            "--cache-name",
            ".next",
            "--cache-name",
            "node_modules",
        )
        paths = {Path(item["path"]) for item in payload["candidates"]}
        self.assertIn(old_build.parent, paths)
        self.assertIn(old_next.parent, paths)
        self.assertIn(old_modules.parent, paths)
        self.assertNotIn(new_build.parent, paths)
        self.assertNotIn(evidence, paths)
        self.assertGreater(payload["reclaimable_bytes"], 8192)

    def test_audit_is_read_only(self) -> None:
        artifact = self.write(self.target / ".runtime-builds" / "old" / "artifact", 4096, 10)
        self.audit("--target-root", ".runtime-builds")
        self.assertTrue(artifact.is_file())

    def test_prune_is_dry_run_without_apply(self) -> None:
        artifact = self.write(self.target / ".runtime-builds" / "old" / "artifact", 4096, 10)
        result = self.cli(
            "prune",
            "--target",
            str(self.target),
            "--target-root",
            ".runtime-builds",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WOULD REMOVE", result.stdout)
        self.assertTrue(artifact.is_file())

    def test_prune_apply_removes_only_selected_caches(self) -> None:
        artifact = self.write(self.target / ".runtime-builds" / "old" / "artifact", 4096, 10)
        new_artifact = self.write(self.target / ".runtime-builds" / "new" / "artifact", 4096, 1)
        runtime = self.target / ".ai/local/runtime-state" / "demo" / "preview"
        next_cache = self.write(runtime / ".next" / "cache", 8192, 20)
        evidence = self.write(
            self.target / ".ai/local/runtime-state" / "demo" / "evidence.json", 128, 20
        )
        result = self.cli(
            "prune",
            "--target",
            str(self.target),
            "--target-root",
            ".runtime-builds",
            "--cache-root",
            ".ai/local/runtime-state",
            "--cache-name",
            ".next",
            "--apply",
            "--json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["removed"]), 2)
        self.assertFalse(artifact.parent.exists())
        self.assertFalse(next_cache.parent.exists())
        self.assertTrue(new_artifact.is_file())
        self.assertTrue(evidence.is_file())

    def test_preflight_reports_low_space(self) -> None:
        result = self.cli(
            "preflight",
            "--target",
            str(self.target),
            "--min-free-gb",
            "1000000",
            "--json",
        )
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["ok"])
        result = self.cli(
            "preflight",
            "--target",
            str(self.target),
            "--min-free-gb",
            "0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_temp_patterns_and_age(self) -> None:
        old = self.write(self.temp_root / "stem-old" / "artifact", 4096, 10)
        new = self.write(self.temp_root / "stem-new" / "artifact", 4096, 1)
        other = self.write(self.temp_root / "other-old" / "artifact", 4096, 10)
        payload = self.audit(
            "--temp-root",
            str(self.temp_root),
            "--temp-pattern",
            "stem*",
            "--temp-older-days",
            "7",
        )
        paths = {Path(item["path"]) for item in payload["candidates"]}
        self.assertIn(old.parent, paths)
        self.assertNotIn(new.parent, paths)
        self.assertNotIn(other.parent, paths)

    def test_prune_temp_requires_explicit_include(self) -> None:
        old = self.write(self.temp_root / "stem-old" / "artifact", 4096, 10)
        result = self.cli(
            "prune",
            "--target",
            str(self.target),
            "--temp-root",
            str(self.temp_root),
            "--temp-pattern",
            "stem*",
            "--apply",
        )
        self.assertEqual(result.returncode, 2)
        self.assertTrue(old.is_file())
        result = self.cli(
            "prune",
            "--target",
            str(self.target),
            "--temp-root",
            str(self.temp_root),
            "--temp-pattern",
            "stem*",
            "--include-temp",
            "--apply",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(old.parent.exists())

    def test_prune_rejects_redirected_root_inside_target_and_external_temp_root(self):
        actual = self.target / "real"
        marker = self.write(actual / "important", 32, 12)
        link = self.target / "alias"
        try:
            link.symlink_to(actual, target_is_directory=True)
        except OSError:
            self.skipTest("directory links unavailable")
        for options in (["--target-root", "alias"], ["--temp-root", str(link), "--temp-pattern", "*",
                        "--include-temp"]):
            result = self.cli("prune", "--target", str(self.target), *options, "--apply")
            self.assertEqual(result.returncode, 2, result)
            self.assertTrue(marker.exists())

    def test_prune_refuses_project_as_temporary_candidate(self):
        marker = self.write(self.target / "important", 32, 15)
        result = self.cli("prune", "--target", str(self.target), "--temp-root", str(self.target.parent),
                          "--temp-pattern", self.target.name, "--include-temp", "--apply")
        self.assertEqual(result.returncode, 2, result)
        self.assertTrue(marker.exists())

    def test_prune_rejects_git_metadata_and_nested_worktrees(self):
        for root, leaf in ((".git", ".git/config"), ("old", "old/worktree/.git/HEAD")):
            marker = self.write(self.target / leaf, 32, 14)
            result = self.cli("prune", "--target", str(self.target), "--target-root", root, "--apply")
            self.assertEqual(result.returncode, 2, result)
            self.assertTrue(marker.exists())

    def test_target_root_escape_is_rejected(self) -> None:
        result = self.cli(
            "audit",
            "--target",
            str(self.target),
            "--target-root",
            "../outside",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("escapes", result.stderr)

    def test_symlink_is_not_removed(self) -> None:
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir()
        self.write(outside / "artifact", 4096, 10)
        builds = self.target / ".runtime-builds"
        builds.mkdir()
        try:
            (builds / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks are unavailable")
        result = self.cli(
            "prune",
            "--target",
            str(self.target),
            "--target-root",
            ".runtime-builds",
            "--apply",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((builds / "link").is_symlink())
        self.assertTrue((outside / "artifact").is_file())

    def test_cache_root_requires_cache_name(self) -> None:
        (self.target / ".ai/local/runtime-state").mkdir(parents=True)
        result = self.cli(
            "audit",
            "--target",
            str(self.target),
            "--cache-root",
            ".ai/local/runtime-state",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--cache-name", result.stderr)


if __name__ == "__main__":
    unittest.main()
