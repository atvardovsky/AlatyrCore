from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from merge_readiness import qualify_review
from merge_support import check_merge_support


def review_record(base, candidate, head, *, method="ancestry"):
    return {
        "schema_version": 1, "review_kind": "alatyr-merge-review",
        "repository_id": "test-project", "task_id": "merge-task", "task_revision": 7,
        "destination_base": base, "candidate_revision": candidate, "reviewed_head": head,
        "integration_method": method,
        "logical_review": {"state": "resolved", "evidence_ref": "review:combined",
                           "checked_owners": ["docs/architecture.md"]},
        "approval": {"state": "not-required", "evidence_ref": "review:unprotected"},
    }


class MergeReadinessTests(unittest.TestCase):
    def setUp(self):
        from check_lifecycle_conformance import run_git

        self.lab = tempfile.TemporaryDirectory()
        self.addCleanup(self.lab.cleanup)
        self.target = Path(self.lab.name).resolve() / "target"
        self.target.mkdir()
        self.git = lambda *args: run_git(self.target, *args)
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Merge fixture")
        self.base = self.commit("Destination")
        self.git("checkout", "-qb", "reviewed")
        self.head = self.commit("Reviewed head")
        self.git("checkout", "-qb", "candidate", self.base)
        self.candidate = self.commit("Unrelated")
        self.path = self.target.parent / "review.json"

    def commit(self, label):
        self.git("commit", "--allow-empty", "-qm", label)
        return self.git("rev-parse", "HEAD")

    def decide(self, record, *, current_revision=7, changed_pin=False, records=(), checkout_review=False):
        path = self.target / ".git/review.json" if checkout_review else self.path
        raw = json.dumps(record).encode()
        path.write_bytes(raw)
        fetched = SimpleNamespace(merge_review=path, merge_review_sha256=hashlib.sha256(raw).hexdigest(),
                                  merge_repository="test-project", merge_task="merge-task",
                                  merge_task_revision=current_revision, reviewed_head=self.head,
                                  approval_record=records)
        if changed_pin:
            path.write_bytes(raw + b"\n")
        calls = []

        def verify():
            calls.append("support")
            return 0, None

        code, result = check_merge_support(self.target, self.base, self.candidate, verify,
            qualify=lambda: qualify_review(self.target, self.base, self.candidate, fetched))
        return code, result, calls

    def test_candidate_omitting_review_stops_before_support_validation(self):
        code, result, calls = self.decide(review_record(self.base, self.candidate, self.head))
        self.assertEqual((code, calls), (2, []))
        self.assertIn("does not incorporate", result["reason"])

    def test_full_ready_binding_and_missing_or_stale_controls(self):
        self.git("merge", "--no-ff", "-qm", "Integrate review", self.head)
        self.candidate = self.git("rev-parse", "HEAD")
        record = review_record(self.base, self.candidate, self.head)
        code, report, calls = self.decide(record)
        self.assertEqual((code, report["state"], calls), (0, "merge-ready", ["support"]))
        self.assertEqual(report["review_binding"]["reviewed_head"], self.head)
        self.assertFalse(report["acceptance_granted"])
        self.assertFalse(report["authorization_granted"])
        for override in ({"current_revision": 8}, {"changed_pin": True}, {"checkout_review": True}):
            with self.subTest(override=override):
                self.assertEqual(self.decide(record, **override)[::2], (2, []))
        for field, value in (("task_revision", True), ("schema_version", True),
                             ("logical_review", {"checked_owners": [{}]}), ("approval", []),
                             ("reviewed_head", self.base), ("candidate_revision", self.head),
                             ("destination_base", self.head), ("repository_id", "other")):
            with self.subTest(field=field):
                self.assertEqual(self.decide({**record, field: value})[::2], (2, []))
        record["approval"]["state"] = "required"
        self.assertEqual(self.decide(record)[::2], (2, []))

    def test_rewritten_integration_needs_reviewed_provider_reference(self):
        for method in ("squash", "rebase"):
            with self.subTest(method=method):
                record = review_record(self.base, self.candidate, self.head, method=method)
                self.assertEqual(self.decide(record)[::2], (2, []))
                record["integration_ref"] = "test-provider:verified-integration"
                code, report, calls = self.decide(record)
                self.assertEqual((code, report["state"], calls), (0, "merge-ready", ["support"]))

    def test_detached_inspection_cannot_return_acceptance_or_write_output(self):
        for args in (["--json"], ["--output", str(self.target.parent / "output.json")],
                     ["--require-task-acceptance", "--task-class", "standard-task", "--task-id", "merge-task"]):
            command = [sys.executable, "-B", str(ROOT / "tools/validate_target_adapter.py"), "--target",
                       str(self.target), "--diff-ref", self.base, "--inspect-merge-candidate", self.candidate, *args]
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("merge inspection requires full read-only validation", result.stderr)
        self.assertFalse((self.target.parent / "output.json").exists())
