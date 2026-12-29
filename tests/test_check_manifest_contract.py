from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_all  # noqa: E402
from check_check_manifest import (  # noqa: E402
    SourcePathIndex,
    declaration_matches_source,
    direct_local_tool_dependencies,
    evidence_contract_profile_failures,
    evidence_contract_routing_failures,
    tool_command_routing_failures,
)
from source_check_manifest import load_manifest as load_source_check_manifest  # noqa: E402


def manifest_entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "id": "example",
        "command": ["tools/check_all.py"],
        "contract_inputs": ["tools/check_manifest.json"],
        "implementation_paths": ["tools/check_all.py"],
        "trigger_paths": ["tools/check_manifest.json", "tools/check_all.py"],
    }
    entry.update(overrides)
    return entry


class CheckManifestContractTests(unittest.TestCase):
    def test_all_derived_routes_match_materialized_explicit_declarations(self):
        from source_check_manifest import matches, routes, micro_routes
        current = load_source_check_manifest()
        raw = json.loads((ROOT / "tools/check_manifest.json").read_text())
        by_id = {row["id"]: row for row in current}
        for entry in raw["checks"]:
            if entry.pop("derive_trigger_paths", False):
                entry["trigger_paths"] = by_id[entry["id"]]["trigger_paths"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            expanded = load_source_check_manifest(path)
        paths = ["tools/context_planning.py", "tests/test_source_maintenance.py",
                 "schemas/alatyr-task-closure.schema.json", "framework/context-router.md",
                 "templates/target/.ai/assistant/context-profiles.md", "unknown/file.md", "README.md", "VERSION"]
        for before, after in zip(current, expanded):
            self.assertEqual(before["id"], after["id"])
            self.assertEqual({k: v for k, v in before.items() if k != "derive_trigger_paths"},
                             {k: v for k, v in after.items() if k != "derive_trigger_paths"})
            for path in paths:
                for predicate in (matches, routes, micro_routes):
                    self.assertEqual(predicate(before, path), predicate(after, path),
                                     (before["id"], path, predicate.__name__))

    def test_release_evidence_deferral_is_explicit_typed_and_release_scoped(self):
        for value in (None, 1, 0, "true", {}, []):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "requires_release_evidence"):
                self.load(manifest_entry(requires_release_evidence=value, profiles=["full", "release"]))
        with self.assertRaisesRegex(ValueError, "requires_release_evidence"):
            self.load(manifest_entry(requires_release_evidence=True, profiles=["full"]))
        self.assertTrue(self.load(manifest_entry(requires_release_evidence=True,
                                                profiles=["full", "release"]))[0]["requires_release_evidence"])
        self.assertFalse(self.load(manifest_entry(requires_release_evidence=False))[0]["requires_release_evidence"])

    def test_unit_suite_reserves_existing_capacity_with_a_bounded_suite_watchdog(self):
        unit = next(row for row in check_all.load_manifest() if row["id"] == "source-unit-tests")
        self.assertEqual(unit["scheduler_slots"], unit["child_capacity_max"])
        self.assertEqual(unit["child_capacity_max"], 4)
        self.assertEqual(unit["timeout_seconds"], 1200)
        self.assertEqual(unit["duration_hint_seconds"], 300)
        for jobs in (1, 2, 4, 8):
            observed = {}
            def runner(item, _baseline):
                observed[item["id"]] = item["_child_capacity"]
                return 0, "", "", [item["id"]]
            with self.subTest(jobs=jobs):
                check_all.execute_checks([unit], None, jobs, runner=runner)
                self.assertEqual(observed["source-unit-tests"], min(jobs, 4))

    def test_evidence_query_implementations_and_schemas_invalidate_unit_reuse(self):
        from source_check_reuse import check_input_fingerprint
        from source_state import SourceEntry
        check = next(item for item in check_all.load_manifest() if item["id"] == "source-unit-tests")
        paths = ["tools/analysis_evidence.py", "tools/analysis_strategy_contract.py", "tools/knowledge_context.py",
                 "tools/project_knowledge.py", "tools/repair_classification.py",
                 "tools/target_adapter_validation/analysis_strategies.py", "tools/publish_active_task.py",
                 "schemas/alatyr-problem-model.schema.json", "schemas/alatyr-project-knowledge-index.schema.json",
                 "tools/check_tool_complexity.py", "tools/framework_consistency/target_templates.py",
                 "tools/prepare_delegation_context.py", "tools/refresh_source_projections.py",
                 "tools/render_target_contract_compatibility.py", "tools/session_knowledge.py",
                 "tools/target_adapter_validation/debug_mode.py", "tools/target_adapter_validation/modules.py",
                 "tools/validate_target_adapter.py", "tools/source_architecture.py",
                 "tools/source_change_impact.py", "tools/task_phase_context.py",
                 "tools/yaml_support.py", "tools/test_input_state.py",
                 "tools/inspect_test_input_state.py", "tools/target_adapter_validation/local_paths.py"]
        snapshot = {path: SourceEntry(kind="file", mode=0o644, digest="a" * 64) for path in paths}
        original = check_input_fingerprint(check, snapshot)
        self.assertTrue(set(paths) <= {row["path"] for row in original["entries"]})
        for path in paths:
            changed = dict(snapshot, **{path: SourceEntry(kind="file", mode=0o644, digest="b" * 64)})
            with self.subTest(path=path):
                self.assertNotEqual(check_input_fingerprint(check, changed)["sha256"], original["sha256"])

    def load(self, entry: dict[str, object]) -> list[dict[str, object]]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(
                json.dumps(
                    {
                        "schema_version": 3,
                        "manifest_kind": "alatyr-source-checks",
                        "defaults": {
                            "profiles": ["full"],
                            "platforms": ["all"],
                            "write_scope": "none",
                            "depends_on": [],
                            "timeout_seconds": 30,
                            "resource_class": "standard",
                        },
                        "checks": [entry],
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(check_all, "MANIFEST", path):
                return check_all.load_manifest()

    def test_loads_complete_declarations(self) -> None:
        checks = self.load(manifest_entry())

        self.assertEqual(checks[0]["contract_inputs"], ["tools/check_manifest.json"])
        self.assertEqual(checks[0]["implementation_paths"], ["tools/check_all.py"])
        self.assertFalse(checks[0]["produces_run_artifacts"])
        self.assertEqual(checks[0]["artifact_dependencies"], [])

    def test_artifact_dependency_requires_a_declared_producer(self) -> None:
        producer = manifest_entry(
            id="producer",
            produces_run_artifacts=False,
        )
        consumer = manifest_entry(
            id="consumer",
            depends_on=["producer"],
            artifact_dependencies=["producer"],
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(
                json.dumps(
                    {
                        "schema_version": 3,
                        "manifest_kind": "alatyr-source-checks",
                        "defaults": {
                            "profiles": ["full"],
                            "platforms": ["all"],
                            "write_scope": "none",
                            "depends_on": [],
                            "timeout_seconds": 30,
                            "resource_class": "standard",
                        },
                        "checks": [producer, consumer],
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(check_all, "MANIFEST", path):
                with self.assertRaisesRegex(
                    ValueError, "do not declare produced run artifacts"
                ):
                    check_all.load_manifest()

    def test_implementation_glob_may_cover_the_command_script(self) -> None:
        item = manifest_entry(
            implementation_paths=["tools/**"],
            trigger_paths=["tools/check_manifest.json", "tools/**"],
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tools" / "check_all.py").write_text("pass\n", encoding="utf-8")
            path = root / "manifest.json"
            path.write_text(
                json.dumps(
                    {
                        "schema_version": 3,
                        "manifest_kind": "alatyr-source-checks",
                        "defaults": {
                            "profiles": ["full"],
                            "platforms": ["all"],
                            "write_scope": "none",
                            "depends_on": [],
                            "timeout_seconds": 30,
                            "resource_class": "standard",
                        },
                        "checks": [item],
                    }
                ),
                encoding="utf-8",
            )

            checks = load_source_check_manifest(path, root=root)

        self.assertEqual(checks[0]["implementation_paths"], ["tools/**"])

    def test_rejects_legacy_owned_paths(self) -> None:
        with self.assertRaisesRegex(ValueError, "owned_paths is obsolete"):
            self.load(manifest_entry(owned_paths=["tools/check_all.py"]))

    def test_rejects_trigger_omitting_a_declared_input(self) -> None:
        with self.assertRaisesRegex(ValueError, "trigger_paths must include"):
            self.load(manifest_entry(trigger_paths=["tools/check_all.py"]))

    def test_derived_triggers_preserve_explicit_routes_and_extras(self) -> None:
        explicit = manifest_entry()
        derived = {**explicit, "derive_trigger_paths": True, "trigger_paths": ["docs/extra.md"]}
        old, new = self.load(explicit)[0], self.load(derived)[0]
        self.assertEqual(set(new["trigger_paths"]), set(old["trigger_paths"]) | {"docs/extra.md"})
        for value in (None, 1, "true", [], {}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "must be Boolean"):
                self.load({**explicit, "derive_trigger_paths": value})
        with self.assertRaises(ValueError):
            self.load({**explicit, "derive_trigger_paths": True, "trigger_paths": {}})

    def test_rejects_unsafe_input_declaration(self) -> None:
        with self.assertRaisesRegex(ValueError, "contract_inputs is invalid"):
            self.load(manifest_entry(contract_inputs=["../outside"]))

    def test_rejects_contract_implementation_overlap(self) -> None:
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.load(
                manifest_entry(
                    contract_inputs=["tools/check_all.py"],
                    trigger_paths=["tools/check_all.py"],
                )
            )

    def test_detects_direct_local_tool_imports(self) -> None:
        dependencies = direct_local_tool_dependencies("tools/check_check_manifest.py")

        self.assertEqual(
            dependencies,
            {
                "tools/evidence_contract.py",
                "tools/source_check_manifest.py",
            },
        )

    def test_declaration_matching_uses_source_path_index(self) -> None:
        index = SourcePathIndex.from_paths(
            [
                "framework/context-router.md",
                "framework/catalog/core/context-index.json",
                "tools/check_all.py",
            ]
        )

        self.assertTrue(declaration_matches_source("framework", index))
        self.assertTrue(declaration_matches_source("framework/**", index))
        self.assertTrue(
            declaration_matches_source("framework/catalog/**", index)
        )
        self.assertTrue(declaration_matches_source("tools/check_all.py", index))
        self.assertFalse(declaration_matches_source("docs/**", index))
        self.assertFalse(declaration_matches_source("tools/missing.py", index))

    def test_live_manifest_routes_every_evidence_contract_path(self) -> None:
        checks = check_all.load_manifest()

        self.assertEqual(evidence_contract_routing_failures(checks), [])

    def test_live_manifest_runs_evidence_status_in_local_profiles(self) -> None:
        checks = check_all.load_manifest()

        self.assertEqual(evidence_contract_profile_failures(checks), [])
        evidence = next(check for check in checks if check["id"] == "evidence-status")
        self.assertIn("quick", evidence["profiles"])
        self.assertIn("fast", evidence["profiles"])

    def test_evidence_status_profile_check_rejects_remote_only_execution(self) -> None:
        failures = evidence_contract_profile_failures(
            [manifest_entry(id="evidence-status", profiles=["full", "release"])]
        )
        self.assertEqual(
            failures,
            ["evidence-status must run in local profiles: fast, quick"],
        )
        self.assertEqual(
            evidence_contract_profile_failures(
                [manifest_entry(id="evidence-status", profiles=["quick", "fast", "full"])]
            ),
            [],
        )

    def test_tool_command_scripts_require_source_check_routes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            command_manifest = Path(directory) / "tools" / "tool_commands.json"
            command_manifest.parent.mkdir()
            command_manifest.write_text(
                json.dumps(
                    {
                        "commands": [
                            {
                                "name": "example",
                                "script": "unrouted_tool.py",
                                "purpose": "fixture",
                                "write_scope": "none",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with patch(
                "check_check_manifest.ROOT",
                Path(directory),
            ):
                failures = tool_command_routing_failures(
                    [manifest_entry(implementation_paths=["tools/check_all.py"])]
                )

        self.assertEqual(
            failures,
            [
                "tool command script lacks implementation owner: tools/unrouted_tool.py",
                "tool command script lacks trigger route: tools/unrouted_tool.py",
            ],
        )


if __name__ == "__main__":
    unittest.main()
