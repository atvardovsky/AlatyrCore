from __future__ import annotations

import hashlib
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from context_catalog import CatalogItem, file_digest, word_count  # noqa: E402
from context_planning import ContextPlanRequest, ContextPlanningError, _select_synthetic, plan_target_context  # noqa: E402
from impact_graph import build_reverse_index, load_impact_graph  # noqa: E402


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        (json.dumps(value, indent=2, ensure_ascii=True, sort_keys=True) + "\n").encode(
            "utf-8"
        )
    )


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value.encode("utf-8"))


def catalog_entry(
    root: Path,
    item_id: str,
    relpath: str,
    *,
    semantic_refs: list[str] | None = None,
    owner_refs: list[str] | None = None,
    rule_ids: list[str] | None = None,
) -> dict[str, object]:
    path = root / relpath
    return {
        "id": item_id,
        "kind": "content",
        "path": relpath,
        "summary": item_id,
        "selectors": {
            "path_terms": sorted(set(Path(relpath).stem.replace("_", "-").split("-"))),
            "rule_ids": rule_ids or [],
        },
        "load_when": ["selected by an exact test signal"],
        "semantic_refs": semantic_refs or [],
        "owner_refs": owner_refs or [],
        "estimated_words": word_count(path),
        "content_digest": file_digest(path),
    }


def write_catalog(
    root: Path, contour: str, entries: list[dict[str, object]]
) -> None:
    write_json(
        root / "context-index.json",
        {
            "schema_version": 1,
            "index_kind": "alatyr-context-index",
            "index_id": f"{contour}.root",
            "contour": contour,
            "title": f"{contour.title()} context",
            "summary": f"{contour.title()} test context",
            "max_depth": 4,
            "entries": entries,
        },
    )


