from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from report_adapter_health import build_capability_advisory, render_text  # noqa: E402
from validate_target_adapter import Finding, findings_payload  # noqa: E402
from adapter_health_views import repair_plan
from target_adapter_validation.context import TargetRepositoryView


class AdapterHealthReportTests(unittest.TestCase):
    def test_comparison_route_is_opt_in_bound_and_keeps_the_exit_code(self):
        import contextlib
        import io
        from unittest.mock import patch
        import report_adapter_health as health

        context = {"configuration_sha256": "d" * 64, "producer_sha256": "a" * 64}
        def current(**_):
            return findings_payload([Finding("warning", "WATCH", "Review input", "doc.md")],
                                    target=ROOT, strict_warnings=True)
        def invoke(*options, identities=()):
            argv = ["doctor", "--target", str(ROOT), "--strict-warnings", "--json", *options]
            with patch.object(sys, "argv", argv), patch.object(health, "health_payload", current), \
                    patch("plan_target_upgrade.comparison_context", side_effect=identities), \
                    contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(health.main(), 1)
                return json.loads(output.getvalue())

        self.assertNotIn("comparison_context", invoke())
        initial = invoke("--comparison-snapshot", identities=[context, context])
        self.assertEqual(initial["comparison_context"], context)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(initial))
            for after, expected in ((context, "comparable"), ({}, "unknown"),
                                    ({**context, "configuration_sha256": "9" * 64}, "unknown")):
                result = invoke("--baseline-validation-report", str(path), identities=[context, after])
                self.assertEqual(result["warning_changes"]["state"], expected)
                self.assertEqual(result["findings"], initial["findings"])
                self.assertEqual(result["counts"], initial["counts"])
                self.assertEqual(result["exit_code"], initial["exit_code"])
                self.assertEqual(result["placeholder_validation"], initial["placeholder_validation"])

    def test_warning_changes_count_occurrences_and_never_relax_current_health(self):
        import copy
        from adapter_health_views import warning_changes
        from report_adapter_health import _baseline

        def report(digests):
            payload = findings_payload(
                [Finding("warning", "EXAMPLE", "Check input", "doc.md",
                         details={"evidence_binding": {"path": "owner.md", "sha256": key * 64}})
                 for key in digests], target=ROOT, strict_warnings=True)
            payload["comparison_context"] = {"configuration_sha256": "b" * 64, "producer_sha256": "c" * 64}
            return payload

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "before.json"
            path.write_text(json.dumps(report("aab")))
            baseline = _baseline(path)
            path.write_bytes(b'{"findings": [], "findings": []}')
            with self.assertRaises(ValueError):
                _baseline(path)
        current = report("acaa")
        original = copy.deepcopy(current)
        delta = warning_changes(current, baseline)
        self.assertEqual(current, original)
        self.assertEqual(delta["state"], "comparable", delta)
        self.assertEqual((delta["introduced"], delta["carried"], delta["not_observed"]), (2, 2, 1))
        current["warning_changes"] = delta
        self.assertIn("2 new, 2 carried, 1 no longer observed", render_text(current, mode="status"))
        self.assertEqual(current["exit_code"], 1)
        for key, value in (("target", "other"), ("comparison_context", {}), ("strict_warnings", False),
                           ("counts", {}), ("findings", [None])):
            with self.subTest(key=key):
                self.assertEqual(warning_changes(current, {**baseline, key: value})["state"], "unknown")
        baseline["findings"][0]["details"]["evidence_binding"]["sha256"] = []
        self.assertEqual(warning_changes(current, baseline)["state"], "unknown")

    def test_catalog_is_bounded_and_does_not_follow_external_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            path = target / ".ai/framework/capabilities.json"
            path.parent.mkdir(parents=True)
            def review():
                return build_capability_advisory(target=target, framework_source=ROOT, required_capabilities=[])
            path.write_bytes(b" " * (1024 * 1024 + 1))
            self.assertIn("installed_catalog_error", review())
            path.unlink()
            try:
                path.symlink_to(ROOT / "framework/capabilities.json")
            except OSError as exc:
                self.skipTest(str(exc))
            self.assertIn("installed_catalog_error", review())

    def test_health_reports_absent_and_disabled_guards_without_interception_claims(self):
        from report_adapter_health import health_payload
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            payload = health_payload(target=target)
            self.assertEqual(payload["guard_activation"]["state"], "absent")
            self.assertEqual(payload["validation_safety"]["state"], "no-policy")
            self.assertFalse(payload["validation_safety"]["interception_verified"])
            self.assertEqual(payload["adapter_applicability"]["state"], "not-detected")
            self.assertFalse(payload["adapter_applicability"]["automatic_activation"])
            policy = json.loads((ROOT / "templates/target/.ai/assistant/policies/lifecycle-hooks.json").read_text())
            policy["enabled"] = False
            path = target / ".ai/assistant/policies/lifecycle-hooks.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(policy))
            payload = health_payload(target=target)
            self.assertEqual(payload["guard_activation"]["state"], "disabled")
            self.assertFalse(payload["guard_activation"]["native_interception_verified"])
            self.assertIn("Guard activation: disabled", render_text(payload))
            manifest = target / ".ai/alatyr.yaml"
            manifest.write_text("schema_version: 1\n")
            payload = health_payload(target=target)
            self.assertEqual(payload["adapter_applicability"]["state"], "adapter-present")
            self.assertEqual(payload["adapter_applicability"]["guard_state"], "disabled")
            self.assertIn("does not prove intentional exclusion", payload["adapter_applicability"]["limitation"])

    def test_repair_plan_names_exact_missing_bindings_without_waiving_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            path = target / ".ai/assistant/active-tasks.json"
            path.parent.mkdir(parents=True)
            binding = {"path": ".ai/.runtime/problem-models/task.json", "sha256": "a" * 64}
            path.write_text(json.dumps({"tasks": [{"task_id": "active-one", "state": "active", "problem_model": binding}]}))
            findings = [{"level": "error", "code": "ACTIVE_TASK_BINDING", "path": path.relative_to(target).as_posix(), "message": "missing registered model"},
                        {"level": "warning", "code": "TASK_HISTORICAL_SNAPSHOT", "path": "closure.json", "message": "historical attention"}]
            before = json.dumps(findings, sort_keys=True)
            plan = repair_plan(TargetRepositoryView(target), findings)
            self.assertEqual(json.dumps(findings, sort_keys=True), before)
            prerequisite = plan["steps"][0]
            self.assertEqual(prerequisite["task_id"], "active-one")
            self.assertEqual(prerequisite["path"], binding["path"])
            self.assertEqual(prerequisite["expected_sha256"], binding["sha256"])
            self.assertEqual(prerequisite["action"], "recover-exact-evidence")
            self.assertIn(prerequisite["id"], plan["steps"][1]["requires"])
            self.assertEqual(len(plan["historical_attention_groups"]), 1)
            self.assertEqual(plan["findings_preserved"], 2)
            self.assertFalse(plan["findings_waived"])

    def test_repair_guidance_does_not_reopen_a_valid_foreign_handoff(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            witness = {}
            for name in ("model", "projection"):
                path = target / f".ai/assistant/task-evidence/foreign-task/content/{name}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"{}")
                witness[name] = {"path": path.relative_to(target).as_posix(), "sha256": hashlib.sha256(b"{}").hexdigest()}
            header = {"task_id": "foreign-task", "state": "active", "problem_model": {"path": ".ai/.runtime/problem-models/foreign.json", "sha256": witness["model"]["sha256"]}, "analysis_handoff": witness}
            index = target / ".ai/assistant/active-tasks.json"
            index.write_text(json.dumps({"tasks": [header]}))
            findings = [{"level": "error", "code": "ACTIVE_TASK_BINDING", "path": index.relative_to(target).as_posix(), "message": "a separate registered task is unavailable"}]
            plan = repair_plan(TargetRepositoryView(target), findings)
            self.assertFalse(any(step["kind"] == "prerequisite" for step in plan["steps"]))
            findings.append({"level": "error", "code": "ACTIVE_TASK_REHYDRATION_REQUIRED", "path": index.relative_to(target).as_posix(), "message": "foreign-task: restore selected task"})
            plan = repair_plan(TargetRepositoryView(target), findings)
            self.assertTrue(any(step["kind"] == "prerequisite" for step in plan["steps"]))

    def test_required_task_acceptance_cannot_pass_without_checked_closure(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [], target=Path(directory), strict_warnings=False,
                installation_state="accepted", current_task_id="current-task",
                current_task_class="standard-task", require_task_acceptance=True,
            )
        self.assertNotEqual(payload["exit_code"], 0)
        self.assertEqual(payload["task_acceptance"]["state"], "blocked")
        self.assertIn("TASK_ACCEPTANCE_REQUIRED", {item["code"] for item in payload["findings"]})
        self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])

    def test_capability_comparison_finds_missing_and_unknown_requirements(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            target = root / "target"
            for base, modules in [
                (source / "framework", {"installed": {}, "runtime-observation": {}}),
                (target / ".ai/framework", {"installed": {}}),
            ]:
                base.mkdir(parents=True)
                (base / "capabilities.json").write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "capability_kind": "alatyr-optional-module-catalog",
                            "surfaces": {},
                            "modules": {
                                key: {
                                    "module_kind": "governance-support",
                                    "min_framework_pack": "core",
                                    "requires": [],
                                }
                                for key in modules
                            },
                        }
                    ),
                    encoding="utf-8",
                )
            advisory = build_capability_advisory(
                target=target,
                framework_source=source,
                required_capabilities=["runtime-observation", "not-real"],
            )
        self.assertEqual(advisory["missing_from_installation"], ["runtime-observation"])
        self.assertEqual(advisory["unknown_to_source"], ["not-real"])
        self.assertTrue(advisory["blocking"])

    def test_capability_advisory_is_visible(self) -> None:
        payload = {
            "adapter_health": {"state": "attention", "repair_operations": []},
            "health_layers": {},
            "evidence": {},
            "counts": {},
            "placeholder_validation": {},
            "findings": [],
            "capability_advisory": {
                "missing_from_installation": ["runtime-observation"],
                "unknown_to_source": [],
                "available_in_source": ["runtime-observation"],
            },
        }
        text = render_text(payload)
        self.assertIn(
            "Required capabilities missing from installation: runtime-observation",
            text,
        )
        self.assertIn(
            "Capabilities available after assessment/update: runtime-observation",
            text,
        )

    def test_changed_scope_never_produces_acceptance_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
                validation_scope="changed",
            )

        self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])
        self.assertEqual(payload["adapter_health"]["state"], "unverified")
        self.assertEqual(
            payload["health_layers"]["current_change"]["state"], "not-evaluated"
        )
        self.assertIn(
            "repository worktree evidence is unavailable",
            payload["placeholder_validation"]["acceptance_blockers"],
        )

    def test_partial_archive_mode_never_produces_acceptance_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
                approval_archive_summary={"mode": "changed"},
            )

        self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])

    def test_staging_health_is_unverified_and_not_acceptance_eligible(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [],
                target=Path(directory),
                strict_warnings=False,
                validation_phase="migration-staging",
                installation_state="staged",
            )

        text = render_text(payload)

        self.assertIn("Alatyr adapter health: unverified", text)
        self.assertIn("Installation state: staged", text)
        self.assertIn(
            "Health layers: installation=staged support=unverified "
            "current_change=not-evaluated",
            text,
        )
        self.assertIn("Acceptance eligible: no", text)
        self.assertIn("Observed revision: unavailable", text)
        self.assertNotIn("None", text)
        self.assertIn("Repair operations: none", text)

    def test_blocking_findings_are_visible(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [Finding("error", "MANIFEST_SCHEMA", "invalid manifest", ".ai/alatyr.yaml")],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
            )

        text = render_text(payload)

        self.assertIn("Alatyr adapter health: blocked", text)
        self.assertIn("Blocking findings:", text)
        self.assertIn("MANIFEST_SCHEMA: invalid manifest [.ai/alatyr.yaml]", text)
        self.assertEqual(payload["health_layers"]["installation"]["state"], "degraded")

    def test_stale_support_does_not_change_accepted_installation_layer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [
                    Finding(
                        "error",
                        "SUPPORT_STATE_STALE",
                        "support state differs",
                        ".ai/support-state.json",
                    )
                ],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
            )

        self.assertEqual(payload["health_layers"]["installation"]["state"], "accepted")
        self.assertEqual(payload["health_layers"]["support"]["state"], "blocked")
        self.assertEqual(
            payload["health_layers"]["current_change"]["state"], "not-evaluated"
        )

    def test_missing_required_contract_blocks_support_layer(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [
                    Finding(
                        "error",
                        "REQUIRED_FILE_MISSING",
                        "required adapter file is missing",
                        ".ai/assistant/validation-contract.json",
                    )
                ],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
            )

        self.assertEqual(payload["health_layers"]["installation"]["state"], "accepted")
        self.assertEqual(payload["health_layers"]["support"]["state"], "blocked")

    def test_selected_change_evidence_is_reported_separately(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
                diff_ref="HEAD~1",
                approval_records_selected=1,
                change_packages_selected=1,
                approval_scope_enforced=True,
                change_package_enforced=True,
            )

        current = payload["health_layers"]["current_change"]
        self.assertEqual(current["state"], "partial")
        self.assertFalse(current["semantic_correctness_proven"])
        self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])

    def test_historical_approval_does_not_impersonate_current_diff_failure(self) -> None:
        from tests.test_approval_scope_command import run_git
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            run_git(target, "init", "-q")
            run_git(target, "config", "user.name", "Fixture")
            run_git(target, "config", "user.email", "fixture@example.invalid")
            (target / "source.txt").write_text("base", encoding="utf-8")
            run_git(target, "add", ".")
            run_git(target, "commit", "-qm", "baseline")
            (target / "source.txt").write_text("change", encoding="utf-8")
            history = Finding("error", "APPROVAL_PLAN_HASH_MISMATCH", "legacy record",
                              evidence_scope="approval-archive")
            kwargs = dict(target=target, strict_warnings=False, installation_state="accepted",
                          diff_ref="HEAD", approval_records_selected=1, approval_scope_enforced=True)
            payload = findings_payload([history], **kwargs)
            self.assertEqual(payload["health_layers"]["current_change"]["state"], "structurally-checked")
            self.assertEqual(payload["health_layers"]["approval_archive"]["blocking_findings"], 1)
            self.assertEqual(payload["evidence"]["observed_revision"],
                             payload["health_layers"]["current_change"]["change_set"]["head_revision"])
            self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])
            self.assertEqual(payload["findings"][0]["evidence_scope"], "approval-archive")
            current = Finding("error", "APPROVAL_PLAN_HASH_MISMATCH", "selected record")
            failed = findings_payload([history, current], **kwargs)
            self.assertEqual(failed["health_layers"]["current_change"]["state"], "blocked")

    def test_dirty_change_requires_diff_approval_and_package_enforcement(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=target, check=True)
            subprocess.run(
                ["git", "config", "user.email", "fixture@example.invalid"],
                cwd=target,
                check=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "Fixture"], cwd=target, check=True
            )
            (target / "tracked.txt").write_text("before\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=target, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=target, check=True)
            (target / "tracked.txt").write_text("after\n", encoding="utf-8")

            payload = findings_payload(
                [],
                target=target,
                strict_warnings=False,
                installation_state="accepted",
            )

        self.assertFalse(payload["placeholder_validation"]["acceptance_eligible"])
        self.assertEqual(payload["evidence"]["worktree_state"], "dirty")
        self.assertIn(
            "current change has no Git diff reference",
            payload["placeholder_validation"]["acceptance_blockers"],
        )

    def test_status_mode_omits_detailed_repair_findings(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            payload = findings_payload(
                [Finding("error", "MANIFEST_SCHEMA", "invalid manifest", ".ai/alatyr.yaml")],
                target=Path(directory),
                strict_warnings=False,
                installation_state="accepted",
            )

        text = render_text(payload, mode="status")

        self.assertIn("Alatyr adapter health: blocked", text)
        self.assertIn("Repair operations: run doctor for prioritized repair routes", text)
        self.assertIn("Finding details: run doctor for prioritized findings", text)
        self.assertNotIn("Blocking findings:", text)


if __name__ == "__main__":
    unittest.main()
