"""Reviewed notices preserve facts and never excuse current acceptance."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from target_adapter_validation.harness_scenarios.common import validator


class ReviewedWarningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.record = ".ai/assistant/approvals/old.json"
        self.index = ".ai/assistant/reviewed-warning-dispositions.json"
        self.message = "approval record says the patch changed after approval"
        self.write(self.record, {"use_result": {"patch_changed_after_approval": "yes; old declaration"}})
        self.write("docs/decision.md", "Explicit review of exact historical gaps; no current authority.")
        self.write("docs/owner.md", "Historical gaps remain visible and cannot authorize new work.")
        self.data = {"schema_version": 1, "record_kind": "alatyr-reviewed-warning-dispositions", "authority": "none",
                     "reviewed_by": "Human maintainer", "reviewed_at": "2026-10-20T18:00:00Z",
                     "decision": self.ref("docs/decision.md"), "owner": self.ref("docs/owner.md"),
                     "entries": [{**self.ref(self.record), "code": "APPROVAL_PATCH_CHANGED", "message": self.message,
                                  "classification": "acknowledged-historical-gap", "reason": "Preserve the old changed-patch declaration; no approval is supplied."}]}
        self.save()

    def write(self, name, data):
        path = self.root / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def ref(self, name):
        return {"path": name, "sha256": hashlib.sha256((self.root / name).read_bytes()).hexdigest()}

    def save(self): self.write(self.index, self.data)

    def run_archive(self, *, enabled=True, selected=False):
        current = validator(self.root)
        current.reviewed_warning_dispositions = self.root / self.index if enabled else None
        if selected: current.approval_records = [self.root / self.record]
        current.check_approval_hash_evidence([self.root / self.record], compare_current_patch=selected)
        current.finish_reviewed_dispositions()
        return current

    def test_exact_native_archive_warning_becomes_visible_non_authorizing_notice(self):
        before = (self.root / self.record).read_bytes()
        current = self.run_archive()
        finding = next(f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED")
        self.assertEqual(finding.level, "info"); self.assertEqual(finding.message, self.message)
        self.assertEqual(finding.path, self.record)
        self.assertEqual(finding.details["reviewed_disposition"]["authority"], "none")
        self.assertEqual((self.root / self.record).read_bytes(), before)

    def test_default_and_selected_current_are_strict(self):
        self.assertEqual(next(f for f in self.run_archive(enabled=False).findings if f.code == "APPROVAL_PATCH_CHANGED").level, "warning")
        current = self.run_archive(selected=True)
        self.assertEqual(next(f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED").level, "warning")
        self.assertTrue(any(f.level == "error" for f in current.findings))

    def test_retained_alias_lookup_reuses_work_but_rechecks_selected_identity(self):
        from retained_evidence import load_retention_bindings
        from target_adapter_validation.reviewed_warning_dispositions import ReviewedDispositions

        retained = ".ai/assistant/approvals/archive/2026-10/old.json"
        self.write(retained, (self.root / self.record).read_text())
        (self.root / self.record).unlink()
        self.write(".ai/assistant/retained-evidence-index.json", {
            "schema_version": 1, "record_kind": "alatyr-retained-evidence-index", "authority": "none",
            "decision": self.ref("docs/decision.md"),
            "entries": [{"original_path": self.record, "retained_path": retained,
                         "sha256": self.ref(retained)["sha256"], "kind": "approval-record", "reason": "Preserve exact archived bytes"}],
        })
        current = validator(self.root)
        review = ReviewedDispositions(current, self.root / self.index)
        current.approval_records = [self.root / "different.json"]
        args = ("APPROVAL_PATCH_CHANGED", self.message, self.record)
        with patch("target_adapter_validation.reviewed_warning_dispositions.load_retention_bindings",
                   wraps=load_retention_bindings) as load:
            for _ in range(10):
                result = review.disposition(*args, eligible=True)
                self.assertEqual(result["index"], self.ref(self.index))
            self.assertEqual(load.call_count, 1)
            current.approval_records = [self.root / retained.upper()]
            self.assertIsNone(review.disposition(*args, eligible=True))
            self.assertTrue(any(f.code == "REVIEWED_WARNING_CURRENT_CONFLICT" for f in current.findings))
            self.assertEqual(load.call_count, 2)

    def test_stale_source_or_unobserved_message_rolls_back_every_disposition(self):
        for field in ("sha256", "message"):
            old = self.data["entries"][0][field]
            self.data["entries"][0][field] = "0" * 64 if field == "sha256" else "different message"
            self.save(); current = self.run_archive()
            self.assertTrue(any(f.level == "error" for f in current.findings))
            self.assertEqual(next(f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED").level, "warning")
            self.data["entries"][0][field] = old

    def test_unsafe_duplicate_unknown_code_extra_fields_and_future_review_fail(self):
        original = json.loads(json.dumps(self.data))
        changes = [("path", "../escape"), ("path", ".ai/assistant/approvals/*.json"),
                   ("code", "TASK_CLOSURE_NOT_FINAL"), ("code", "UNKNOWN_CODE")]
        for field, value in changes:
            self.data = json.loads(json.dumps(original)); self.data["entries"][0][field] = value; self.save()
            self.assertTrue(any(f.level == "error" for f in self.run_archive().findings))
        self.data = json.loads(json.dumps(original)); self.data["entries"].append(dict(self.data["entries"][0])); self.save()
        self.assertTrue(any(f.level == "error" for f in self.run_archive().findings))
        self.data = json.loads(json.dumps(original)); self.data["extra"] = True; self.save()
        self.assertTrue(any(f.level == "error" for f in self.run_archive().findings))
        self.data = json.loads(json.dumps(original)); self.data["reviewed_at"] = "2999-01-01T00:00:00Z"; self.save()
        self.assertTrue(any(f.level == "error" for f in self.run_archive().findings))

    def test_reviewed_members_are_not_lost_by_archive_compaction(self):
        current = self.run_archive()
        current._compact_approval_archive_findings(0)
        item = next(f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED")
        self.assertEqual(item.details["reviewed_disposition"]["source"]["path"], self.record)

    def test_changed_decision_invalidates_whole_review(self):
        self.write("docs/decision.md", "changed review")
        self.assertTrue(any(f.level == "error" for f in self.run_archive().findings))

    def test_native_261_member_review_preserves_unreviewed_member_and_every_notice(self):
        records = []
        for index in range(261):
            name = f".ai/assistant/approvals/member-{index}.json"
            self.write(name, {"use_result": {"patch_changed_after_approval": "yes"}})
            records.append(self.root / name)
            if index < 260:
                self.data["entries"].append({**self.data["entries"][0], **self.ref(name)})
        self.data["entries"] = self.data["entries"][1:]; self.save()
        current = validator(self.root); current.reviewed_warning_dispositions = self.root / self.index
        current.check_approval_hash_evidence(records, compare_current_patch=False)
        current._compact_approval_archive_findings(0); current.finish_reviewed_dispositions()
        notices = [f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED" and f.level == "info"]
        warnings = [f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED" and f.level == "warning"]
        self.assertEqual(len(notices), 260); self.assertEqual(len(warnings), 1)
        self.assertEqual(len({f.details["reviewed_disposition"]["source"]["path"] for f in notices}), 260)
        self.assertFalse(any(f.level == "error" for f in current.findings))

    def test_one_unobserved_entry_restores_earlier_reviewed_warning(self):
        self.data["entries"].append({**self.data["entries"][0], "message": "never emitted"}); self.save()
        current = self.run_archive()
        self.assertTrue(any(f.level == "error" for f in current.findings))
        self.assertFalse(any(f.details and "reviewed_disposition" in f.details for f in current.findings))

    def test_explicit_config_uses_review_only_for_full_audit(self):
        from validate_target_adapter import Validator, load_validator_config
        self.write(".ai/assistant/validator-config.json", {"schema_version": 1, "reviewed_warning_dispositions": self.index})
        config, errors = load_validator_config(self.root, None)
        self.assertFalse([item for item in errors if item.level == "error"])
        for mode in ("full", "none"):
            current = Validator(self.root, framework_source=None, diff_ref=None, approval_records=[], enforce_approval_scope=False,
                change_packages=[], enforce_change_package=False, migration_diff=None, allow_placeholders=True,
                allow_local_paths=[], config=config, approval_archive_mode=mode)
            current.check_approval_hash_evidence([self.root / self.record], compare_current_patch=False)
            current.finish_reviewed_dispositions()
            finding = next(f for f in current.findings if f.code == "APPROVAL_PATCH_CHANGED")
            self.assertEqual(finding.level, "info" if mode == "full" else "warning")
            self.assertEqual(any(f.code == "REVIEWED_WARNING_DISPOSITIONS_PARTIAL" for f in current.findings), mode == "none")

    def test_current_engineering_ownership_is_record_specific(self):
        source = ".ai/project/engineering-evidence/records/old.json"
        self.write(source, {"evidence_id": "old-evidence"})
        model = ".ai/.runtime/model.json"
        self.write(model, {"evidence_refs": []})
        task = {"task_id": "current-task", "operation_id": "current-operation", "problem_model": self.ref(model), "completion_evidence": None}
        self.write(".ai/assistant/active-tasks.json", {"tasks": [task]})
        current = validator(self.root); current.current_task_id = "current-task"
        self.assertTrue(current.engineering_review_is_historical(source))
        self.write(model, {"evidence_refs": [source]}); task["problem_model"] = self.ref(model)
        self.write(".ai/assistant/active-tasks.json", {"tasks": [task]})
        selected = validator(self.root); selected.current_task_id = "current-task"
        self.assertFalse(selected.engineering_review_is_historical(source))
        self.write(".ai/assistant/active-tasks.json", {"tasks": []})
        unknown = validator(self.root); unknown.current_task_id = "current-task"
        self.assertFalse(unknown.engineering_review_is_historical(source))
