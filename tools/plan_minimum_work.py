#!/usr/bin/env python3
"""Plan the smallest quality-preserving AlatyrCore source work route."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from path_spec import PathDialect, matches_any
from source_context_selection import (
    BOOTSTRAP, SOURCE_CONTEXT_BUDGET_FIELDS, bootstrap_outputs, compact_plan,
    contained_source_path, evaluate_source_budget, inspect_source_outputs,
    project_file, read_source_bytes, read_source_object, workflow_route,
)

from check_all import (
    DEFAULT_JOBS,
    SelectionResult,
    build_run_identity,
    default_changed_from,
    effective_baseline,
    environment_report,
    load_manifest,
    resolve_changed_from,
    resolve_job_count,
    resolved_command,
    select_check_plan,
    selection_report,
    source_identity,
)
from source_check_reuse import SourceSnapshotIndex, check_input_fingerprint, load_reuse_report, reuse_decisions
from source_check_manifest import configure_import_cache, flush_import_cache
from source_state import source_snapshot
from source_worker_contract import (
    load_source_worker_policy,
    make_builtin_packet,
    validate_decision_evidence,
    validate_runtime_capability,
    validate_worker_packet,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROUTER = ROOT / "tools" / "source_context_router.json"
SOURCE_WORKER_POLICY = ROOT / "tools" / "source_worker_policy.json"
RUNTIME_CAPABILITY_STATES = ["unknown", "available", "unavailable"]
DELEGATION_DECISIONS = ["kept-local"]
SOURCE_CONDITIONAL_RESOLVERS = {
    "exact-path",
    "indexed-query",
    "path-pattern",
    "selector-paths",
}
SOURCE_CONDITIONAL_REQUIRED_FIELDS = {
    "id",
    "resolver",
    "path_or_registry_query",
    "when",
}
_INDEXED_QUERY = re.compile(
    r"^(?P<path>[^#]+)#selector=(?P<selector>[a-z][a-z0-9_]*)$"
)
_SELECTOR_NAME = re.compile(r"^[a-z][a-z0-9_]*$")


def _load_source_router() -> dict[str, Any]:
    router = read_source_object(ROOT, SOURCE_ROUTER.relative_to(ROOT).as_posix())
    if not isinstance(router, dict) or not isinstance(router.get("profiles"), dict):
        raise ValueError("source context router must define profiles")
    return router


def _load_source_worker_policy() -> dict[str, Any]:
    return load_source_worker_policy(SOURCE_WORKER_POLICY, root=ROOT)


def _unique_strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return list(
        dict.fromkeys(item for item in value if isinstance(item, str) and item)
    )


def measure_source_context(paths: list[str], *, root: Path = ROOT,
                           projections: dict[str, str] | None = None) -> dict[str, Any]:
    planned_paths = list(dict.fromkeys(paths))
    resolved_paths: list[str] = []
    unresolved_paths: list[str] = []
    words = 0
    characters = 0
    for relpath in planned_paths:
        try:
            path = contained_source_path(root, relpath)
        except ValueError:
            unresolved_paths.append(relpath)
            continue
        if not path.is_file():
            unresolved_paths.append(relpath)
            continue
        try:
            text = projections[relpath] if projections and relpath in projections else path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unresolved_paths.append(relpath)
            continue
        resolved_paths.append(relpath)
        words += len(re.findall(r"\S+", text))
        characters += len(text)
    return {
        "planned_files": len(planned_paths),
        "resolved_files": len(resolved_paths),
        "resolved_words": words,
        "resolved_characters": characters,
        "resolved_paths": resolved_paths,
        "unresolved_paths": unresolved_paths,
    }


def parse_source_indexed_query(value: str) -> tuple[str, str] | None:
    match = _INDEXED_QUERY.fullmatch(value)
    if match is None:
        return None
    return match.group("path"), match.group("selector")


def _canonical_owner_paths(
    owner_rule_id: str,
    selector_values: list[str],
    *,
    root: Path,
) -> tuple[list[str], list[str]]:
    rule_ids = selector_values if owner_rule_id.startswith("$") else [owner_rule_id]
    try:
        registry = read_source_object(root, "framework/rule-registry.json")
    except (OSError, UnicodeError, ValueError, RecursionError):
        return [], rule_ids
    rules = registry.get("rules") if isinstance(registry, dict) else None
    if not isinstance(rules, list):
        return [], rule_ids
    if any(not isinstance(rule, dict) for rule in rules):
        return [], rule_ids
    identities = [rule.get("id") for rule in rules]
    if any(not isinstance(value, str) for value in identities) or len(set(identities)) != len(identities):
        return [], rule_ids
    owners = {
        rule.get("id"): rule.get("canonical_source")
        for rule in rules
        if isinstance(rule, dict)
        and isinstance(rule.get("id"), str)
        and isinstance(rule.get("canonical_source"), str)
    }
    paths: list[str] = []
    unresolved: list[str] = []
    for rule_id in rule_ids:
        owner = owners.get(rule_id)
        try:
            valid_owner = isinstance(owner, str) and contained_source_path(root, owner).is_file()
        except ValueError:
            valid_owner = False
        if not valid_owner:
            unresolved.append(rule_id)
        elif owner not in paths:
            paths.append(owner)
    return paths, unresolved


def resolve_source_conditionals(
    entries: Any,
    selectors: dict[str, Any],
    *,
    root: Path = ROOT,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Resolve only source-route selectors backed by concrete current evidence."""

    if not isinstance(entries, list):
        raise ValueError("source conditional_context must be a list")
    selected: list[dict[str, Any]] = []
    omitted: list[dict[str, Any]] = []
    requested_paths = _unique_strings(selectors.get("requested_paths"))
    changed_paths = _unique_strings(selectors.get("changed_paths"))
    selectable_paths = list(dict.fromkeys([*changed_paths, *requested_paths]))

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"source conditional_context[{index}] must be an object")
        missing = SOURCE_CONDITIONAL_REQUIRED_FIELDS - set(entry)
        if missing:
            raise ValueError(
                f"source conditional_context[{index}] misses fields {sorted(missing)}"
            )
        conditional_id = entry["id"]
        resolver = entry["resolver"]
        query = entry["path_or_registry_query"]
        if not all(
            isinstance(value, str) and value
            for value in [conditional_id, resolver, query, entry["when"]]
        ):
            raise ValueError(
                f"source conditional_context[{index}] fields must be non-empty strings"
            )
        if resolver not in SOURCE_CONDITIONAL_RESOLVERS:
            raise ValueError(
                f"source conditional_context[{index}] has unknown resolver {resolver}"
            )
        if "owner_rule_id" in entry and (not isinstance(entry["owner_rule_id"], str) or not entry["owner_rule_id"].strip()):
            raise ValueError(f"source conditional_context[{index}] owner_rule_id must be a non-empty string")

        selector_values: list[str] = []
        candidate_paths: list[str] = []
        projection = None
        reason = "selector evidence is unavailable"
        if resolver == "selector-paths":
            if not _SELECTOR_NAME.fullmatch(query):
                raise ValueError(f"invalid selector-paths query: {query}")
            selector_values = _unique_strings(selectors.get(query))
            candidate_paths = selector_values
            reason = f"selector {query} has no paths"
        elif resolver == "exact-path":
            if query in selectable_paths:
                selector_values = [query]
                candidate_paths = [query]
            reason = "exact path was not requested or changed"
        elif resolver == "path-pattern":
            candidate_paths = [
                path for path in selectable_paths if _matches_any(path, [query])
            ]
            selector_values = candidate_paths
            reason = "no changed or requested path matched the pattern"
        else:
            indexed = parse_source_indexed_query(query)
            if indexed is None:
                raise ValueError(f"invalid indexed query: {query}")
            index_path, selector_name = indexed
            selector_values = _unique_strings(selectors.get(selector_name))
            if selector_values:
                candidate_paths = [index_path]
                try:
                    projection = project_file(root, index_path, selector_values)
                except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
                    omitted.append({"id": conditional_id, "resolver": resolver, "path_or_registry_query": query,
                                    "when": entry["when"], "selector_values": selector_values, "resolved_paths": [],
                                    "status": "omitted", "reason": str(exc), "unresolved_selectors": selector_values,
                                    "owner_rule_id": entry.get("owner_rule_id"),
                                    "fallback": "load-canonical-owner-before-action" if entry.get("owner_rule_id") else "load-source-before-action"})
                    continue
            reason = f"selector {selector_name} has no values"

        measurement = measure_source_context(candidate_paths, root=root)
        evidence = {
            "id": conditional_id,
            "resolver": resolver,
            "path_or_registry_query": query,
            "when": entry["when"],
            "selector_values": selector_values,
            "resolved_paths": measurement["resolved_paths"],
        }
        if projection is not None:
            evidence["projection"] = projection
        owner_rule_id = entry.get("owner_rule_id")
        if owner_rule_id is not None:
            evidence["owner_rule_id"] = owner_rule_id
            evidence["owner_registry"] = "framework/rule-registry.json"
        unresolved_owner_rule_ids: list[str] = []
        if (
            candidate_paths
            and isinstance(owner_rule_id, str)
            and owner_rule_id
        ):
            owner_paths, unresolved_owner_rule_ids = _canonical_owner_paths(
                owner_rule_id,
                selector_values,
                root=root,
            )
            candidate_paths = list(dict.fromkeys([*candidate_paths, *owner_paths]))
            measurement = measure_source_context(candidate_paths, root=root)
            evidence["resolved_paths"] = measurement["resolved_paths"]
            evidence["resolved_owner_paths"] = owner_paths

        if (
            candidate_paths
            and not measurement["unresolved_paths"]
            and not unresolved_owner_rule_ids
        ):
            evidence["status"] = "selected"
            evidence["reason"] = "current selector evidence matched"
            selected.append(evidence)
            continue

        evidence["status"] = "omitted"
        if measurement["unresolved_paths"]:
            evidence["reason"] = "selected paths are unavailable or unreadable"
            evidence["unresolved_paths"] = measurement["unresolved_paths"]
        else:
            evidence["reason"] = reason
        if unresolved_owner_rule_ids:
            evidence["reason"] = "canonical owner could not be resolved"
            evidence["unresolved_owner_rule_ids"] = unresolved_owner_rule_ids
        evidence["fallback"] = (
            "load-canonical-owner-before-action"
            if isinstance(owner_rule_id, str) and owner_rule_id
            else "none"
        )
        omitted.append(evidence)
    return selected, omitted


