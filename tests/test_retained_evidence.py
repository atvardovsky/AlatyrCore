"""Historical storage is never a substitute for literal current authority."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from target_adapter_validation.context import TargetRepositoryView
from retained_evidence import RetentionIndex, historical_artifact, read_regular


class RetainedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.old = ".ai/assistant/approvals/old.json"
        self.saved = ".ai/assistant/approvals/archive/2026-10/old.json"
        self.write(self.saved, b'{"approval_id":"old","status":"blocked"}\r\n')
        self.write("docs/review.md", b"Approved exact historical relocation; no current authority.\n")
        self.data = {"schema_version": 1, "record_kind": "alatyr-retained-evidence-index", "authority": "none",
                     "decision": self.ref("docs/review.md"), "entries": [{"original_path": self.old,
                     "retained_path": self.saved, "sha256": self.ref(self.saved)["sha256"],
                     "kind": "approval-record", "reason": "Preserve exact historical identity and bytes."}]}
        self.index = ".ai/assistant/retained-evidence-index.json"
        self.save()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def ref(self, name):
        return {"path": name, "sha256": hashlib.sha256((self.root / name).read_bytes()).hexdigest()}

    def save(self):
        self.write(self.index, json.dumps(self.data).encode())

    def load(self):
        return RetentionIndex(TargetRepositoryView(self.root), self.index)

    def test_exact_bytes_and_original_identity_survive_move(self):
        result = self.load().read(self.old, self.data["entries"][0]["sha256"], purpose="historical-witness")
        self.assertEqual(result.original_path, self.old)
        self.assertEqual(result.storage_path, self.saved)
        self.assertEqual(result.content, (self.root / self.saved).read_bytes())
        self.assertFalse((self.root / self.old).exists())

    def test_literal_crlf_history_requests_binary_descriptor(self):
        data = b'{\r\n  "approval_id": "old"\r\n}\r\n'
        self.write(self.old, data)
        view = TargetRepositoryView(self.root)
        native_binary = getattr(os, "O_BINARY", 0)
        binary_flag = native_binary or 0x8000
        open_file = os.open

        def verify_binary_open(path, flags):
            self.assertTrue(flags & binary_flag, "exact-byte evidence reads must request O_BINARY")
            return open_file(path, flags if native_binary else flags & ~binary_flag)

        with patch.object(os, "O_BINARY", binary_flag, create=True), patch.object(
            os, "open", side_effect=verify_binary_open
        ):
            artifact = historical_artifact(view, self.old, purpose="historical-witness")
        self.assertEqual(artifact.content, data)
        self.assertEqual(artifact.sha256, hashlib.sha256(data).hexdigest())

    def test_current_authority_purposes_never_follow_aliases(self):
        for purpose in ("current-approval", "current-source", "selected-task-completion", "unknown"):
            with self.subTest(purpose=purpose), self.assertRaises(ValueError):
                self.load().read(self.old, self.data["entries"][0]["sha256"], purpose=purpose)

    def test_stale_content_or_consumer_hash_fails(self):
        with self.assertRaises(ValueError):
            self.load().read(self.old, "0" * 64, purpose="predecessor-verification")
        self.write(self.saved, b"changed")
        with self.assertRaises(ValueError):
            self.load()

    def test_mutation_after_index_load_fails_with_same_cached_view(self):
        index = self.load()
        self.write(self.saved, b'changed after loading the index')
        with self.assertRaises(ValueError):
            index.read(self.old, self.data["entries"][0]["sha256"], purpose="historical-witness")

    def test_equal_size_mutation_with_restored_mtime_cannot_reuse_old_bytes(self):
        import os
        index = self.load(); path = self.root / self.saved; before = path.stat()
        path.write_bytes(b"x" * before.st_size)
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        with self.assertRaises(ValueError):
            index.read(self.old, self.data["entries"][0]["sha256"], purpose="historical-witness")

    def test_descriptor_timestamps_are_compared_to_the_same_metadata_source(self):
        real = os.fstat
        def descriptor_stat(fd):
            result = real(fd)
            fields = ("st_dev", "st_ino", "st_size", "st_nlink", "st_mtime_ns", "st_ctime_ns")
            cached = {field: getattr(result, field) for field in fields}
            cached["st_ctime_ns"] += 1
            return SimpleNamespace(**cached)
        class DescriptorView:
            fstat = staticmethod(descriptor_stat)

            def __getattr__(self, name):
                return getattr(os, name)

        with patch("retained_evidence.os", DescriptorView()):
            self.assertEqual(read_regular(TargetRepositoryView(self.root), self.saved),
                             (self.root / self.saved).read_bytes())

    def test_alias_collision_duplicate_chain_and_unsafe_paths_fail(self):
        original = json.loads(json.dumps(self.data))
        for field, value in (("original_path", "../escape"), ("original_path", ".ai/assistant/approvals/*.json"),
                             ("retained_path", self.old), ("retained_path", "/tmp/outside")):
            self.data = json.loads(json.dumps(original)); self.data["entries"][0][field] = value; self.save()
            with self.subTest(field=field, value=value), self.assertRaises(ValueError): self.load()
        self.data = original; self.data["entries"].append(dict(self.data["entries"][0])); self.save()
        with self.assertRaises(ValueError): self.load()

    def test_existing_original_is_ambiguous_even_with_identical_bytes(self):
        self.write(self.old, (self.root / self.saved).read_bytes())
        with self.assertRaises(ValueError): self.load()

    def test_symlink_and_hardlink_rejected(self):
        path = self.root / self.saved
        content = path.read_bytes(); path.unlink()
        self.write("outside.json", content); path.symlink_to(self.root / "outside.json")
        with self.assertRaises(ValueError): self.load()
        path.unlink(); path.hardlink_to(self.root / "outside.json")
        with self.assertRaises(ValueError): self.load()

    def test_duplicate_json_keys_and_extra_fields_rejected(self):
        self.write(self.index, b'{"schema_version":1,"schema_version":1}')
        with self.assertRaises(ValueError): self.load()
        self.data["future_authority"] = True; self.save()
        with self.assertRaises(ValueError): self.load()

    def test_native_archive_consumers_and_original_path_snapshot_parity(self):
        from target_adapter_validation.harness_scenarios.common import validator
        content = (self.root / self.saved).read_bytes()
        (self.root / self.saved).unlink(); (self.root / self.index).unlink()
        self.write(self.old, content)
        before = validator(self.root)
        before.check_approval_record_shape([self.root / self.old], historical=True)
        before.check_approval_hash_evidence([self.root / self.old], compare_current_patch=False)
        original_findings = [(f.level, f.code, f.path, f.message) for f in before.findings]
        snapshot = before.package_snapshot_digest([self.old], "history", historical=True)
        (self.root / self.old).unlink(); self.write(self.saved, content); self.save()
        after = validator(self.root)
        self.assertEqual(after.discover_approval_archive_records(), [self.root / self.old])
        after.check_approval_record_shape([self.root / self.old], historical=True)
        after.check_approval_hash_evidence([self.root / self.old], compare_current_patch=False)
        self.assertEqual([(f.level, f.code, f.path, f.message) for f in after.findings], original_findings)
        self.assertEqual(after.package_snapshot_digest([self.old], "history", historical=True), snapshot)
        self.assertIsNone(after.package_snapshot_digest([self.old], "current", historical=False))

    def test_physical_archive_selection_cannot_authorize_current_changes(self):
        from target_adapter_validation.harness_scenarios.common import validator
        current = validator(self.root)
        current.approval_records = [self.root / self.saved]
        current.check_current_approval_scope()
        self.assertIn("RETAINED_EVIDENCE_CURRENT_AUTHORITY", {f.code for f in current.findings})

    def unfinished_snapshot(self, *, status="implementing", selected=False, task=None):
        from target_adapter_validation.harness_scenarios.common import validator
        content = (self.root / self.saved).read_bytes()
        snapshot = hashlib.sha256(self.old.encode() + b"\0" + content + b"\0").hexdigest()
        package = {"evidence_classification": "historical-record", "package_id": "old-package",
                   "operation": {"id": "old-operation"}, "status": status,
                   "provenance": {"selected_file_snapshot": {"paths": [self.old], "digest": snapshot}}}
        checked = validator(self.root)
        source = ".ai/assistant/change-packages/old-package.json"
        checked.enforce_change_package = True
        checked.change_packages = [self.root / source] if selected else []
        checked.current_task_id = task
        checked.check_package_snapshot(package, source, self.root / source,
                                       status=status, before="unused", claim="limited")
        self.assertEqual(package["status"], status)
        return checked

    def test_unselected_unfinished_snapshot_consumes_exact_relocated_bytes(self):
        for status in ("implementing", "blocked"):
            with self.subTest(status=status):
                checked = self.unfinished_snapshot(status=status)
                self.assertFalse(checked.findings, checked.findings)

    def test_selected_or_same_task_unfinished_snapshot_requires_literal_bytes(self):
        for selected, task in ((True, None), (False, "old-package"), (False, "old-operation")):
            with self.subTest(selected=selected, task=task):
                checked = self.unfinished_snapshot(selected=selected, task=task)
                self.assertIn("PACKAGE_SNAPSHOT_FILE", {f.code for f in checked.findings if f.level == "error"})

    def test_unselected_unfinished_snapshot_rejects_damaged_retained_hash(self):
        self.data["entries"][0]["sha256"] = "0" * 64
        self.save()
        checked = self.unfinished_snapshot()
        self.assertIn("PACKAGE_SNAPSHOT_FILE", {f.code for f in checked.findings if f.level == "error"})

    def test_unfinished_snapshot_requires_proven_distinct_task_ownership(self):
        task = {"task_id": "separate-task", "operation_id": "unrelated-operation", "state": "active",
                "task_class": "small-task", "problem_model": None, "completion_evidence": None,
                "canonical_owners": [], "changed_fact_ids": [], "incident_family_id": "none",
                "predecessor_task_ids": [], "latest_failed_gate_id": "none"}
        index = {"schema_version": 1, "index_kind": "target-active-task-index", "tasks": [task]}
        index_path = ".ai/assistant/active-tasks.json"
        self.write(index_path, json.dumps(index).encode())
        distinct = self.unfinished_snapshot(task="separate-task")
        self.assertFalse(distinct.findings, distinct.findings)
        task["operation_id"] = "old-operation"
        self.write(index_path, json.dumps(index).encode())
        shared = self.unfinished_snapshot(task="separate-task")
        self.assertIn("PACKAGE_SNAPSHOT_FILE", {f.code for f in shared.findings if f.level == "error"})

    def test_active_approval_is_only_a_literal_file_not_an_authorization_alias(self):
        from target_adapter_validation.harness_scenarios.common import validator
        old_storage = self.root / self.saved
        self.saved = self.saved.replace("/archive/", "/records/")
        (self.root / self.saved).parent.mkdir(parents=True)
        old_storage.rename(self.root / self.saved)
        self.data["entries"][0]["retained_path"] = self.saved; self.save()
        current = validator(self.root); current.approval_records = [self.root / self.saved]
        current.check_current_approval_scope()
        self.assertNotIn("RETAINED_EVIDENCE_CURRENT_AUTHORITY", {f.code for f in current.findings})
        self.assertIn("APPROVAL_RECORD_FIELD_MISSING", {f.code for f in current.findings})
        # All original record validators ran; the storage binding grants no approval.
        with self.assertRaises(ValueError):
            self.load().read(self.old, self.data["entries"][0]["sha256"], purpose="current-approval")

    def test_native_package_index_render_and_preflight_preserve_original_identity(self):
        from check_change_packages import valid_package_fixture, changed_index_validator
        from render_change_package_index import expected_outputs
        from target_adapter_validation.preflight_packages import validate_package_prerequisites
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path, data = valid_package_fixture(root)
            original = path.relative_to(root).as_posix()
            # The original producer's status determines storage; it is never rewritten.
            index_path = root / ".ai/assistant/change-packages/index.json"
            index_before = index_path.read_bytes()
            location = "archive" if data["status"] == "complete" else "records"
            storage = ".ai/assistant/change-packages/" + location + "/2026-10/" + path.name
            destination = root / storage; destination.parent.mkdir(parents=True)
            path.rename(destination)
            decision = root / "docs/retention.md"; decision.parent.mkdir(exist_ok=True)
            decision.write_text("Exact historical storage review; no current authority.")
            registry = {"schema_version": 1, "record_kind": "alatyr-retained-evidence-index", "authority": "none",
                        "decision": {"path": "docs/retention.md", "sha256": hashlib.sha256(decision.read_bytes()).hexdigest()},
                        "entries": [{"original_path": original, "retained_path": storage, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                                     "kind": "change-package", "reason": "Keep original status and index identity; no completion claim."}]}
            (root / self.index).write_text(json.dumps(registry))
            checked = changed_index_validator(root)
            checked.check_change_package_index()
            validate_package_prerequisites(checked)
            self.assertFalse([f for f in checked.findings if f.level == "error"], checked.findings)
            rendered = expected_outputs(root)
            self.assertEqual(json.loads(rendered[index_path])["records"][0]["record"], original)
            self.assertEqual(index_path.read_bytes(), index_before)
            self.assertEqual(json.loads(destination.read_text())["status"], data["status"])

    def test_native_unfinished_package_stays_active_and_cannot_disappear(self):
        from tests.test_historical_snapshot_binding import HistoricalSnapshotTests
        from check_change_packages import changed_index_validator
        fixture = HistoricalSnapshotTests(); fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        before_selected = fixture.check(selected=True)
        original_selected_errors = {f.code for f in before_selected.findings if f.level == "error"}
        fixture.check()  # Original producer creates a valid blocked, unfinished package.
        root, path = fixture.target, fixture.path
        original = path.relative_to(root).as_posix()
        saved = ".ai/assistant/change-packages/records/2026-10/" + path.name
        destination = root / saved; destination.parent.mkdir(parents=True); path.rename(destination)
        decision = root / "retention.md"; decision.write_text("Keep exact unfinished identity, bytes and duties.")
        registry = {"schema_version": 1, "record_kind": "alatyr-retained-evidence-index", "authority": "none",
                    "decision": {"path": "retention.md", "sha256": hashlib.sha256(decision.read_bytes()).hexdigest()},
                    "entries": [{"original_path": original, "retained_path": saved, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
                                 "kind": "change-package", "reason": "Preserve the unfinished record and active index identity."}]}
        (root / self.index).write_text(json.dumps(registry))
        checked = changed_index_validator(root)
        phase = next(p for p in checked.validation_phases(None, "core", set()) if p.phase_id == "change-packages")
        phase.run()
        self.assertFalse([f for f in checked.findings if f.level == "error"], checked.findings)
        self.assertIn(original, checked.active_change_package_paths)
        selected = changed_index_validator(root); selected.change_packages = [root / original]
        selected_phase = next(p for p in selected.validation_phases(None, "core", set()) if p.phase_id == "change-packages")
        selected_phase.run()
        self.assertEqual({f.code for f in selected.findings if f.level == "error"}, original_selected_errors)
        self.assertNotIn("PACKAGE_MISSING", {f.code for f in selected.findings})
        index_path = root / ".ai/assistant/change-packages/index.json"
        index = json.loads(index_path.read_text()); index["records"] = []; index_path.write_text(json.dumps(index))
        missing = changed_index_validator(root); missing.check_change_package_index()
        self.assertIn("RETAINED_PACKAGE_INDEX_BINDING", {f.code for f in missing.findings})