class TargetFixture:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.framework = root / ".ai/framework"
        self.project = root / ".ai/project"
        self.assistant = root / ".ai/assistant"

    def build(self) -> None:
        write_text(self.framework / "context.md", "bounded context policy\n")
        write_text(self.framework / "context-profiles.md", "canonical context owner\n")
        write_text(self.project / "billing.md", "billing adapter knowledge\n")
        write_text(self.project / "optional.md", "optional project guidance\n")
        write_text(self.project / "source-of-truth-registry.md", "billing facts registry\n")
        write_text(self.assistant / "flows/product-change.flow.md", "product change flow\n")
        write_text(self.root / "docs/billing.md", "SECRET-BILLING-OWNER accepted billing rule\n")
        write_text(self.root / "src/payment/retry.py", "SECRET-SOURCE retry = True\n")

        write_json(
            self.assistant / "context/profiles/code-local.json",
            {
                "schema_version": 1,
                "descriptor_kind": "target-context-profile",
                "profile": "code-local",
                "use_when": ["local code repair"],
                "operation_candidates": ["product-change"],
                "required_context": [
                    ".ai/framework/context.md",
                    ".ai/project/billing.md",
                ],
                "conditional_context": [
                    {
                        "path": ".ai/project/optional.md",
                        "when": "an optional project boundary is crossed",
                    }
                ],
                "expand_when": ["relationship changes"],
                "approval_gates": [],
                "validation": ["python -m unittest"],
                "final_evidence": ["validation"],
            },
        )
        write_json(
            self.assistant / "context/consistency-routing.json",
            {
                "schema_version": 1,
                "descriptor_kind": "target-consistency-routing",
                "required_context": [
                    ".ai/project/source-of-truth-registry.md",
                    ".ai/project/consistency-map.json",
                    ".ai/assistant/consistency-reverse-index.json",
                ],
                "lookup_order": ["changed paths", "accepted relationships"],
            },
        )
        write_json(
            self.assistant / "operation-catalog.json",
            {
                "schema_version": 1,
                "catalog_kind": "target-operation-catalog",
                "operations": [
                    {
                        "id": "product-change",
                        "title": "Product change",
                        "summary": "Change product behavior",
                        "use_when": ["product change"],
                        "context_profiles": ["code-local"],
                        "required_module": "core-profile",
                        "flow": ".ai/assistant/flows/product-change.flow.md",
                        "minimum_inputs": ["goal"],
                        "allowed_actions": ["read-only", "code-and-tests"],
                        "preview": "risk-gated",
                        "aliases": ["product change"],
                        "final_evidence": ["validation"],
                    }
                ],
            },
        )
        write_json(
            self.assistant / "operation-index.json",
            {
                "schema_version": 1,
                "index_kind": "target-operation-index",
                "catalog": ".ai/assistant/operation-catalog.json",
                "aliases": {"product change": "product-change"},
                "operations": {
                    "product-change": [
                        "core-profile",
                        ".ai/assistant/flows/product-change.flow.md",
                        "read-only",
                        "code-and-tests",
                    ]
                },
            },
        )
        write_json(
            self.assistant / "assistant-capabilities.json",
            {
                "schema_version": 3,
                "capability_kind": "target-assistant-capability-index",
                "default_surface": "generic",
                "surfaces": {
                    "generic": ".ai/assistant/assistant-capabilities/generic.json"
                },
            },
        )
        write_json(
            self.assistant / "assistant-capabilities/generic.json",
            {
                "schema_version": 4,
                "capability_kind": "target-assistant-surface-capabilities",
                "assistant_surface": "generic",
                "context_caching": {
                    "route": "unknown",
                    "stable_prefix_ordering": True,
                    "context_window_reduction": False,
                },
            },
        )
        self._write_semantics()
        self._write_graph()
        self._write_router()
        self.refresh_catalogs()

    def _write_semantics(self) -> None:
        term = {
            "id": "alatyr:bounded-context-expansion@1",
            "version": 1,
            "definition": "Load required owners and expand only for named boundaries.",
            "owner_rule_id": "ALATYR-CONTEXT-001",
            "canonical_owner": "context-profiles.md",
            "scope": "context routing",
            "non_meanings": ["omit required context"],
            "depends_on": [],
            "replaced_by": None,
        }
        write_json(
            self.framework / "semantics/core.json",
            {
                "schema_version": 1,
                "record_kind": "alatyr-semantic-codebook-shard",
                "shard_id": "core",
                "preload": True,
                "selectors": {"task_profiles": ["code-local"]},
                "terms": [term],
            },
        )
        write_json(
            self.framework / "semantics/index.json",
            {
                "schema_version": 1,
                "index_kind": "alatyr-semantic-codebook-index",
                "codebook_id": "test",
                "shards": [
                    {
                        "id": "core",
                        "path": "core.json",
                        "preload": True,
                        "selectors": {"task_profiles": ["code-local"]},
                        "term_ids": ["alatyr:bounded-context-expansion@1"],
                        "content_digest": file_digest(
                            self.framework / "semantics/core.json"
                        ),
                    }
                ],
            },
        )

    def _write_graph(self) -> None:
        write_json(
            self.project / "consistency/areas/billing.json",
            {
                "schema_version": 1,
                "shard_kind": "target-consistency-map-shard",
                "id": "billing",
                "project_area": "billing",
                "nodes": [
                    {
                        "id": "fact.payment-retry",
                        "fact_type": "business-rule",
                        "level": "fact",
                        "project_area": "billing",
                        "canonical_owner": "docs/billing.md",
                        "coverage_state": "isolated-verified",
                        "bindings": [
                            {
                                "id": "binding.payment-source",
                                "surface_kind": "code",
                                "path": "src/payment/**",
                                "selector_kind": "glob",
                                "selector": "whole-file",
                                "authority": "derived",
                                "context_ids": ["project.billing"],
                            }
                        ],
                        "relationships": [],
                    }
                ],
            },
        )
        write_json(
            self.project / "consistency-map.json",
            {
                "schema_version": 3,
                "map_kind": "target-consistency-map",
                "impact_policy": {"max_depth": 4, "max_nodes": 20},
                "node_shards": [
                    {
                        "id": "billing",
                        "path": ".ai/project/consistency/areas/billing.json",
                    }
                ],
                "reverse_index": ".ai/assistant/consistency-reverse-index.json",
            },
        )
        graph = load_impact_graph(self.root)
        write_json(
            self.assistant / "consistency-reverse-index.json",
            build_reverse_index(graph),
        )

    def _write_router(self) -> None:
        write_json(
            self.assistant / "context-router.json",
            {
                "schema_version": 10,
                "router_kind": "target-context-router",
                "context_budgets": {
                    "profile_default": {"max_files": 20, "max_total_words": 5000}
                },
                "recursive_context": {
                    "contour_indexes": {
                        "framework": ".ai/framework/context-index.json",
                        "project": ".ai/project/context-index.json",
                        "assistant": ".ai/assistant/context-index.json",
                    }
                },
                "semantic_codebook": {
                    "index": ".ai/framework/semantics/index.json",
                    "preload_terms": ["alatyr:bounded-context-expansion@1"],
                },
                "cache_aware_delivery": {
                    "provider_capability_index": ".ai/assistant/assistant-capabilities.json"
                },
                "profile_index": {
                    "code-local": {
                        "use_when": ["local code repair"],
                        "descriptor": ".ai/assistant/context/profiles/code-local.json",
                    }
                },
                "operation_routing": {
                    "index": ".ai/assistant/operation-index.json",
                    "catalog": ".ai/assistant/operation-catalog.json",
                },
                "consistency_routing": {
                    "descriptor": ".ai/assistant/context/consistency-routing.json"
                },
            },
        )

    def refresh_catalogs(self) -> None:
        term = ["alatyr:bounded-context-expansion@1"]
        write_catalog(
            self.framework,
            "framework",
            [
                catalog_entry(
                    self.framework,
                    "framework.context",
                    "context.md",
                    semantic_refs=term,
                    owner_refs=["ALATYR-CONTEXT-001"],
                ),
                catalog_entry(
                    self.framework,
                    "framework.context-owner",
                    "context-profiles.md",
                    semantic_refs=term,
                    rule_ids=["ALATYR-CONTEXT-001"],
                ),
            ],
        )
        write_catalog(
            self.project,
            "project",
            [
                catalog_entry(
                    self.project,
                    "project.billing",
                    "billing.md",
                    semantic_refs=term,
                    owner_refs=["ALATYR-CONTEXT-001"],
                ),
                catalog_entry(
                    self.project,
                    "project.registry",
                    "source-of-truth-registry.md",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.project,
                    "project.optional",
                    "optional.md",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.project,
                    "project.consistency-map",
                    "consistency-map.json",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.project,
                    "project.consistency-billing",
                    "consistency/areas/billing.json",
                    semantic_refs=term,
                ),
            ],
        )
        write_catalog(
            self.assistant,
            "assistant",
            [
                catalog_entry(
                    self.assistant,
                    "assistant.profile.code-local",
                    "context/profiles/code-local.json",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.assistant,
                    "assistant.consistency-routing",
                    "context/consistency-routing.json",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.assistant,
                    "assistant.flow.product-change",
                    "flows/product-change.flow.md",
                    semantic_refs=term,
                ),
                catalog_entry(
                    self.assistant,
                    "assistant.consistency-reverse-index",
                    "consistency-reverse-index.json",
                    semantic_refs=term,
                ),
            ],
        )


