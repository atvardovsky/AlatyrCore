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


class RamGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = (Path(self.temporary.name) / "shm").resolve()
        self.root.mkdir()
        self.meminfo = (Path(self.temporary.name) / "meminfo").resolve()
        self.meminfo.write_text(
            "MemTotal: 1048576 kB\n"
            "MemAvailable: 524288 kB\n"
            "SwapTotal: 1048576 kB\n"
            "SwapFree: 524288 kB\n"
            "Shmem: 262144 kB\n",
            encoding="utf-8",
        )

    def write(self, path: Path, size: int, age_days: float) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * size)
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        os.utime(path.parent, (stamp, stamp))
        return path

    def cli(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools/ram_guard.py"), *arguments],
            capture_output=True,
            text=True,
            check=False,
        )

    def common(self, *arguments: str) -> list[str]:
        return [
            "--shm-root",
            str(self.root),
            "--meminfo",
            str(self.meminfo),
            *arguments,
        ]

    def test_audit_selects_old_patterned_entries(self) -> None:
        old = self.write(self.root / "stem-old" / "artifact", 4096, 2)
        new = self.write(self.root / "stem-new" / "artifact", 4096, 0.1)
        other = self.write(self.root / "other" / "artifact", 4096, 2)
        result = self.cli(
            "audit",
            *self.common("--pattern", "stem*", "--older-than-days", "1", "--json"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        paths = {Path(item["path"]) for item in payload["candidates"]}
        self.assertIn(old.parent, paths)
        self.assertNotIn(new.parent, paths)
        self.assertNotIn(other.parent, paths)
        self.assertEqual(payload["memory"]["available_bytes"], 524288 * 1024)
        self.assertGreater(payload["shm"]["total_bytes"], 0)

    def test_audit_is_read_only(self) -> None:
        artifact = self.write(self.root / "stem-old" / "artifact", 4096, 2)
        self.cli("audit", *self.common("--pattern", "stem*", "--older-than-days", "1"))
        self.assertTrue(artifact.is_file())

    def test_prune_dry_run_then_apply(self) -> None:
        old = self.write(self.root / "stem-old" / "artifact", 4096, 2)
        new = self.write(self.root / "stem-new" / "artifact", 4096, 0.1)
        result = self.cli(
            "prune",
            *self.common("--pattern", "stem*", "--older-than-days", "1", "--json"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        dry_run = json.loads(result.stdout)
        self.assertFalse(dry_run["applied"])
        self.assertEqual(len(dry_run["selected"]), 1)
        self.assertTrue(old.parent.exists())
        result = self.cli(
            "prune",
            *self.common(
                "--pattern",
                "stem*",
                "--older-than-days",
                "1",
                "--apply",
                "--json",
            ),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["removed"]), 1)
        self.assertFalse(old.parent.exists())
        self.assertTrue(new.is_file())

    def test_prune_does_not_remove_its_live_working_folder(self):
        marker = self.write(self.root / "job-protected" / "data", 32, 3)
        command = [sys.executable, "-B", str(ROOT / "tools/ram_guard.py"), "prune",
                   *self.common("--pattern", "job-*", "--apply", "--json")]
        result = subprocess.run(command, cwd=marker.parent, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["removed"], [])
        self.assertTrue(marker.exists())

    def test_prune_requires_pattern(self) -> None:
        result = self.cli("prune", *self.common("--apply"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--pattern", result.stderr)

    def test_preflight_thresholds(self) -> None:
        result = self.cli(
            "preflight",
            *self.common("--min-available-gb", "1000000", "--json"),
        )
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        result = self.cli(
            "preflight",
            *self.common(
                "--min-available-gb",
                "0",
                "--min-shm-free-gb",
                "0",
                "--min-swap-free-gb",
                "0",
            ),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_symlink_is_not_selected(self) -> None:
        outside = Path(self.temporary.name) / "outside"
        outside.mkdir()
        self.write(outside / "artifact", 4096, 2)
        try:
            (self.root / "stem-link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks are unavailable")
        result = self.cli(
            "prune",
            *self.common(
                "--pattern",
                "stem*",
                "--older-than-days",
                "1",
                "--apply",
                "--json",
            ),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / "stem-link").is_symlink())
        self.assertTrue((outside / "artifact").is_file())

    def test_linked_shm_root_and_git_metadata_cannot_be_applied(self):
        marker = self.write(self.root / "stale" / "data", 32, 3)
        git_file = self.write(self.root / ".git" / "HEAD", 32, 3)
        result = self.cli("prune", *self.common("--pattern", ".git", "--apply", "--json"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(git_file.is_file())
        link = self.root.parent / "redirect"
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("directory symlinks unavailable")
        result = self.cli("prune", "--shm-root", str(link), "--meminfo", str(self.meminfo),
                          "--pattern", "stale*", "--apply")
        self.assertEqual(result.returncode, 2, result)
        self.assertTrue(marker.exists())
        nested = self.write(marker.parent / "cache" / "data", 32, 3)
        result = self.cli("prune", "--shm-root", str(link / "stale"), "--meminfo", str(self.meminfo),
                          "--pattern", "cache", "--apply")
        self.assertEqual(result.returncode, 2, result)
        self.assertTrue(nested.exists())

    def test_disabled_top_does_not_scan_open_handles_or_directory(self):
        from unittest.mock import patch
        sys.path.insert(0, str(ROOT / "tools"))
        import ram_guard
        with patch.object(ram_guard, "_open_paths") as handles, patch.object(ram_guard, "entry_stats") as stats:
            self.write(self.root / "fixture", 5, 1)
            args = ram_guard.build_parser().parse_args(["audit", *self.common("--top", "0", "--json")])
            with patch("builtins.print"):
                ram_guard._audit(args)
            handles.assert_not_called()
            stats.assert_not_called()

    def test_active_candidate_is_skipped(self) -> None:
        if not Path("/proc").is_dir():
            self.skipTest("active-file detection requires /proc")
        artifact = self.write(self.root / "stem-old" / "artifact", 4096, 2)
        with artifact.open("rb"):
            result = self.cli(
                "prune",
                *self.common(
                    "--pattern",
                    "stem*",
                    "--older-than-days",
                    "1",
                    "--apply",
                    "--json",
                ),
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["removed"], [])
        self.assertTrue(artifact.is_file())

    def test_invalid_bounds_are_rejected(self) -> None:
        result = self.cli("audit", *self.common("--older-than-days", "-1"))
        self.assertEqual(result.returncode, 2)
        result = self.cli("audit", *self.common("--top", "999"))
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