def _load_source_tooling_context() -> dict[str, Any]:
    return build_source_profile_context("source-tooling")


def build_source_profile_context(
    source_profile: str,
    *,
    changed_paths: list[str] | None = None,
    selection_details: dict[str, dict[str, Any]] | None = None,
    selector_values: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    router = _load_source_router()
    profiles = router.get("profiles", {})
    profile = profiles.get(source_profile)
    if not isinstance(profile, dict):
        raise ValueError(f"unknown source profile: {source_profile}")
    for label, value in (("preloaded_context", router.get("preloaded_context")),
                         ("bootstrap_context", router.get("bootstrap_context")),
                         ("required_context", profile.get("required_context"))):
        if not isinstance(value, list) or any(not isinstance(path, str) or not path.strip() for path in value):
            raise ValueError(f"source {label} must be a list of non-empty paths")
    if selector_values is not None and (not isinstance(selector_values, dict) or any(
        not isinstance(key, str) or not _SELECTOR_NAME.fullmatch(key) or not isinstance(values, list)
        or any(not isinstance(value, str) or not value.strip() for value in values)
        for key, values in selector_values.items()
    )):
        raise ValueError("source selectors require named lists of exact nonempty strings")
    required = [
        *router.get("preloaded_context", []),
        *router.get("bootstrap_context", []),
        f"tools/source-context/profiles/{source_profile}.json",
        *profile.get("required_context", []),
    ]
    required_context = profile.get("required_context", [])
    required_measurement = measure_source_context(required_context, root=ROOT)
    initial_measurement = measure_source_context(required, root=ROOT)
    selectors = {
        "changed_paths": sorted(changed_paths or []),
        "check_ids": sorted(check_id for check_id, detail in (selection_details or {}).items()
                            if detail.get("matched_changed_paths")),
        **(selector_values or {}),
    }
    selected_conditionals, omitted_conditionals = resolve_source_conditionals(
        profile.get("conditional_context", []), selectors, root=ROOT
    )
    budget = profile.get("context_budget")
    budget = budget if isinstance(budget, dict) else {}
    omitted_changed_scope = 0
    max_files = budget.get("max_resolved_files")
    reserved_files = budget.get("reserved_files")
    if type(max_files) is int and type(reserved_files) is int:
        remaining_files = max(0, max_files - reserved_files - len(dict.fromkeys(required)))
        changed_candidates = {
            path
            for item in selected_conditionals
            if item.get("resolver") == "path-pattern"
            for path in item.get("resolved_paths", [])
        }
        if len(changed_candidates) > remaining_files:
            kept_conditionals: list[dict[str, Any]] = []
            omitted_scope: list[dict[str, Any]] = []
            for item in selected_conditionals:
                if item.get("resolver") != "path-pattern" or not item.get("resolved_paths"):
                    kept_conditionals.append(item)
                    continue
                omitted_changed_scope += len(item["resolved_paths"])
                omitted_scope.append(
                    {
                        **item,
                        "status": "omitted",
                        "reason": (
                            "changed-scope context exceeds the compact file budget; "
                            "expand explicitly"
                        ),
                    }
                )
            selected_conditionals = kept_conditionals
            omitted_conditionals = [*omitted_conditionals, *omitted_scope]
    conditional_paths = [
        path
        for item in selected_conditionals
        for path in item.get("resolved_paths", [])
    ]
    projection_values: dict[str, list[str]] = {}
    for item in selected_conditionals:
        if "projection" in item:
            projection = item.pop("projection")
            projection_values.setdefault(projection["path"], []).extend(projection["selectors"])
    # A required whole-file owner always wins over a conditional projection.
    whole_owners = {path for item in selected_conditionals for path in item.get("resolved_owner_paths", [])}
    whole_owners.update(path for item in selected_conditionals if item["resolver"] != "indexed-query"
                        for path in item["resolved_paths"])
    views = {path: project_file(ROOT, path, values) for path, values in projection_values.items()
             if path not in required and path not in whole_owners}
    projected_content = {path: view["content"] for path, view in views.items()}
    planned_measurement = measure_source_context([*required, *conditional_paths], root=ROOT, projections=projected_content)
    evaluation = evaluate_source_budget(budget, required_files=len(required_context),
        required_words=required_measurement["resolved_words"], initial_words=initial_measurement["resolved_words"],
        resolved=planned_measurement)
    result = {
        "source_profile": source_profile,
        "preloaded_context": router.get("preloaded_context", []),
        "bootstrap_context": router.get("bootstrap_context", []),
        "required_context": required_context,
        "conditional_context": profile.get("conditional_context", []),
        "selected_items": [
            {"path": path, "reason": ["source-profile:" + source_profile]}
            for path in dict.fromkeys(required)
        ]
        + [
            {
                "path": path,
                "reason": ["source-conditional:" + item["id"]],
                "conditional_id": item["id"],
            }
            for item in selected_conditionals
            for path in item["resolved_paths"]
            if path not in required
        ],
        "selectors": selectors,
        "selected_conditionals": selected_conditionals,
        "context_projections": views,
        "omitted_candidates": omitted_conditionals,
        "owner_fallbacks": [
            {
                "conditional_id": item["id"],
                "owner_rule_id": item["owner_rule_id"],
                "action": item["fallback"],
            }
            for item in omitted_conditionals
            if item.get("fallback") == "load-canonical-owner-before-action"
        ],
        "unresolved_selector_behavior": "load the canonical owner and report the routing gap",
        "expansion_triggers": router.get("task_classification", {}).get(
            "expansion_triggers", []
        ),
        "context_budget": {
            **budget,
            "planned_required_files": len(required_context),
            "planned_required_words": required_measurement["resolved_words"],
            "planned_initial_words": initial_measurement["resolved_words"],
            "planned": {
                "files": planned_measurement["planned_files"],
                "paths": list(dict.fromkeys([*required, *conditional_paths])),
            },
            "resolved": {
                "files": planned_measurement["resolved_files"],
                "words": planned_measurement["resolved_words"],
                "characters": planned_measurement["resolved_characters"],
                "paths": planned_measurement["resolved_paths"],
                "unresolved_paths": planned_measurement["unresolved_paths"],
            },
            "remaining_capacity": evaluation["remaining_capacity"],
            "reserved_capacity": evaluation["reserved_capacity"],
            "reserved_capacity_preserved": evaluation["reserved_capacity_preserved"],
            "omitted_changed_scope_paths": omitted_changed_scope,
        },
    }
    reasons = list(evaluation["failures"])
    if omitted_changed_scope:
        reasons.append(
            f"changed-scope context omits {omitted_changed_scope} path(s) over the "
            "compact file budget; expand explicitly"
        )
    outputs = {path: content for path, content in bootstrap_outputs(ROOT).items()
               if path in {BOOTSTRAP, f"tools/source-context/profiles/{source_profile}.json"}}
    for path in inspect_source_outputs(ROOT, outputs):
        reasons.append(f"stale source routing projection: {path}")
    if planned_measurement["unresolved_paths"]:
        reasons.append("required or selected source paths are unavailable")
    if any(item.get("unresolved_selectors") or item.get("unresolved_owner_rule_ids") or item.get("unresolved_paths") for item in omitted_conditionals):
        reasons.append("explicit selectors or canonical owners remain unresolved")
    unrouted_requests = [path for path in selectors.get("requested_paths", [])
                         if path not in planned_measurement["resolved_paths"]]
    if unrouted_requests:
        reasons.append("requested paths require another source route: " + ", ".join(unrouted_requests))
    result["unrouted_requested_paths"] = unrouted_requests
    result["readiness"] = {"status": "needs-expansion" if reasons else "ready", "reasons": reasons,
                           "authority": "planning only; no action or acceptance authorization"}
    for item in result["selected_items"]:
        if item["path"] in views:
            item["content_ref"] = "context_projections/" + item["path"]
    return result


def _recommended_command(
    *,
    effective_profile: str,
    changed_from: str | None,
    from_ref: str | None,
    reuse_report: Path | None,
) -> list[str]:
    command = [sys.executable, "tools/check_all.py", "--profile", effective_profile]
    if changed_from:
        command.extend(["--changed-from", changed_from])
    command_baseline = from_ref
    if effective_profile == "release" and command_baseline is None:
        command_baseline = changed_from
    if command_baseline:
        command.extend(["--from-ref", command_baseline])
    if reuse_report and effective_profile != "release":
        command.extend(["--reuse-report", str(reuse_report)])
    command.extend(
        ["--report", f"tmp/source-check-plan-result-{effective_profile}.json"]
    )
    return command


def _matches_any(path: str, patterns: list[str]) -> bool:
    return matches_any(path, patterns, dialect=PathDialect.PORTABLE_FNMATCH_V1)


def _require_unique_values(
    packets: list[dict[str, Any]], field: str, label: str
) -> None:
    values = [packet[field] for packet in packets]
    if len(values) != len(set(values)):
        raise ValueError(f"task worker packet {label} must be unique")


def _task_classification(
    selection: SelectionResult,
    *,
    source_profile: str,
    explicit_small_scope: bool,
) -> dict[str, Any]:
    router = _load_source_router()
    contract = router["task_classification"]["small_task_eligibility"]
    changed_paths = selection.changed_paths
    reasons: list[str] = []
    if source_profile in {"repository-audit", "release-versioning", "ai-infrastructure-bridge"}:
        return {
            "task_class": "large-or-resumable",
            "small_task_eligible": False,
            "reasons": [f"{source_profile} is always large-or-resumable"],
        }

    boundary_paths = [
        path
        for path in changed_paths
        if _matches_any(path, contract["boundary_path_patterns"])
    ]
    if boundary_paths:
        return {
            "task_class": "large-or-resumable",
            "small_task_eligible": False,
            "reasons": [f"boundary paths require expansion: {boundary_paths}"],
        }
    if selection.effective_profile not in {"micro", "fast"}:
        reasons.append(f"validation profile {selection.effective_profile} prevents the small-task shortcut, not standard-task routing")

    profile_contract = contract["profiles"].get(source_profile)
    if not isinstance(profile_contract, dict):
        reasons.append(f"source profile {source_profile} is not small-task enabled")
    if not changed_paths:
        reasons.append("no changed path proves a bounded task")
    if len(changed_paths) > contract["maximum_changed_paths"]:
        reasons.append("changed path count exceeds the small-task limit")
    if contract.get("requires_no_unmatched_paths") is True and (
        selection.unmatched_changed_paths
    ):
        reasons.append("unmatched changed paths require conservative routing")
    if contract.get("requires_no_full_fallback") is True and selection.fell_back_to_full:
        reasons.append("full-profile fallback prevents small-task classification")
    if selection.escalated_from_micro:
        reasons.append("micro escalation prevents small-task classification")
    if isinstance(profile_contract, dict):
        disallowed = [
            path
            for path in changed_paths
            if not _matches_any(path, profile_contract["allowed_path_patterns"])
        ]
        if disallowed:
            reasons.append(f"paths are outside the selected source profile: {disallowed}")
    if contract.get("requires_focused_check_coverage") is True:
        covered_paths = {
            path
            for detail in selection.selection_details.values()
            if isinstance(detail, dict)
            for path in detail.get("matched_changed_paths", [])
            if isinstance(path, str)
        }
        uncovered = sorted(set(changed_paths) - covered_paths)
        if changed_paths and uncovered:
            reasons.append(f"focused checks do not cover changed paths: {uncovered}")
    if explicit_small_scope and not changed_paths:
        reasons.append("explicit micro scope lacks changed-path evidence")

    eligible = not reasons
    return {
        "task_class": "small-task" if eligible else "standard-task",
        "small_task_eligible": eligible,
        "reasons": reasons or ["all structured small-task predicates passed"],
    }


def _requested_validation_profiles(
    requested_profile: str,
    source_profile: str | None,
) -> tuple[str, list[str]]:
    if source_profile is None:
        selected = "micro" if requested_profile == "auto" else requested_profile
        return selected, []

    profile = _load_source_router()["profiles"].get(source_profile)
    if not isinstance(profile, dict):
        raise ValueError(f"unknown source profile: {source_profile}")
    routed_profile = profile.get("check_profile")
    if not isinstance(routed_profile, str) or not routed_profile:
        raise ValueError(f"source profile has no validation profile: {source_profile}")
    additional = profile.get("additional_check_profiles", [])
    if not isinstance(additional, list) or not all(
        isinstance(item, str) and item for item in additional
    ):
        raise ValueError(f"source profile has invalid additional profiles: {source_profile}")
    if requested_profile == "auto":
        return routed_profile, additional

    configured = {routed_profile, *additional}
    if requested_profile not in configured and requested_profile != "full":
        raise ValueError(
            f"validation profile {requested_profile} is weaker or incompatible with "
            f"source profile {source_profile}"
        )
    if requested_profile == "full" and requested_profile not in configured:
        remaining = list(additional)
    else:
        remaining = [
            item for item in [routed_profile, *additional] if item != requested_profile
        ]
    return requested_profile, remaining


def _packet_context_words(packet: dict[str, Any]) -> int:
    words = 0
    for relpath in packet.get("bounded_context", []):
        if not isinstance(relpath, str):
            continue
        try:
            words += len(read_source_bytes(ROOT, relpath).decode("utf-8").split())
        except (OSError, ValueError, UnicodeError):
            continue
    return words


def _budgeted_workstreams(
    policy: dict[str, Any], workstreams: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    tree_policy = policy["tree_policy"]
    selected: list[dict[str, Any]] = []
    omitted: list[dict[str, str]] = []
    context_words = 0
    for packet in workstreams:
        packet_words = _packet_context_words(packet)
        if len(selected) >= tree_policy["max_total_delegates"]:
            omitted.append(
                {
                    "workstream_id": packet["workstream_id"],
                    "reason": "total delegate budget reached",
                }
            )
            continue
        if len(selected) >= tree_policy["max_children_per_parent"]:
            omitted.append(
                {
                    "workstream_id": packet["workstream_id"],
                    "reason": "root child budget reached",
                }
            )
            continue
        if context_words + packet_words > tree_policy["max_context_words_total"]:
            omitted.append(
                {
                    "workstream_id": packet["workstream_id"],
                    "reason": "aggregate context budget reached",
                }
            )
            continue
        selected.append(packet)
        context_words += packet_words
    return selected, omitted


def _decomposition(
    source_profile: str,
    task_class: str,
    *,
    task_worker_packets: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    def delegation_budget(
        policy: dict[str, Any], workstreams: list[dict[str, Any]]
    ) -> dict[str, Any]:
        tree_policy = policy["tree_policy"]
        if len(workstreams) > tree_policy["max_total_delegates"]:
            raise ValueError("worker packets exceed total delegate budget")
        if len(workstreams) > tree_policy["max_children_per_parent"]:
            raise ValueError("worker packets exceed child budget for the root")
        context_words = sum(_packet_context_words(packet) for packet in workstreams)
        if context_words > tree_policy["max_context_words_total"]:
            raise ValueError("worker packets exceed aggregate context budget")
        return {
            "max_total_delegates": tree_policy["max_total_delegates"],
            "max_parallel_delegates": tree_policy["max_parallel_delegates"],
            "max_children_per_parent": tree_policy["max_children_per_parent"],
            "max_context_words_total": tree_policy["max_context_words_total"],
            "max_retries_total": tree_policy["max_retries_total"],
            "candidate_delegate_count": len(workstreams),
            "candidate_context_words": context_words,
            "candidate_retries": 0,
        }

    if source_profile == "repository-audit":
        router = _load_source_router()
        profile = router["profiles"][source_profile]
        route = profile.get("decomposition")
        if not isinstance(route, dict):
            raise ValueError("repository-audit must define decomposition routing")
        candidate_ids = route.get("candidate_workstreams")
        if not isinstance(candidate_ids, list) or not candidate_ids:
            raise ValueError("repository-audit must define candidate workstreams")
        policy = _load_source_worker_policy()
        if task_worker_packets:
            raise ValueError("repository-audit uses policy workstreams, not task packets")
        all_workstreams = [make_builtin_packet(policy, item) for item in candidate_ids]
        workstreams, omitted = _budgeted_workstreams(policy, all_workstreams)
        budget = delegation_budget(policy, workstreams)
        workstream_ids = [packet["workstream_id"] for packet in workstreams]
        required_count = policy["activation"]["repository_audit_minimum_independent_packets"]
        identification_required = len(workstreams) < required_count
        return {
            "required": True,
            "strategy": (
                "workstream-identification-required"
                if identification_required
                else "bounded-independent-read-only-review"
            ),
            "candidate_workstreams": workstreams,
            "discovered_worker_candidates": candidate_ids,
            "omitted_worker_candidates": omitted,
            "aggregate_budget": budget,
            "independent_worker_candidates": workstream_ids,
            "decision_contract": policy["decision_evidence"],
            "workstream_identification_required": identification_required,
            "required_workstream_count": required_count,
            "primary_critical_path": [
                "run authoritative source validation",
                "identify additional bounded independent workstreams"
                if identification_required
                else "dispatch or record skipped independent workstreams",
                "resolve conflicting findings",
                "perform final consistency synthesis",
            ],
        }

    if task_worker_packets and task_class != "large-or-resumable":
        raise ValueError("task worker packets are accepted only for large-or-resumable work")
    if task_class == "large-or-resumable":
        policy = _load_source_worker_policy()
        packet_contract = policy["worker_packet_contract"]
        workstreams = [
            validate_worker_packet(packet, packet_contract, root=ROOT)
            for packet in (task_worker_packets or [])
        ]
        _require_unique_values(workstreams, "workstream_id", "workstream IDs")
        _require_unique_values(workstreams, "coverage_key", "coverage keys")
        _require_unique_values(workstreams, "independence_key", "independence keys")
        _require_unique_values(workstreams, "semantic_scope", "semantic scopes")
        budget = delegation_budget(policy, workstreams)
        workstream_ids = [packet["workstream_id"] for packet in workstreams]
        required_count = policy["activation"]["minimum_independent_packets"]
        return {
            "required": True,
            "strategy": (
                "bounded-independent-read-only-review"
                if len(workstreams) >= required_count
                else "workstream-identification-required"
            ),
            "candidate_workstreams": workstreams,
            "discovered_worker_candidates": workstream_ids,
            "omitted_worker_candidates": [],
            "aggregate_budget": budget,
            "independent_worker_candidates": workstream_ids,
            "decision_contract": policy["decision_evidence"],
            "workstream_identification_required": len(workstreams)
            < required_count,
            "required_workstream_count": required_count,
            "primary_critical_path": [
                "identify the configured bounded independent workstreams when insufficient packets are supplied",
                "retain all decisions, synthesis, mutations, and validation",
            ],
        }

    return {
        "required": False,
        "strategy": "primary-assistant",
        "candidate_workstreams": [],
        "discovered_worker_candidates": [],
        "omitted_worker_candidates": [],
        "aggregate_budget": None,
        "independent_worker_candidates": [],
        "workstream_identification_required": False,
        "required_workstream_count": 1,
        "primary_critical_path": ["plan and validate the selected source task"],
    }


def _validate_runtime_capability_record(
    record: dict[str, Any],
    *,
    session_id: str,
    now: datetime | None,
) -> dict[str, Any]:
    policy = _load_source_worker_policy()["runtime_capability_contract"]
    return validate_runtime_capability(
        record, policy, session_id=session_id, now=now, require_isolated_transport=True,
    )


def _capability_preflight(
    task_class: str,
    *,
    runtime_capability: str,
    runtime_capability_record: dict[str, Any] | None,
    worker_session_id: str | None,
    now: datetime | None,
) -> dict[str, Any]:
    """Resolve worker capability before expanding decomposition packets."""

    if runtime_capability not in RUNTIME_CAPABILITY_STATES:
        raise ValueError(f"invalid worker runtime capability: {runtime_capability}")
    if task_class != "large-or-resumable":
        return {
            "status": "not-required",
            "decision": "kept-local",
            "verified_capability": None,
        }
    if runtime_capability_record is not None:
        if runtime_capability == "unavailable":
            raise ValueError("unavailable capability conflicts with an available record")
        verified = _validate_runtime_capability_record(
            runtime_capability_record,
            session_id=worker_session_id or "",
            now=now,
        )
        return {
            "status": "available",
            "decision": "expand-bounded-decomposition",
            "verified_capability": verified,
        }
    if runtime_capability == "available":
        raise ValueError("available worker capability requires a capability record")
    if worker_session_id is not None:
        raise ValueError("worker session binding requires a capability record")
    return {
        "status": runtime_capability,
        "decision": (
            "runtime-verification-required"
            if runtime_capability == "unknown"
            else "kept-local"
        ),
        "verified_capability": None,
    }


def _deferred_decomposition(
    source_profile: str,
    *,
    task_worker_packets: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Expose only candidate identities until capability preflight succeeds."""

    policy = _load_source_worker_policy()
    if source_profile == "repository-audit":
        if task_worker_packets:
            raise ValueError("repository-audit uses policy workstreams, not task packets")
        route = _load_source_router()["profiles"][source_profile].get("decomposition")
        candidate_ids = route.get("candidate_workstreams", []) if isinstance(route, dict) else []
        required_count = policy["activation"]["repository_audit_minimum_independent_packets"]
    else:
        packet_contract = policy["worker_packet_contract"]
        workstreams = [
            validate_worker_packet(packet, packet_contract)
            for packet in (task_worker_packets or [])
        ]
        _require_unique_values(workstreams, "workstream_id", "workstream IDs")
        _require_unique_values(workstreams, "coverage_key", "coverage keys")
        _require_unique_values(workstreams, "independence_key", "independence keys")
        _require_unique_values(workstreams, "semantic_scope", "semantic scopes")
        candidate_ids = [packet["workstream_id"] for packet in workstreams]
        required_count = policy["activation"]["minimum_independent_packets"]
    return {
        "required": True,
        "strategy": "capability-preflight-before-packet-expansion",
        "candidate_workstreams": [],
        "discovered_worker_candidates": candidate_ids,
        "omitted_worker_candidates": [],
        "aggregate_budget": None,
        "independent_worker_candidates": candidate_ids,
        "decision_contract": policy["decision_evidence"],
        "workstream_identification_required": len(candidate_ids) < required_count,
        "required_workstream_count": required_count,
        "packet_expansion_deferred": True,
        "primary_critical_path": [
            "verify worker capability and context mode",
            "expand only selected bounded packets after successful preflight",
        ],
    }


def _delegation_assessment(
    decomposition: dict[str, Any],
    *,
    runtime_capability: str,
    decision_override: str | None,
    skip_reason_id: str | None,
    reason: str | None,
    selected_workstream_ids: list[str] | None,
    runtime_capability_record: dict[str, Any] | None,
    worker_session_id: str | None,
    now: datetime | None,
) -> dict[str, Any]:
    candidates = decomposition["independent_worker_candidates"]
    required_count = decomposition.get("required_workstream_count", 1)
    has_independent_set = len(candidates) >= required_count
    evaluation_required = bool(decomposition["required"])
    if runtime_capability not in RUNTIME_CAPABILITY_STATES:
        raise ValueError(f"invalid worker runtime capability: {runtime_capability}")
    if decision_override not in {None, *DELEGATION_DECISIONS}:
        raise ValueError(f"invalid delegation decision: {decision_override}")

    # An empty CLI selection retains the existing default; opting out uses kept-local.
    selected_ids = list(selected_workstream_ids or [])
    dispatch_waves: list[list[str]] = []
    unknown_ids = sorted(set(selected_ids) - set(candidates))
    if unknown_ids:
        raise ValueError(f"unknown selected worker workstreams: {unknown_ids}")
    if len(selected_ids) != len(set(selected_ids)):
        raise ValueError("selected worker workstreams must be unique")

    decision_contract = decomposition.get("decision_contract", {})
    allowed_skip_reasons = set(decision_contract.get("skip_reason_ids", []))
    if skip_reason_id is not None and skip_reason_id not in allowed_skip_reasons:
        raise ValueError(f"invalid delegation skip reason: {skip_reason_id}")

    verified_capability: dict[str, Any] | None = None
    if runtime_capability_record is not None:
        if runtime_capability == "unavailable":
            raise ValueError("unavailable capability conflicts with an available record")
        verified_capability = _validate_runtime_capability_record(
            runtime_capability_record,
            session_id=worker_session_id or "",
            now=now,
        )
        runtime_capability = "available"
    elif runtime_capability == "available":
        raise ValueError("available worker capability requires a capability record")
    elif worker_session_id is not None:
        raise ValueError("worker session binding requires a capability record")
    if runtime_capability != "available" and selected_ids:
        raise ValueError("worker workstreams require verified available capability")
    if decision_override == "kept-local" and selected_ids:
        raise ValueError("kept-local work cannot select worker workstreams")

    if decomposition["required"] and not has_independent_set:
        if decision_override is not None or selected_ids:
            raise ValueError(
                "large work lacks the required independent packets"
            )
        decision = "workstream-identification-required"
        resolved_reason = f"identify at least {required_count} bounded independent read-only workstream(s)"
        resolved_skip_reason = "insufficient-independent-work"
    elif not evaluation_required:
        if decision_override == "delegated" or selected_ids:
            raise ValueError("delegation requires the configured independent workstreams")
        decision = "primary-assistant"
        resolved_reason = reason or "no bounded independent worker set was identified"
        resolved_skip_reason = "insufficient-independent-work"
    elif runtime_capability == "unknown":
        if decision_override == "delegated":
            raise ValueError("delegation requires verified available worker capability")
        if decision_override == "kept-local":
            if skip_reason_id != "capability-unverified" or not reason:
                raise ValueError(
                    "kept-local with unknown capability requires "
                    "capability-unverified and a concrete reason"
                )
            decision = "kept-local"
            resolved_reason = reason
            resolved_skip_reason = skip_reason_id
        else:
            decision = "runtime-verification-required"
            resolved_reason = (
                "worker capability must be verified for independent audit workstreams"
            )
            resolved_skip_reason = None
    elif runtime_capability == "unavailable":
        if decision_override == "delegated":
            raise ValueError("unavailable worker capability cannot be delegated")
        decision = "kept-local"
        resolved_reason = reason or "the active assistant reported workers unavailable"
        resolved_skip_reason = skip_reason_id or "capability-unavailable"
        if resolved_skip_reason != "capability-unavailable":
            raise ValueError(
                "unavailable worker capability requires capability-unavailable"
            )
    elif decision_override == "kept-local":
        if skip_reason_id in {None, "capability-unavailable", "capability-unverified"}:
            raise ValueError("available workers kept local require an applicable skip reason")
        if not reason:
            raise ValueError("available workers kept local require a concrete reason")
        decision = "kept-local"
        resolved_reason = reason
        resolved_skip_reason = skip_reason_id
    else:
        if not selected_ids:
            selected_ids = list(candidates[:required_count])
        if len(selected_ids) < required_count:
            raise ValueError("delegation requires the configured independent workstreams")
        max_parallelism = min(
            verified_capability["max_parallelism"],
            decomposition["aggregate_budget"]["max_parallel_delegates"],
        )
        dispatch_waves = [selected_ids[start:start + max_parallelism]
                          for start in range(0, len(selected_ids), max_parallelism)]
        decision = "delegation-recommended"
        resolved_reason = reason or "verified workers can execute independent workstreams"
        resolved_skip_reason = None

    reasons = [resolved_reason]
    if has_independent_set:
        reasons.insert(0, "the required bounded independent workstreams are available")
    evidence = {
        "evaluation_status": "required" if evaluation_required else "not-required",
        "evaluation_required": evaluation_required,
        "candidate": bool(candidates),
        "candidate_workstream_ids": candidates,
        "selected_workstream_ids": selected_ids,
        "dispatch_waves": dispatch_waves,
        **({"dispatch_boundary": "Plan only; recheck capability, scope, cumulative budgets and completed IDs before each wave."} if dispatch_waves else {}),
        "runtime_capability_status": runtime_capability,
        "required_workstream_count": required_count,
        "runtime_capability": runtime_capability,
        "runtime_capability_evidence": verified_capability,
        "decision": decision,
        "reason": resolved_reason,
        "skip_reason_id": resolved_skip_reason,
        "reasons": reasons,
        "fallback": "primary-assistant",
        "provider_probe_performed": False,
    }
    if decision_contract:
        validate_decision_evidence(evidence, decision_contract)
    return evidence


def build_plan(
    *,
    requested_profile: str,
    changed_from: str | None,
    from_ref: str | None,
    reuse_report_path: Path | None,
    platform: str | None = None,
    source_profile: str | None = None,
    runtime_capability: str = "unknown",
    delegation_decision: str | None = None,
    delegation_skip_reason: str | None = None,
    delegation_reason: str | None = None,
    worker_workstream_ids: list[str] | None = None,
    runtime_capability_record: dict[str, Any] | None = None,
    worker_session_id: str | None = None,
    task_worker_packets: list[dict[str, Any]] | None = None,
    now: datetime | None = None,
    context_selectors: dict[str, list[str]] | None = None,
    source_cache: str = "off",
) -> dict[str, Any]:
    if context_selectors:
        profile = _load_source_router()["profiles"][source_profile or "source-tooling"]
        allowed_selectors = {"requested_paths"}
        for route in profile["conditional_context"]:
            if route["resolver"] == "selector-paths":
                allowed_selectors.add(route["path_or_registry_query"])
            elif route["resolver"] == "indexed-query":
                parsed = parse_source_indexed_query(route["path_or_registry_query"])
                if parsed is not None:
                    allowed_selectors.add(parsed[1])
        allowed_selectors -= {"changed_paths", "check_ids"}
        if set(context_selectors) - allowed_selectors:
            raise ValueError("unsupported or routing-owned context selector: " + ", ".join(sorted(set(context_selectors) - allowed_selectors)))
    selected_profile, additional_profiles = _requested_validation_profiles(
        requested_profile,
        source_profile,
    )
    if source_cache == "local" and any(profile in {"full", "release"} for profile in additional_profiles):
        raise ValueError("persistent source cache is not permitted for full/release acceptance")
    configure_import_cache(source_cache, selected_profile)
    checks = load_manifest()
    validation_profiles = [selected_profile, *additional_profiles]
    effective_reuse_report_path = (
        None if "release" in validation_profiles else reuse_report_path
    )
    resolved_changed_from = resolve_changed_from(selected_profile, changed_from)
    plan = select_check_plan(
        checks,
        selected_profile,
        resolved_changed_from,
        platform=platform,
    )
    baseline = effective_baseline(
        plan.effective_profile,
        resolved_changed_from,
        from_ref,
    )
    selected = plan.selected
    commands_by_id = {
        check["id"]: resolved_command(check, baseline) for check in selected
    }
    snapshot = source_snapshot(ROOT)
    snapshot_index = SourceSnapshotIndex(snapshot)
    input_fingerprints = {
        check["id"]: check_input_fingerprint(check, snapshot_index) for check in selected
    }
    previous_report = (
        load_reuse_report(effective_reuse_report_path)
        if effective_reuse_report_path
        else None
    )
    current_source = {**source_identity(), "source_snapshot_sha256": snapshot_index.sha256}
    current_environment = environment_report()
    selection = selection_report(
        profile=selected_profile,
        changed_from=resolved_changed_from,
        plan=plan,
        manifest_checks=checks,
    )
    execution_plan = (
        plan
        if plan.effective_profile == selected_profile
        else select_check_plan(
            checks, plan.effective_profile, resolved_changed_from, platform=plan.platform,
        )
    )
    execution_selection = selection_report(
        profile=plan.effective_profile, changed_from=resolved_changed_from,
        plan=execution_plan, manifest_checks=checks,
    )
    identity = build_run_identity(
        requested_profile=plan.effective_profile, selection=execution_selection,
        changed_from=resolved_changed_from, baseline=baseline,
        source=current_source, jobs=resolve_job_count(DEFAULT_JOBS),
    )
    reuse = reuse_decisions(
        selected=selected,
        previous_report=previous_report,
        current_source=current_source,
        current_environment=current_environment,
        input_fingerprints=input_fingerprints,
        commands_by_id=commands_by_id,
        current_run_identity=identity,
    )
    reusable_ids = [
        check_id for check_id, decision in reuse.items() if decision["reusable"] is True
    ]
    heavy_checks = [
        check["id"] for check in selected if check.get("resource_class") == "heavy"
    ]
    resolved_source_profile = source_profile or "source-tooling"
    classification = _task_classification(
        plan,
        source_profile=resolved_source_profile,
        explicit_small_scope=requested_profile == "micro",
    )
    task_class = classification["task_class"]
    capability_preflight = _capability_preflight(
        task_class,
        runtime_capability=runtime_capability,
        runtime_capability_record=runtime_capability_record,
        worker_session_id=worker_session_id,
        now=now,
    )
    decomposition = (
        _decomposition(
            resolved_source_profile,
            task_class,
            task_worker_packets=task_worker_packets,
        )
        if capability_preflight["status"] in {"available", "not-required"}
        else _deferred_decomposition(
            resolved_source_profile,
            task_worker_packets=task_worker_packets,
        )
    )
    result = {
        "schema_version": 1,
        "report_kind": "alatyr-source-minimum-work-plan",
        "scope": "source-repository",
        "source_profile": resolved_source_profile,
        "requested_source_profile": source_profile,
        "validation_profile": plan.effective_profile,
        "requested_profile": requested_profile,
        "effective_profile": plan.effective_profile,
        "task_class": task_class,
        "source_workflow": workflow_route(task_class),
        "task_classification": classification,
        "changed_from": resolved_changed_from,
        "changed_paths": plan.changed_paths,
        "selection": selection,
        "context_packet": (
            build_source_profile_context(
                "source-tooling",
                changed_paths=plan.changed_paths,
                selection_details=plan.selection_details,
                selector_values=context_selectors,
            )
            if source_profile is None
            else build_source_profile_context(
                source_profile,
                changed_paths=plan.changed_paths,
                selection_details=plan.selection_details,
                selector_values=context_selectors,
            )
        ),
        "decomposition": decomposition,
        "delegation_capability_preflight": capability_preflight,
        "delegation_assessment": _delegation_assessment(
            decomposition,
            runtime_capability=runtime_capability,
            decision_override=delegation_decision,
            skip_reason_id=delegation_skip_reason,
            reason=delegation_reason,
            selected_workstream_ids=worker_workstream_ids,
            runtime_capability_record=runtime_capability_record,
            worker_session_id=worker_session_id,
            now=now,
        ),
        "check_plan": {
            "declared_check_ids": (
                _load_source_router()["profiles"][source_profile]["checks"]
                if source_profile is not None
                else []
            ),
            "selected_check_ids": [check["id"] for check in selected],
            "selected_check_count": len(selected),
            "heavy_check_ids": heavy_checks,
            "command": _recommended_command(
                effective_profile=plan.effective_profile,
                changed_from=resolved_changed_from,
                from_ref=from_ref,
                reuse_report=effective_reuse_report_path,
            ),
            "additional_commands": [
                _recommended_command(
                    effective_profile=profile,
                    changed_from=resolved_changed_from,
                    from_ref=from_ref,
                    reuse_report=effective_reuse_report_path,
                )
                for profile in additional_profiles
            ],
        },
        "validation_profiles": [plan.effective_profile, *additional_profiles],
        "reuse": {
            "reuse_report": (
                str(effective_reuse_report_path)
                if effective_reuse_report_path
                else None
            ),
            "reusable_check_ids": reusable_ids,
            "reusable_check_count": len(reusable_ids),
            "decisions": reuse,
        },
        "target_adapter_hint": {
            "first_step": "tools/alatyr.py support-delta --target <target-repo> --diff-ref <base>",
            "impact_step": "tools/alatyr.py impact --target <target-repo> --diff-ref <base> --fact-id <id>",
            "boundary": "target support hashes and impact routing select context; agents still re-derive semantic facts and invariants",
        },
        "quality_boundary": (
            "This plan narrows context and checks. It does not approve edits, "
            "publish changes, or replace logical integrity review."
        ),
    }
    flush_import_cache()
    return result


def render_summary(plan: dict[str, Any]) -> str:
    check_plan = plan["check_plan"]
    reuse = plan["reuse"]
    lines = [
        f"Source profile: {plan['source_profile']}",
        f"Task class: {plan['task_class']}",
        f"Validation profile: {plan['validation_profile']}",
        f"Effective profile: {plan['effective_profile']}",
        f"Changed paths: {len(plan['changed_paths'])}",
        f"Context readiness: {plan['context_packet']['readiness']['status']}",
        f"Selected checks: {check_plan['selected_check_count']}",
        f"Reusable checks: {reuse['reusable_check_count']}",
    ]
    if "source_change_impact" in plan:
        impact = plan["source_change_impact"]
        lines.append(f"Impact review groups: {len(impact['review_groups'])}; unmapped semantic paths: {len(impact['unmapped_semantic_paths'])}")
        lines.append("Impact candidates are advisory; use JSON output for exact bindings.")
    if plan["selection"].get("escalated_from_micro"):
        lines.append("Micro escalation: yes")
        for reason in plan["selection"].get("micro_escalation_reasons", []):
            lines.append(f"- {reason}")
    for reason in plan["context_packet"]["readiness"]["reasons"]:
        lines.append(f"- Context: {reason}")
    if check_plan["heavy_check_ids"]:
        lines.append("Heavy checks:")
        for check_id in check_plan["heavy_check_ids"]:
            lines.append(f"- {check_id}")
    delegation = plan["delegation_assessment"]
    lines.append(f"Delegation: {delegation['decision']}")
    if delegation.get("dispatch_waves"):
        lines.append(f"Planned worker waves: {len(delegation['dispatch_waves'])}")
    commands = [check_plan["command"], *check_plan["additional_commands"]]
    lines.append("Recommended command:" if len(commands) == 1 else "Recommended commands:")
    for command in commands:
        if plan["selection"]["platform"] == "windows":
            lines.append(subprocess.list2cmdline(command))
        else:
            lines.append(shlex.join(command))
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--profile",
        choices=["auto", "micro", "quick", "fast", "full", "change", "platform", "release"],
        default="auto",
    )
    parser.add_argument(
        "--source-profile",
        help="Source task profile from tools/source_context_router.json.",
    )
    parser.add_argument(
        "--worker-capability",
        choices=RUNTIME_CAPABILITY_STATES,
        default="unknown",
        help="Worker capability reported by the active assistant; no provider probe is performed.",
    )
    parser.add_argument(
        "--delegation-decision",
        choices=DELEGATION_DECISIONS,
        help="Optional current-plan worker decision after runtime verification.",
    )
    parser.add_argument(
        "--delegation-skip-reason",
        help="Policy reason ID required when eligible verified workers stay local.",
    )
    parser.add_argument(
        "--delegation-reason",
        help="Concrete evidence supporting an explicit delegation decision.",
    )
    parser.add_argument(
        "--worker-workstream",
        action="append",
        default=[],
        help="Selected source worker workstream ID; repeat for multiple workstreams.",
    )
    parser.add_argument(
        "--worker-capability-record",
        type=Path,
        help="Provider-neutral current-session worker capability evidence JSON.",
    )
    parser.add_argument(
        "--worker-session-id",
        help="Opaque current-session binding shared with the capability record.",
    )
    parser.add_argument(
        "--worker-packet",
        action="append",
        type=Path,
        default=[],
        help="Task-specific inspect-only worker packet JSON; repeat for large work.",
    )
    parser.add_argument(
        "--changed-from",
        help="Baseline for changed-path planning. Defaults to origin/main or HEAD for micro/fast.",
    )
    parser.add_argument("--from-ref", help="Baseline substituted into change checks.")
    parser.add_argument("--reuse-report", type=Path)
    parser.add_argument("--source-cache", choices=("off", "local"), default="off",
                        help="Optional derived analysis cache for this plan; does not enable check-result reuse.")
    parser.add_argument("--impact", action="store_true", help="Join source capability/contract owners, companion review candidates and validation; advisory, not automatic edits.")
    presentation = parser.add_mutually_exclusive_group()
    presentation.add_argument("--summary", action="store_true")
    presentation.add_argument("--compact", action="store_true", help="Agent-facing view; not acceptance evidence.")
    parser.add_argument("--context-selector", action="append", default=[], metavar="NAME=VALUE",
                        help="Exact context selector; repeat for multiple values. Unknown matches require expansion.")
    args = parser.parse_args()
    try:
        context_selectors: dict[str, list[str]] = {}
        for assignment in args.context_selector:
            name, separator, value = assignment.partition("=")
            if not separator or not _SELECTOR_NAME.fullmatch(name) or not value.strip():
                raise ValueError("context selector must be NAME=VALUE with an exact nonempty value")
            context_selectors.setdefault(name, []).append(value)
        capability_record = None
        if args.worker_capability_record is not None:
            capability_record = json.loads(
                args.worker_capability_record.read_text(encoding="utf-8")
            )
            if not isinstance(capability_record, dict):
                raise ValueError("worker capability record must contain an object")
        task_worker_packets = []
        for packet_path in args.worker_packet:
            packet = json.loads(packet_path.read_text(encoding="utf-8"))
            if not isinstance(packet, dict):
                raise ValueError(f"worker packet must contain an object: {packet_path}")
            task_worker_packets.append(packet)
        changed_from = args.changed_from
        if args.profile == "auto" and changed_from is None:
            changed_from = default_changed_from()
        plan = build_plan(
            requested_profile=args.profile,
            changed_from=changed_from,
            from_ref=args.from_ref,
            reuse_report_path=args.reuse_report,
            source_profile=args.source_profile,
            runtime_capability=args.worker_capability,
            delegation_decision=args.delegation_decision,
            delegation_skip_reason=args.delegation_skip_reason,
            delegation_reason=args.delegation_reason,
            worker_workstream_ids=args.worker_workstream,
            runtime_capability_record=capability_record,
            worker_session_id=args.worker_session_id,
            task_worker_packets=task_worker_packets,
            context_selectors=context_selectors,
            source_cache=args.source_cache,
        )
        if args.impact:
            from source_change_impact import source_change_impact
            plan["source_change_impact"] = source_change_impact(ROOT, plan["changed_paths"], load_manifest())
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
    ) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2
    if args.summary:
        print(render_summary(plan), end="")
    else:
        view = compact_plan(plan) if args.compact else plan
        if args.impact:
            view["source_change_impact"] = plan["source_change_impact"]
        print(json.dumps(view, indent=2, sort_keys=True) + "\n", end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