class SyntheticSelectionTests(unittest.TestCase):
    def item(self, **changes):
        return replace(CatalogItem(
            item_id="target.required.owner", kind="content", path="docs/owner.md", summary="owner",
            selectors={"tasks": ("local",)}, load_when=("required",),
            semantic_refs=("alatyr:first@1",), owner_refs=("ALATYR-FIRST-001",),
            estimated_words=3, estimated_characters=14, content_digest="sha256:" + "a" * 64,
        ), **changes)

    def test_same_path_merges_routes_and_obligations_under_the_selected_identity(self):
        first = self.item()
        second = self.item(item_id="target.knowledge.owner", selectors={"tasks": ("review",)},
                           load_when=("knowledge",), semantic_refs=("alatyr:second@1",), owner_refs=("ALATYR-SECOND-001",))
        for initial, incoming in ((first, second), (second, first)):
            selected, reasons = {}, {}
            _select_synthetic(initial, "profile-required-context", selected, reasons)
            merged = _select_synthetic(incoming, "selected-knowledge-canonical-owner", selected, reasons)
            with self.subTest(initial=initial.item_id):
                self.assertEqual(list(selected), [initial.item_id])
                self.assertEqual(merged.item_id, initial.item_id)
                self.assertEqual(set(merged.semantic_refs), {"alatyr:first@1", "alatyr:second@1"})
                self.assertEqual(set(merged.owner_refs), {"ALATYR-FIRST-001", "ALATYR-SECOND-001"})
                self.assertEqual(set(merged.load_when), {"required", "knowledge"})
                self.assertEqual(set(merged.selectors["tasks"]), {"local", "review"})
                self.assertEqual(reasons[merged.item_id], {"profile-required-context", "selected-knowledge-canonical-owner"})
                self.assertEqual(sum(item.estimated_words for item in selected.values()), 3)

    def test_colliding_path_bindings_and_id_reuse_fail_without_mutating_selection(self):
        original = self.item()
        for item_id in (original.item_id, "target.knowledge.owner"):
            for changes in ({"content_digest": "sha256:" + "b" * 64}, {"estimated_words": 4},
                            {"estimated_characters": 15}, {"kind": "index"}):
                selected, reasons = {original.item_id: original}, {original.item_id: {"required"}}
                with self.subTest(item_id=item_id, changes=changes), self.assertRaises(ContextPlanningError):
                    _select_synthetic(self.item(item_id=item_id, **changes), "knowledge", selected, reasons)
                self.assertEqual(selected, {original.item_id: original})
                self.assertEqual(reasons, {original.item_id: {"required"}})
        with self.assertRaisesRegex(ContextPlanningError, "ID collision"):
            _select_synthetic(self.item(path="docs/other.md"), "knowledge", {original.item_id: original}, {})


class ContextPlanningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.target = Path(self.directory.name) / "target"
        self.target.mkdir()
        self.fixture = TargetFixture(self.target)
        self.fixture.build()

    def request(self, **overrides: object) -> ContextPlanRequest:
        values: dict[str, object] = {
            "target": self.target,
            "profile": "code-local",
            "operation": "product change",
            "changed_paths": ("src/payment/retry.py",),
            "fact_ids": (),
        }
        values.update(overrides)
        return ContextPlanRequest(**values)  # type: ignore[arg-type]

    def test_ready_plan_is_deterministic_and_contains_no_file_contents(self) -> None:
        before = {
            path.relative_to(self.target).as_posix(): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in self.target.rglob("*")
            if path.is_file()
        }
        first = plan_target_context(self.request())
        second = plan_target_context(self.request())
        after = {
            path.relative_to(self.target).as_posix(): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in self.target.rglob("*")
            if path.is_file()
        }

        self.assertEqual(first, second)
        self.assertEqual(before, after)
        self.assertEqual(first["status"], "ready")
        self.assertEqual(
            first["context_packet"]["budget"]["character_budget_state"],
            "unavailable-legacy",
        )
        self.assertEqual(first["request"]["operation"], "product-change")
        self.assertEqual(
            first["impact"]["selected_node_ids"], ["fact.payment-retry"]
        )
        paths = {
            item["path"] for item in first["context_packet"]["selected_items"]
        }
        self.assertIn("docs/billing.md", paths)
        self.assertIn("src/payment/retry.py", paths)
        self.assertEqual(
            first["context_packet"]["routing"]["conditional_dependencies"],
            [
                {
                    "path": ".ai/project/optional.md",
                    "when": "an optional project boundary is crossed",
                    "status": "omitted",
                }
            ],
        )
        projection = dict(first["context_packet"])
        projection_digest = projection.pop("projection_digest")
        expected_projection_digest = "sha256:" + hashlib.sha256(
            json.dumps(
                projection,
                ensure_ascii=True,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()
        self.assertEqual(projection_digest, expected_projection_digest)
        self.assertRegex(
            first["context_packet"]["source_packet"]["content_bound_digest"],
            r"^sha256:[0-9a-f]{64}$",
        )
        rendered = json.dumps(first, sort_keys=True)
        self.assertNotIn("SECRET-BILLING-OWNER", rendered)
        self.assertNotIn("SECRET-SOURCE", rendered)
        self.assertNotIn("definition\"", rendered)

    def test_windows_style_changed_path_normalizes_deterministically(self) -> None:
        result = plan_target_context(
            self.request(changed_paths=(r"src\payment\retry.py",))
        )

        self.assertEqual(result["status"], "ready")
        self.assertEqual(
            result["request"]["changed_paths"], ["src/payment/retry.py"]
        )

    def test_unknown_path_blocks_instead_of_omitting_context(self) -> None:
        result = plan_target_context(
            self.request(changed_paths=("src/new/unmapped.py",))
        )

        self.assertEqual(result["status"], "blocked")
        self.assertTrue(result["upgrade_required"])
        self.assertEqual(result["errors"][0]["code"], "CHANGED_PATH_UNMAPPED")
        self.assertIsNone(result["context_packet"])

    def test_unknown_profile_and_operation_are_structured_invalid_requests(self) -> None:
        profile = plan_target_context(self.request(profile="missing"))
        operation = plan_target_context(self.request(operation="missing"))

        self.assertEqual(profile["status"], "invalid-request")
        self.assertEqual(profile["errors"][0]["code"], "UNKNOWN_CONTEXT_PROFILE")
        self.assertEqual(operation["status"], "invalid-request")
        self.assertEqual(operation["errors"][0]["code"], "UNKNOWN_OPERATION")

    def test_stale_catalog_returns_local_repair_not_upgrade(self) -> None:
        write_text(self.fixture.project / "billing.md", "changed without reindex\n")

        result = plan_target_context(self.request())

        self.assertEqual(result["status"], "unavailable")
        self.assertFalse(result["upgrade_required"])
        self.assertEqual(result["errors"][0]["code"], "CONTEXT_CATALOG_STALE")

    def test_unindexed_conditional_context_requires_adapter_repair(self) -> None:
        profile = self.fixture.assistant / "context/profiles/code-local.json"
        value = json.loads(profile.read_text(encoding="utf-8"))
        value["conditional_context"] = [
            {
                "path": ".ai/project/unindexed.md",
                "when": "an unindexed boundary is crossed",
            }
        ]
        write_json(profile, value)
        write_text(self.fixture.project / "unindexed.md", "unindexed guidance\n")
        self.fixture.refresh_catalogs()

        with patch("context_planning._verify_selected_content",
                   side_effect=AssertionError("unroutable dependency hydrated selected content")):
            result = plan_target_context(self.request())

        self.assertEqual(result["status"], "unavailable")
        self.assertTrue(result["upgrade_required"])
        self.assertEqual(
            result["errors"][0]["code"], "CONDITIONAL_CONTEXT_UNINDEXED"
        )

    def test_assessment_catalog_phase_checks_installed_upgrade_descriptor_routes(self) -> None:
        from target_adapter_validation.context_catalogs import validate_context_catalog_contract
        from target_adapter_validation.harness_scenarios.common import validator

        router_path = self.fixture.assistant / "context-router.json"
        router = json.loads(router_path.read_bytes())
        profile_path = self.fixture.assistant / "context/profiles/code-local.json"
        descriptor = json.loads(profile_path.read_bytes())
        router["profile_index"]["framework-upgrade"] = router["profile_index"]["code-local"]
        write_json(router_path, router)
        for path, should_fail in ((".ai/project/unindexed-tool.sh", True),
                                  (".ai/project/billing.md", False)):
            with self.subTest(path=path):
                descriptor["conditional_context"] = [{"path": path, "when": "repair uses the checker"}]
                write_json(profile_path, descriptor)
                self.fixture.refresh_catalogs()
                sink = validator(self.fixture.root)
                validate_context_catalog_contract(sink, None)
                errors = [item for item in sink.findings if item.code == "CONDITIONAL_CONTEXT_UNINDEXED"]
                self.assertEqual(bool(errors), should_fail)
                if should_fail:
                    self.assertEqual((errors[0].level, errors[0].path), ("error", path))

    def test_selected_profile_placeholder_returns_upgrade_evidence(self) -> None:
        profile = self.fixture.assistant / "context/profiles/code-local.json"
        value = json.loads(profile.read_text(encoding="utf-8"))
        value["validation"] = ["{TARGET_VALIDATION}"]
        write_json(profile, value)

        result = plan_target_context(self.request())

        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(
            result["errors"][0]["code"], "ADAPTER_PLACEHOLDERS_UNRESOLVED"
        )

    def test_budget_overflow_blocks_without_truncating_required_context(self) -> None:
        result = plan_target_context(self.request(max_words=1))

        self.assertEqual(result["status"], "blocked")
        self.assertEqual(
            result["errors"][0]["code"], "CONTEXT_WORD_BUDGET_EXCEEDED"
        )
        self.assertIsNone(result["context_packet"])

    def test_current_schema_planner_enforces_character_budget(self) -> None:
        router_path = self.fixture.assistant / "context-router.json"
        router = json.loads(router_path.read_text(encoding="utf-8"))
        for schema_version in (12, 13):
            with self.subTest(schema_version=schema_version):
                router["schema_version"] = schema_version
                router["context_budgets"]["profile_default"][
                    "max_total_characters"
                ] = 100000
                write_json(router_path, router)

                ready = plan_target_context(self.request())

                self.assertEqual(ready["status"], "ready")
                self.assertEqual(
                    ready["context_packet"]["budget"]["character_budget_state"],
                    "enforced",
                )
                self.assertGreater(
                    ready["context_packet"]["budget"]["total_characters"], 0
                )

                router["context_budgets"]["profile_default"][
                    "max_total_characters"
                ] = 1
                write_json(router_path, router)
                blocked = plan_target_context(self.request())

                self.assertEqual(blocked["status"], "blocked")
                self.assertEqual(
                    blocked["errors"][0]["code"],
                    "CONTEXT_CHARACTER_BUDGET_EXCEEDED",
                )

    def test_profile_can_bind_declared_target_source_outside_support_catalogs(self) -> None:
        profile_path = self.fixture.assistant / "context/profiles/code-local.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        profile["required_context"].append("docs/billing.md")
        write_json(profile_path, profile)
        self.fixture.refresh_catalogs()

        result = plan_target_context(self.request(changed_paths=()))

        self.assertEqual(result["status"], "ready")
        selected = {
            item["path"]: item for item in result["context_packet"]["selected_items"]
        }
        self.assertIn("docs/billing.md", selected)
        self.assertRegex(selected["docs/billing.md"]["content_digest"], r"^sha256:")

    def test_repeated_impact_owners_keep_references_to_the_canonical_selection(self) -> None:
        profile_path = self.fixture.assistant / "context/profiles/code-local.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        profile["required_context"].append("docs/billing.md")
        write_json(profile_path, profile)
        graph_path = self.fixture.project / "consistency/areas/billing.json"
        document = json.loads(graph_path.read_text(encoding="utf-8"))
        second = copy.deepcopy(document["nodes"][0])
        second["id"] = "fact.payment-expiry"
        second["bindings"][0]["id"] = "binding.payment-expiry"
        document["nodes"].append(second)
        write_json(graph_path, document)
        graph = load_impact_graph(self.target)
        write_json(self.fixture.assistant / "consistency-reverse-index.json", build_reverse_index(graph))
        self.fixture.refresh_catalogs()
        result = plan_target_context(self.request(changed_paths=("docs/billing.md",),
                                                 fact_ids=("fact.payment-retry", "fact.payment-expiry")))
        self.assertEqual(result["status"], "ready", result)
        selected = result["context_packet"]["selected_items"]
        self.assertEqual(len(selected), len({item["path"] for item in selected}))
        owner = next(item for item in selected if item["path"] == "docs/billing.md")
        self.assertEqual(set(owner["reason"]), {"profile-required-context", "explicit-changed-path",
                         "canonical-owner:fact.payment-retry", "canonical-owner:fact.payment-expiry"})
        self.assertEqual({row["context_id"] for row in result["impact"]["canonical_owners"]}, {owner["id"]})
        self.assertEqual(result["task_contract"]["canonical_owners"], result["impact"]["canonical_owners"])

    def test_missing_optional_capability_index_records_unavailable_cache_state(self) -> None:
        router_path = self.fixture.assistant / "context-router.json"
        router = json.loads(router_path.read_text(encoding="utf-8"))
        router.pop("cache_aware_delivery")
        write_json(router_path, router)

        result = plan_target_context(self.request(changed_paths=()))

        self.assertEqual(result["status"], "ready")
        self.assertEqual(
            result["context_packet"]["cache_delivery"]["capability_evidence_state"],
            "unavailable",
        )
        self.assertIsNone(
            result["context_packet"]["cache_delivery"]["capability_record"]
        )
        self.assertEqual(
            result["routing_sources"]["assistant_capability"]["state"],
            "unavailable",
        )

    def test_stale_reverse_index_is_rejected(self) -> None:
        reverse_path = self.fixture.assistant / "consistency-reverse-index.json"
        reverse = json.loads(reverse_path.read_text(encoding="utf-8"))
        reverse["exact_paths"] = {"unexpected.py": ["fact.payment-retry"]}
        write_json(reverse_path, reverse)
        self.fixture.refresh_catalogs()

        result = plan_target_context(self.request())

        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(
            result["errors"][0]["code"], "CONSISTENCY_REVERSE_INDEX_STALE"
        )

    def test_incomplete_adapter_is_unavailable_and_unchanged(self) -> None:
        empty = Path(self.directory.name) / "empty"
        empty.mkdir()
        before = list(empty.iterdir())

        result = plan_target_context(
            ContextPlanRequest(empty, "code-local", "product-change")
        )

        self.assertEqual(result["status"], "unavailable")
        self.assertTrue(result["upgrade_required"])
        self.assertEqual(before, list(empty.iterdir()))

    def test_cli_writes_only_outside_target_and_rejects_target_output(self) -> None:
        command = [
            sys.executable,
            str(ROOT / "tools/alatyr.py"),
            "context-plan",
            "--target",
            str(self.target),
            "--profile",
            "code-local",
            "--operation",
            "product-change",
            "--changed-path",
            "src/payment/retry.py",
        ]
        output = Path(self.directory.name) / "plan.json"
        success = subprocess.run(
            [*command, "--compact", "--output", str(output)],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        blocked_path = self.target / "plan.json"
        blocked = subprocess.run(
            [*command, "--output", str(blocked_path)],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(success.returncode, 0, success.stderr)
        full = json.loads(output.read_bytes())
        compact = json.loads(success.stdout)
        self.assertEqual(full["status"], "ready")
        self.assertFalse(compact["executable_packet"])
        self.assertFalse(compact["authorization_granted"])
        self.assertEqual(compact["source_report"]["sha256"], "sha256:" + hashlib.sha256(output.read_bytes()).hexdigest())
        self.assertEqual(compact["obligation_preview"], full["context_packet"].get("required_obligations", {}))
        self.assertEqual(blocked.returncode, 2)
        self.assertFalse(blocked_path.exists())
        self.assertEqual(json.loads(blocked.stdout)["errors"][0]["code"], "OUTPUT_INSIDE_TARGET")

    def test_compact_plan_discloses_omitted_mandatory_obligations(self):
        from context_plan_view import compact_plan_view

        plan = plan_target_context(self.request())
        ids = [f"RULE-{index}" for index in range(19)]
        plan["context_packet"]["required_obligations"] = {"owner_rule_ids": ids}
        compact = compact_plan_view(plan)
        self.assertEqual(compact["obligation_preview"]["owner_rule_ids"], ids[:16])
        self.assertEqual(compact["omitted_obligation_count"], 3)
        self.assertFalse(compact["executable_packet"])

    def test_absolute_and_parent_paths_are_rejected_cross_platform(self) -> None:
        for changed_path in ["../outside.py", r"C:\outside.py", "/outside.py"]:
            with self.subTest(changed_path=changed_path):
                result = plan_target_context(
                    self.request(changed_paths=(changed_path,))
                )
                self.assertEqual(result["status"], "invalid-request")
                self.assertEqual(
                    result["errors"][0]["code"], "INVALID_RELATIVE_PATH"
                )


if __name__ == "__main__":
    unittest.main()
