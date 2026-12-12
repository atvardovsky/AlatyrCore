from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from target_adapter_validation.worktree_routing import (  # noqa: E402
    branch_exists,
    current_branch,
    routing_issues,
)
from validate_target_adapter import AdapterValidatorConfig, Validator  # noqa: E402
from worktree_readiness import readiness  # noqa: E402


def git(cwd: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


class WorktreeRoutingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.target = Path(self.temporary.name) / "target"
        self.target.mkdir()
        git(self.target, "init", "-q")
        git(self.target, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.target, "config", "user.email", "fixture@example.invalid")
        git(self.target, "config", "user.name", "Fixture")
        (self.target / "README.md").write_text("fixture\n", encoding="utf-8")
        (self.target / ".ai").mkdir()
        self.write_manifest()
        git(self.target, "add", ".")
        git(self.target, "commit", "-qm", "fixture")

    def write_manifest(self, *, require: bool = False) -> None:
        require_line = "  require_canonical_worktree: true\n" if require else ""
        (self.target / ".ai/alatyr.yaml").write_text(
            "branch_policy:\n"
            "  alatyr_development_branch: preDev-alatyr\n"
            f"{require_line}",
            encoding="utf-8",
        )

    def manifest(self) -> dict:
        return {
            "branch_policy": {
                "alatyr_development_branch": "preDev-alatyr",
            }
        }

    def canonical_worktree(self) -> Path:
        path = Path(self.temporary.name) / "canonical"
        git(self.target, "branch", "preDev-alatyr")
        git(self.target, "worktree", "add", "-q", str(path), "preDev-alatyr")
        return path

    def test_current_main_requires_the_canonical_worktree(self) -> None:
        canonical = self.canonical_worktree()
        issues = routing_issues(self.target, self.manifest())

        self.assertEqual([issue["code"] for issue in issues], ["WORKTREE_ROUTING_REQUIRED"])
        self.assertTrue(issues[0]["blocking"])
        self.assertIn(canonical.as_posix(), issues[0]["message"])

    def test_current_canonical_branch_is_ready(self) -> None:
        git(self.target, "switch", "-q", "-c", "preDev-alatyr")

        self.assertEqual(routing_issues(self.target, self.manifest()), [])

    def test_canonical_identity_does_not_mask_behind_or_diverged_history(self):
        git(self.target, "switch", "-q", "-c", "preDev-alatyr")
        manifest = self.manifest()
        manifest["branch_policy"]["require_canonical_upstream_base"] = True
        self.assertEqual(routing_issues(self.target, manifest, acceptance=True)[0]["code"], "WORKTREE_UPSTREAM_UNAVAILABLE")
        git(self.target, "branch", "--set-upstream-to", "main")
        self.assertEqual(routing_issues(self.target, manifest, acceptance=True), [])
        git(self.target, "switch", "-q", "main")
        git(self.target, "commit", "--allow-empty", "-qm", "Advance upstream")
        git(self.target, "switch", "-q", "preDev-alatyr")
        issue = routing_issues(self.target, manifest, acceptance=True)[0]
        self.assertEqual((issue["code"], issue["level"]), ("WORKTREE_UPSTREAM_BEHIND", "error"))
        git(self.target, "commit", "--allow-empty", "-qm", "Advance checkout independently")
        issue = routing_issues(self.target, manifest, acceptance=True)[0]
        self.assertEqual((issue["code"], issue["level"]), ("WORKTREE_UPSTREAM_DIVERGED", "error"))
        warning = routing_issues(self.target, self.manifest(), acceptance=True)[0]
        self.assertFalse(warning["blocking"])
        self.assertEqual(warning["level"], "warning")
        git(self.target, "merge", "--no-edit", "main")
        self.assertEqual(routing_issues(self.target, manifest, acceptance=True), [])

    def test_missing_canonical_worktree_path_is_reported(self) -> None:
        canonical = self.canonical_worktree()
        shutil.rmtree(canonical)
        issues = routing_issues(self.target, self.manifest())

        self.assertEqual([issue["code"] for issue in issues], ["WORKTREE_PATH_MISSING"])
        self.assertTrue(issues[0]["blocking"])

    def test_reused_empty_directory_is_not_recommended(self) -> None:
        canonical = self.canonical_worktree()
        moved = Path(self.temporary.name) / "moved"
        canonical.rename(moved)
        canonical.mkdir()
        before_branch = current_branch(self.target)

        issues = routing_issues(self.target, self.manifest(), acceptance=True)

        self.assertEqual([issue["code"] for issue in issues], ["WORKTREE_PATH_INVALID"])
        self.assertTrue(issues[0]["blocking"])
        self.assertIn("repair the worktree registration", issues[0]["message"])
        self.assertNotIn("use the canonical", issues[0]["message"])
        self.assertEqual(current_branch(self.target), before_branch)
        self.assertFalse((canonical / ".git").exists())

    def test_missing_branch_and_absent_policy_keep_previous_behavior(self) -> None:
        self.assertFalse(branch_exists(self.target, "preDev-alatyr"))
        self.assertEqual(routing_issues(self.target, self.manifest()), [])
        self.assertEqual(routing_issues(self.target, {}), [])
        manifest = self.manifest()
        manifest["branch_policy"]["require_canonical_upstream_base"] = True
        issue = routing_issues(self.target, manifest, acceptance=True)[0]
        self.assertEqual((issue["code"], issue["level"]), ("WORKTREE_UPSTREAM_UNAVAILABLE", "error"))

    def test_missing_strict_canonical_branch_is_not_implicitly_accepted(self) -> None:
        manifest = self.manifest()
        manifest["branch_policy"]["require_canonical_worktree"] = True
        issue, = routing_issues(self.target, manifest, acceptance=True)
        self.assertEqual((issue["code"], issue["level"], issue["blocking"]),
                         ("WORKTREE_CANONICAL_UNAVAILABLE", "error", True))
        git(self.target, "checkout", "-q", "--detach")
        self.assertEqual(routing_issues(self.target, manifest, allow_detached=True), [])

    def test_redirect_inspects_the_destination_upstream_not_the_current_checkout(self):
        candidate = self.canonical_worktree()
        git(candidate, "branch", "--set-upstream-to", "main")
        git(self.target, "commit", "--allow-empty", "-qm", "Advance destination upstream")
        issues = routing_issues(self.target, self.manifest())
        self.assertEqual([item["code"] for item in issues],
                         ["WORKTREE_ROUTING_REQUIRED", "WORKTREE_UPSTREAM_BEHIND"])
        self.assertIn("reconcile", issues[0]["message"])
        self.assertIn(candidate.as_posix(), issues[0]["message"])

    def test_detached_release_checkout_can_be_explicitly_allowed(self) -> None:
        self.canonical_worktree()
        git(self.target, "checkout", "-q", "--detach")

        self.assertEqual(
            [issue["code"] for issue in routing_issues(self.target, self.manifest())],
            ["WORKTREE_ROUTING_REQUIRED"],
        )
        self.assertEqual(
            routing_issues(
                self.target, self.manifest(), allow_detached=True
            ),
            [],
        )

    def test_readiness_surfaces_routing_issue(self) -> None:
        self.canonical_worktree()

        report = readiness(self.target, None)
        codes = {issue["code"] for issue in report["issues"]}

        self.assertEqual(report["state"], "blocked")
        self.assertIn("WORKTREE_ROUTING_REQUIRED", codes)

    def test_takeover_routes_before_reading_old_worktree_task_bytes(self):
        self.canonical_worktree()
        path = self.target / ".ai/assistant/team/tasks"
        path.mkdir(parents=True)
        (path / "malformed.json").write_text("{")
        report = readiness(self.target, None, "selected", takeover=True)
        self.assertEqual(report["state"], "blocked")
        self.assertEqual(report["takeover"]["state"], "worktree-route-required")
        self.assertEqual(report["task_bindings"], [])
        self.assertEqual([row["code"] for row in report["issues"]], ["WORKTREE_ROUTING_REQUIRED"])

    def test_validator_warns_or_errors_according_to_policy(self) -> None:
        self.canonical_worktree()
        validator = Validator(
            self.target,
            framework_source=None,
            diff_ref=None,
            approval_records=[],
            enforce_approval_scope=False,
            change_packages=[],
            enforce_change_package=False,
            migration_diff=None,
            allow_placeholders=True,
            allow_local_paths=[],
            config=AdapterValidatorConfig(),
            validation_phase="migration-staging",
        )
        validator.check_worktree_routing()
        self.assertIn(
            "WORKTREE_ROUTING_REQUIRED",
            {finding.code for finding in validator.findings},
        )
        self.assertEqual(
            {finding.level for finding in validator.findings},
            {"warning"},
        )

        self.write_manifest(require=True)
        strict = Validator(
            self.target,
            framework_source=None,
            diff_ref=None,
            approval_records=[],
            enforce_approval_scope=False,
            change_packages=[],
            enforce_change_package=False,
            migration_diff=None,
            allow_placeholders=False,
            allow_local_paths=[],
            config=AdapterValidatorConfig(),
            validation_phase="acceptance",
        )
        strict.check_worktree_routing()
        self.assertIn(
            "WORKTREE_ROUTING_REQUIRED",
            {finding.code for finding in strict.findings},
        )
        self.assertEqual(
            {finding.level for finding in strict.findings},
            {"error"},
        )


    def test_explicit_checkout_roles_do_not_choose_or_publish_a_worktree(self) -> None:
        self.canonical_worktree()
        git(self.target, "branch", "release")
        before = git(self.target, "status", "--porcelain")
        report = readiness(self.target, show_roles=True, publication_ref="refs/heads/release")
        roles = report["checkout_roles"]
        self.assertEqual(roles["policy_source"]["declared_branch"]["ref"], "refs/heads/preDev-alatyr")
        self.assertEqual(roles["policy_source"]["matches_committed_policy"], "not-checked")
        self.assertEqual(roles["execution_checkout"]["branch"], "main")
        self.assertEqual(roles["publication_destination"]["ref"], "refs/heads/release")
        self.assertEqual(roles["publication_destination"]["revision"], git(self.target, "rev-parse", "refs/heads/release"))
        self.assertFalse(roles["live_remote_verified"])
        self.assertFalse(report["authorization_granted"])
        self.assertEqual(git(self.target, "status", "--porcelain"), before)
        malformed = readiness(self.target, publication_ref="refs/heads/release^{commit}")
        self.assertEqual(malformed["checkout_roles"]["publication_destination"]["state"], "unavailable")


if __name__ == "__main__":
    unittest.main()
