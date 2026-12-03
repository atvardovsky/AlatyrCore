"""Validate recursive context catalogs and semantic terms in an adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from context_catalog import (
    ContextCatalogError,
    PACKET_SCHEMA_VERSION,
    codebook_schema_version,
    load_codebook,
    validate_context_catalog,
)
from target_validation_support import is_target_relative_path


CATALOG_ROOTS = {
    "framework": ".ai/framework/context-index.json",
    "project": ".ai/project/context-index.json",
    "assistant": ".ai/assistant/context-index.json",
}
CODEBOOK = ".ai/framework/semantics/index.json"
PACKET_TEMPLATE = ".ai/assistant/templates/context-packet.json"
DERIVED_ROUTING_REFERENCES = {
    ".ai/assistant/bootstrap-index.json",
    ".ai/assistant/bootstrap-integrity.json",
    ".ai/support-state.json",
}


class FindingSink(Protocol):
    target: Path

    def target_path(self, relpath: str) -> Path: ...
    def is_target_file(self, path: str | Path) -> bool: ...
    def load_json_object(
        self, path: Path, code_prefix: str
    ) -> dict[str, Any] | None: ...
    def error(self, code: str, message: str, path: str | None = None) -> None: ...
    def info(self, code: str, message: str, path: str | None = None) -> None: ...


def _target_references(value: Any) -> set[str]:
    references: set[str] = set()
    if isinstance(value, dict):
        for nested in value.values():
            references.update(_target_references(nested))
    elif isinstance(value, list):
        for nested in value:
            references.update(_target_references(nested))
    elif isinstance(value, str) and value.startswith(".ai/"):
        references.add(value)
    return references


def _validate_upgrade_routes(sink: FindingSink, router: dict, indexed_paths: set[str]) -> None:
    profiles = router.get("profile_index")
    if not isinstance(profiles, dict) or "framework-upgrade" not in profiles:
        return
    entry = profiles["framework-upgrade"]
    path = entry.get("descriptor") if isinstance(entry, dict) else None
    # Invalid profile descriptors are already reported by the router phase.
    if not isinstance(path, str) or not is_target_relative_path(path):
        return
    descriptor = sink.load_json_object(sink.target_path(path), "CONTEXT_PROFILE_DESCRIPTOR")
    if descriptor is None:
        return
    from context_planning import ContextPlanningError, conditional_context_routes

    try:
        conditional_context_routes(descriptor, indexed_paths, path)
    except ContextPlanningError as exc:
        if exc.code == "CONDITIONAL_CONTEXT_UNINDEXED":
            sink.error("CONDITIONAL_CONTEXT_UNINDEXED", str(exc), exc.details["path"])
        else:
            sink.error("CONTEXT_PROFILE_CONDITIONAL_INVALID", str(exc), path)


def _validate_packet_obligations(
    sink: FindingSink, packet: dict[str, Any]
) -> None:
    obligations = packet.get("required_obligations")
    fields = ["semantic_term_ids", "owner_rule_ids"]
    if (
        not isinstance(obligations, dict)
        or set(obligations) != set(fields)
        or not all(
            isinstance(obligations.get(field), list)
            and all(isinstance(value, str) and value for value in obligations[field])
            for field in fields
        )
    ):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet semantic and owner obligations are incomplete",
            PACKET_TEMPLATE,
        )


def _validate_semantic_preload(
    sink: FindingSink,
    router: dict[str, Any],
    terms: dict[str, dict[str, Any]],
) -> None:
    semantic = router.get("semantic_codebook")
    preload = semantic.get("preload_terms") if isinstance(semantic, dict) else None
    preload = preload if isinstance(preload, list) else []
    bootstrap = sink.load_json_object(
        sink.target_path(".ai/assistant/bootstrap-index.json"),
        "CONTEXT_CATALOG_BOOTSTRAP",
    )
    embedded = (
        bootstrap.get("semantic_preload", {}).get("terms", [])
        if isinstance(bootstrap, dict)
        else []
    )
    embedded_ids = [term.get("id") for term in embedded if isinstance(term, dict)]
    if embedded_ids != preload:
        sink.error(
            "CONTEXT_SEMANTIC_PRELOAD_DRIFT",
            "bootstrap semantic preload differs from the router term order",
            ".ai/assistant/bootstrap-index.json",
        )
    for embedded_term in embedded:
        if not isinstance(embedded_term, dict):
            continue
        term_id = embedded_term.get("id")
        expected = terms.get(term_id)
        if expected is None or any(
            embedded_term.get(field) != expected.get(field)
            for field in ["version", "definition"]
        ):
            sink.error(
                "CONTEXT_SEMANTIC_PRELOAD_DRIFT",
                f"bootstrap semantic term differs from installed codebook: {term_id}",
                ".ai/assistant/bootstrap-index.json",
            )


def _validate_context_packet_template(sink: FindingSink) -> None:
    packet = sink.load_json_object(
        sink.target_path(PACKET_TEMPLATE), "CONTEXT_PACKET_TEMPLATE"
    )
    if packet is None:
        return
    required_packet_fields = {
        "schema_version",
        "packet_kind",
        "cache_delivery",
        "profile",
        "operation",
        "task_classification",
        "selected_items",
        "routing",
        "semantic_terms",
        "required_obligations",
        "budget",
        "receipt",
        "cost_claim",
        "limitations",
        "packet_digest",
    }
    if (
        set(packet) != required_packet_fields
        or packet.get("schema_version") != PACKET_SCHEMA_VERSION
        or packet.get("packet_kind") != "alatyr-context-packet"
    ):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template has an unsupported contract",
            PACKET_TEMPLATE,
        )
    _validate_packet_obligations(sink, packet)
    _validate_packet_budget(sink, packet.get("budget"))
    _validate_packet_routing(sink, packet.get("routing"))
    _validate_packet_cache_delivery(sink, packet.get("cache_delivery"))
    _validate_packet_receipt(sink, packet.get("receipt"))

    cost_claim = packet.get("cost_claim")
    if not isinstance(cost_claim, dict):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template must include cost claim classification",
            PACKET_TEMPLATE,
        )
    else:
        if cost_claim.get("exact_billing_claim") is not False:
            sink.error(
                "CONTEXT_PACKET_TEMPLATE_INVALID",
                "context packet exact_billing_claim must default false",
                PACKET_TEMPLATE,
            )
        if cost_claim.get("exact_context_delivery_claim") is not False:
            sink.error(
                "CONTEXT_PACKET_TEMPLATE_INVALID",
                "context packet exact_context_delivery_claim must default false",
                PACKET_TEMPLATE,
            )
    limitations = packet.get("limitations")
    if not isinstance(limitations, list) or not all(
        isinstance(item, str) and item for item in limitations
    ):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template must state context/cost limitations",
            PACKET_TEMPLATE,
        )


def _validate_packet_budget(sink: FindingSink, budget: Any) -> None:
    required_fields = {
        "max_words",
        "max_characters",
        "character_budget_state",
        "selected_content_words",
        "selected_content_characters",
        "semantic_definition_words",
        "semantic_definition_characters",
        "total_words",
        "total_characters",
    }
    if (
        not isinstance(budget, dict)
        or set(budget) != required_fields
        or budget.get("character_budget_state") != "enforced"
    ):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet budget must carry enforced word and character evidence",
            PACKET_TEMPLATE,
        )


def _validate_packet_routing(sink: FindingSink, routing: Any) -> None:
    if not isinstance(routing, dict) or set(routing) != {
        "selection_basis",
        "omitted_item_ids",
        "conditional_dependencies",
        "expansion_triggers",
        "unresolved_selector_behavior",
    }:
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet routing evidence is incomplete",
            PACKET_TEMPLATE,
        )
    elif not isinstance(routing.get("conditional_dependencies"), list):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet conditional dependency evidence is incomplete",
            PACKET_TEMPLATE,
        )
    elif "canonical owner" not in str(routing.get("unresolved_selector_behavior")):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "unresolved selectors must fall back to the canonical owner",
            PACKET_TEMPLATE,
        )


def _validate_packet_cache_delivery(sink: FindingSink, cache_delivery: Any) -> None:
    if not isinstance(cache_delivery, dict):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template must include cache delivery evidence",
            PACKET_TEMPLATE,
        )
        return
    required_fields = {
        "schema_version",
        "assistant_surface",
        "capability_evidence_state",
        "capability_record",
        "route",
        "provider",
        "model",
        "provider_cache_mode",
        "client_control_exposure",
        "client_telemetry_exposure",
        "stable_prefix_sections",
        "dynamic_tail_sections",
        "stable_prefix_digest",
        "dynamic_tail_digest",
        "cache_hit_required",
        "context_window_reduction",
        "fallback",
    }
    if set(cache_delivery) != required_fields:
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet cache delivery fields are incomplete",
            PACKET_TEMPLATE,
        )
    if cache_delivery.get("capability_evidence_state") != "available":
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template must bind an available assistant capability record",
            PACKET_TEMPLATE,
        )
    if cache_delivery.get("cache_hit_required") is not False:
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet must not require a provider cache hit",
            PACKET_TEMPLATE,
        )
    if cache_delivery.get("context_window_reduction") is not False:
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet must not claim context-window reduction",
            PACKET_TEMPLATE,
        )
    if cache_delivery.get("fallback") != "bounded-context-routing":
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet must preserve bounded context routing fallback",
            PACKET_TEMPLATE,
        )


def _validate_packet_receipt(sink: FindingSink, receipt: Any) -> None:
    if not isinstance(receipt, dict):
        sink.error(
            "CONTEXT_PACKET_TEMPLATE_INVALID",
            "context packet template must include context receipt evidence",
            PACKET_TEMPLATE,
        )
        return
    for field in [
        "receipt_kind",
        "measurement_state",
        "planned",
        "resolved",
        "observed",
        "semantic_guidance",
        "task_classification",
    ]:
        if field not in receipt:
            sink.error(
                "CONTEXT_PACKET_TEMPLATE_INVALID",
                f"context packet receipt missing {field}",
                PACKET_TEMPLATE,
            )
    for layer in ["planned", "resolved"]:
        evidence = receipt.get(layer)
        if not isinstance(evidence, dict) or not all(
            field in evidence
            for field in ["approximate_words", "approximate_characters"]
        ):
            sink.error(
                "CONTEXT_PACKET_TEMPLATE_INVALID",
                f"context packet receipt {layer} evidence needs word and character estimates",
                PACKET_TEMPLATE,
            )


def validate_context_catalog_contract(sink: FindingSink, manifest: Any) -> None:
    resolutions = {}
    failed_contours: set[str] = set()
    indexed_paths: set[str] = set()
    semantic_refs: set[str] = set()
    for contour, relpath in CATALOG_ROOTS.items():
        root = sink.target_path(f".ai/{contour}")
        index = sink.target_path(relpath)
        if not sink.is_target_file(index):
            failed_contours.add(contour)
            sink.error(
                "CONTEXT_CATALOG_MISSING",
                f"{contour} recursive context index is missing",
                relpath,
            )
            continue
        try:
            resolution = validate_context_catalog(index, catalog_root=root)
        except (OSError, UnicodeError, ContextCatalogError) as exc:
            failed_contours.add(contour)
            sink.error(
                "CONTEXT_CATALOG_INVALID",
                f"{contour} recursive context index is invalid: {exc}",
                relpath,
            )
            continue
        resolutions[contour] = resolution
        indexed_paths.update(f".ai/{contour}/{item.path}" for item in resolution.items)
        semantic_refs.update(
            term_id for item in resolution.items for term_id in item.semantic_refs
        )

    router_path = sink.target_path(".ai/assistant/context-router.json")
    router = sink.load_json_object(router_path, "CONTEXT_CATALOG_ROUTER")
    if router is None:
        return
    recursive = router.get("recursive_context")
    if not isinstance(recursive, dict):
        sink.error(
            "CONTEXT_CATALOG_ROUTER",
            "context router must define recursive_context",
            ".ai/assistant/context-router.json",
        )
    else:
        indexes = recursive.get("contour_indexes")
        if not isinstance(indexes, dict) or indexes != CATALOG_ROOTS:
            sink.error(
                "CONTEXT_CATALOG_ROUTER",
                "router contour indexes differ from the installed catalog roots",
                ".ai/assistant/context-router.json",
            )

    references = _target_references(router)
    if manifest is not None:
        references.update(
            scalar.value
            for scalar in manifest.scalars.values()
            if isinstance(scalar.value, str) and scalar.value.startswith(".ai/")
        )
    for relpath in sorted(references):
        if (
            relpath.endswith("/context-index.json")
            or relpath == CODEBOOK
            or relpath in DERIVED_ROUTING_REFERENCES
        ):
            continue
        contour = next(
            (
                candidate
                for candidate in CATALOG_ROOTS
                if relpath.startswith(f".ai/{candidate}/")
            ),
            None,
        )
        if contour in failed_contours:
            continue
        path = sink.target_path(relpath)
        if sink.is_target_file(path) and relpath not in indexed_paths:
            sink.error(
                "CONTEXT_CATALOG_REFERENCE_UNINDEXED",
                f"live adapter reference is absent from recursive indexes: {relpath}",
                relpath,
            )

    if failed_contours:
        sink.info(
            "CONTEXT_CATALOG_COVERAGE_DEFERRED",
            "reference coverage was deferred for invalid contours: "
            + ", ".join(sorted(failed_contours)),
        )
    else:
        _validate_upgrade_routes(sink, router, indexed_paths)

    codebook_path = sink.target_path(CODEBOOK)
    try:
        semantic_index = sink.load_json_object(codebook_path, "CONTEXT_SEMANTIC_CODEBOOK")
        semantic_schema = codebook_schema_version(semantic_index)
        semantic = router.get("semantic_codebook")
        bootstrap = sink.load_json_object(sink.target_path(".ai/assistant/bootstrap-index.json"), "CONTEXT_CATALOG_BOOTSTRAP")
        embedded = bootstrap.get("semantic_preload") if isinstance(bootstrap, dict) else None
        declarations = [
            ("router", semantic.get("schema_version") if isinstance(semantic, dict) else None),
            ("bootstrap", embedded.get("codebook_schema_version") if isinstance(embedded, dict) else None),
        ]
        if manifest is not None:
            scalar = manifest.scalars.get(("context_routing", "semantic_codebook_schema_version"))
            declarations.append(("manifest", scalar.value if scalar else None))
        for label, declared in declarations:
            matches = declared == str(semantic_schema) if label == "manifest" else type(declared) is int and declared == semantic_schema
            if not matches:
                sink.error("CONTEXT_SEMANTIC_SCHEMA_DRIFT", f"{label} codebook schema {declared!r} differs from installed index {semantic_schema}", CODEBOOK)
        terms = load_codebook(
            codebook_path,
            root=codebook_path.parent,
            required_terms=semantic_refs,
        )
    except (OSError, UnicodeError, ContextCatalogError) as exc:
        sink.error(
            "CONTEXT_SEMANTIC_CODEBOOK_INVALID",
            f"installed semantic codebook is invalid: {exc}",
            CODEBOOK,
        )
        terms = {}
    for term_id, term in terms.items():
        owner = term.get("canonical_owner")
        owner_path = (
            sink.target_path(f".ai/framework/{owner}")
            if isinstance(owner, str)
            else None
        )
        if owner_path is None or not sink.is_target_file(owner_path):
            sink.error(
                "CONTEXT_SEMANTIC_OWNER_MISSING",
                f"semantic term {term_id} has no installed canonical owner",
                CODEBOOK,
            )

    _validate_semantic_preload(sink, router, terms)

    _validate_context_packet_template(sink)

    if len(resolutions) == len(CATALOG_ROOTS) and terms:
        sink.info(
            "CONTEXT_CATALOG_CURRENT",
            "recursive context catalogs, semantic references, and bootstrap preload are structurally current",
        )
    sink.info(
        "CONTEXT_CATALOG_EVIDENCE_LIMIT",
        "catalog and codebook checks prove structure and identity, not model comprehension or semantic correctness",
    )
