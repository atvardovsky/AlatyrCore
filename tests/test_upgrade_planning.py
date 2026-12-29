from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from plan_target_upgrade import (  # noqa: E402
    materialize_git_subtree,
    replace_assessment_outputs,
    source_commit_for_version,
)


class HistoricalContractTests(unittest.TestCase):
    def test_publish_refuses_a_late_writer_and_removes_only_own_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            staged = [root / name for name in ("first", "second")]
            final = [root / "out" / path.name for path in staged]
            for path in staged:
                path.write_bytes(b"new")
            final[0].parent.mkdir()
            self.assertFalse(any(path.exists() for path in final))
            final[1].write_bytes(b"winner")
            with self.assertRaises(FileExistsError):
                replace_assessment_outputs(staged, final, overwrite=False)
            self.assertFalse(final[0].exists())
            self.assertEqual(final[1].read_bytes(), b"winner")
            final[1].unlink()
            replace_assessment_outputs(staged, final, overwrite=False)
            self.assertEqual([path.read_bytes() for path in final], [b"new", b"new"])

    def test_failed_install_and_failed_restore_keep_the_originals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage, output = root / "stage", root / "output"
            stage.mkdir()
            output.mkdir()
            staged, final = ([folder / name for name in ("a", "b")] for folder in (stage, output))
            for path in staged:
                path.write_bytes(b"new")
            for path in final:
                path.write_bytes(b"original " + path.name.encode())
            link = os.link

            def fail_install_and_restore(source, destination):
                if source == staged[1] or source.parent != stage:
                    raise OSError("cannot install or restore")
                link(source, destination)

            with patch("support_write_transaction.os.link", side_effect=fail_install_and_restore):
                with self.assertRaisesRegex(OSError, "recover originals at") as raised:
                    replace_assessment_outputs(staged, final, overwrite=True)
            recovery, = output.glob(".alatyr-assessment-backup-*")
            self.assertIn(str(recovery), str(raised.exception))
            self.assertEqual(sorted(p.read_bytes() for p in recovery.iterdir()), [b"original a", b"original b"])

    def test_assessment_replacement_rolls_back_the_complete_set(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged_dir = root / "staged"
            destination_dir = root / "assessment"
            staged_dir.mkdir()
            destination_dir.mkdir()
            names = [
                "migration.md",
                "impact.json",
                "validation.json",
                "assessment.md",
            ]
            staged = [staged_dir / name for name in names]
            destinations = [destination_dir / name for name in names]
            for path in staged:
                path.write_text("new", encoding="utf-8")
            for path in destinations:
                path.write_text("old", encoding="utf-8")

            real_link = os.link
            calls = 0

            def fail_second_install(source: Path, destination: Path) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("simulated replacement failure")
                real_link(source, destination)

            with patch(
                "support_write_transaction.os.link", side_effect=fail_second_install
            ):
                with self.assertRaisesRegex(
                    OSError, "simulated replacement failure"
                ):
                    replace_assessment_outputs(staged, destinations, overwrite=True)

            self.assertEqual(
                [path.read_text(encoding="utf-8") for path in destinations],
                ["old"] * 4,
            )

    def test_version_commit_materializes_exact_contract_subtree(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory) / "source"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(
                ["git", "config", "user.email", "test@example.invalid"],
                cwd=repo,
                check=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Test"], cwd=repo, check=True
            )
            (repo / "VERSION").write_text("1.2.3\n", encoding="utf-8")
            (repo / "schemas").mkdir()
            (repo / "schemas" / "contract.json").write_text(
                '{"version": 1}\n', encoding="utf-8"
            )
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "baseline"], cwd=repo, check=True)

            commit = source_commit_for_version(repo, "1.2.3")
            self.assertIsNotNone(commit)
            destination = Path(directory) / "materialized"
            self.assertTrue(
                materialize_git_subtree(repo, str(commit), "schemas", destination)
            )
            self.assertEqual(
                (destination / "contract.json").read_text(encoding="utf-8"),
                '{"version": 1}\n',
            )

    def test_failed_preflight_preserves_existing_assessment_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            (target / ".ai/framework").mkdir(parents=True)
            (target / ".ai/alatyr.yaml").write_text(
                "schema_version: 46\n"
                "framework:\n"
                "  version: 0.1.0-alpha.56\n"
                "  template_version: 51\n"
                "  pack: invalid-pack\n"
                "installation:\n"
                "  support_profile: core\n",
                encoding="utf-8",
            )
            (target / ".ai/framework/rule-registry.json").write_text(
                '{"schema_version": 1, "rules": []}\n', encoding="utf-8"
            )
            output = Path(directory) / "assessment"
            output.mkdir()
            preserved = output / "migration-report.md"
            preserved.write_text("preserve me\n", encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools/plan_target_upgrade.py"),
                    "--target",
                    str(target),
                    "--framework-source",
                    str(ROOT),
                    "--output-dir",
                    str(output),
                    "--overwrite",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 2)
            self.assertEqual(preserved.read_text(encoding="utf-8"), "preserve me\n")
            self.assertEqual(sorted(path.name for path in output.iterdir()), [preserved.name])


if __name__ == "__main__":
    unittest.main()
