"""Read-only, advisory owner snapshots. Never substitute for validation."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from target_adapter_validation.context import TargetRepositoryView


def triage(target: Path, source: Path) -> dict:
    from adapter_health_views import tooling_comparison, work_overview
    from lifecycle_policy import MAX_INPUT_BYTES, POLICY, enforcement_status
    from target_adapter_validation.context import TargetFileState
    view = TargetRepositoryView(target)
    overview = work_overview(view)
    comparison = tooling_comparison(view, source)
    policy = view.read_bytes_result(view.target / POLICY, max_bytes=MAX_INPUT_BYTES)
    guard = enforcement_status(policy.value)
    if policy.error and policy.status.state != TargetFileState.MISSING:
        guard["state"] = "unknown"
    missing = [key for key in ("analysis_tasks", "team_claims") if overview[key]["diagnostic"]]
    changed = bool(view.finalize())
    partial = (missing or comparison["state"] == "unknown" or overview["analysis_tasks"]["active_count"] is None
               or guard["state"] in {"unknown", "invalid"})
    return {"report_kind": "alatyr-adapter-triage", "schema_version": 1,
            "state": "unavailable" if changed else "partial" if partial else "observed",
            "acceptance_granted": False, "validation_performed": False,
            "observations": {} if changed else {
                "checkout": str(view.target), "installed": comparison["installed_versions"]["framework"],
                "producer": comparison["producer_versions"]["framework"],
                "guard": guard["state"], "provider": guard["provider"] if guard["policy_enabled"] else None,
                "native_evidence": guard["recorded_native_evidence"],
                "command_interception_verified": guard["automatic_command_interception_verified"],
                "tooling": comparison["state"], "active_headers": overview["analysis_tasks"]["active_count"],
                "indexed_claims": overview["team_claims"]["reported_entries"], "unknown_indexes": missing},
            "next_action": "Repeat on stable inputs." if changed else
                "Confirm the owning checkout and baseline before relying on this adapter; never switch implicitly."
                if comparison["state"] != "same-declared-versions" else
                "Check selected claims with cooperation-preflight --review-claims; use doctor for findings and full validation for acceptance.",
            "limitation": "This checkout only. Confirm the adapter owner. Headers do not prove liveness; policy is not interception. No authorization or acceptance."}


def _inventory(view):
    from team_task_control import MAX_RECORDS, team_inventory
    from path_spec import logical_path
    from cli_inputs import json_object
    records, registry, route = team_inventory(view)
    index_name = logical_path(registry.get("active_work_index"))
    if route and route != index_name:
        raise ValueError("manifest and registry disagree on active work storage")
    raw = view.read_bytes_result(view.target / index_name, max_bytes=512 * 1024)
    index = json_object(raw.value, "team index") if raw.value is not None else {}
    if (type(index.get("schema_version")) is not int or index["schema_version"] != 1
            or index.get("index_kind") != "target-team-active-work-index"
            or not isinstance(index.get("entries"), list) or len(index["entries"]) > MAX_RECORDS):
        raise ValueError("team index is unavailable or oversized")
    rows = {}
    for row in index["entries"]:
        identity = row.get("task_id") if isinstance(row, dict) else None
        if not isinstance(identity, str) or identity not in records or identity in rows:
            raise ValueError("missing, duplicated or unbound index identity")
        rows[identity] = row
    return records, rows, index_name, registry


def _recorded_inputs(registry):
    import re
    binding = registry.get("evidence_binding")
    if not isinstance(binding, dict) or type(binding.get("schema_version")) is not int or binding["schema_version"] != 1:
        return {}
    inputs = binding.get("inputs")
    digests = {}
    if isinstance(inputs, list) and 1 <= len(inputs) <= 128:
        for item in inputs:
            path = item.get("path") if isinstance(item, dict) else None
            if (not isinstance(path, str) or path in digests or not isinstance(item.get("sha256"), str)
                    or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"]) or set(item) != {"path", "sha256"}):
                raise ValueError("team binding has ambiguous inputs")
            digests[path] = item["sha256"]
    return digests


def _observed(view, digests, path):
    if path not in digests:
        return "unverified"
    digest = view.content_digest(view.target / path)
    if not digest:
        return "unverified"
    return "matches-recorded-bytes" if digests[path] == digest else "stale"


def _match(record, scopes):
    from session_presence_summary import scope_overlap
    surfaces = record.get("expected_surfaces")
    if not isinstance(surfaces, list) or len(surfaces) > 128 or not all(isinstance(s, str) and 0 < len(s) <= 1024 for s in surfaces):
        raise ValueError("unavailable or oversized expected surfaces")
    refs = ["path:" + s if ":" not in s else s for s in surfaces]
    return scope_overlap(scopes, refs, shared_worktree=True) if refs else "unknown"


def _agrees(row, record, path):
    return bool(row and row.get("task_record") == path and row.get("status") == record.get("status")
                and type(record.get("record_revision")) is int and type(row.get("record_revision")) is int
                and row["record_revision"] == record["record_revision"]
                and row.get("expected_surfaces") == record.get("expected_surfaces"))


def _claims(view, scopes, sessions, task_id):
    from team_task_control import execution_hold
    records, rows, index_name, registry = _inventory(view)
    digests = _recorded_inputs(registry)

    if not 1 <= len(scopes) <= 32:
        raise ValueError("use 1..32 selected scopes for claim review")
    active_sessions = {row["task"] for row in sessions if row.get("freshness") == "recent"
                       and row.get("same_worktree") is True and isinstance(row.get("task"), str)}
    matched, totals = [], Counter()
    index_input = _observed(view, digests, index_name)
    uncertain = registry.get("module_state") != "enabled" or index_input != "matches-recorded-bytes"
    for identity, (path, record) in records.items():
        row = rows.get(identity)
        status = record.get("status")
        claim = record.get("claim")
        reported = claim.get("state") if isinstance(claim, dict) else None
        freshness = _observed(view, digests, path)
        if freshness != "matches-recorded-bytes":
            uncertain = True
        if (status in ("complete", "cancelled") and reported in ("released", "unclaimed")
                and not row and identity != task_id and freshness == "matches-recorded-bytes"):
            continue
        match = _match(record, scopes)
        agreement = _agrees(row, record, path)
        if not agreement or match == "unknown":
            uncertain = True
        if match == "no-direct-overlap" and identity != task_id and agreement and freshness == "matches-recorded-bytes":
            continue
        hold = execution_hold(record)
        overlap = record.get("overlap")
        overlap_state = overlap.get("state") if isinstance(overlap, dict) else None
        if (hold or status not in ("claimed", "active", "review", "merge-ready") or reported != "active"
                or overlap_state not in ("none", "compatible")):
            uncertain = True
        if (identity != task_id and match == "reported-overlap") or overlap_state in ("conflicting", "unresolved", "sequencing-required"):
            totals["overlaps"] += 1
        totals[freshness] += 1
        matched.append({"task": identity, "record": path, "scope": match, "index_agrees": agreement,
                        "input": freshness, "claim": reported if reported in ("active", "released", "expired") else "unverified",
                        "declared_overlap": overlap_state if overlap_state in ("none", "compatible", "conflicting", "unresolved", "sequencing-required") else "unverified",
                        "hold": hold, "recent_session_label": identity in active_sessions})
    if task_id and task_id not in records:
        uncertain = True
    matched.sort(key=lambda item: (item["task"] != task_id, item["scope"] != "reported-overlap", item["task"]))
    return {"state": "unverified" if uncertain else "compared", "overlaps": totals["overlaps"],
            "index_input": index_input, "counts": dict(totals), "selected": matched[:12],
            "omitted": max(0, len(matched) - 12)}


def review_claims_for(target, scopes, sessions, task_id):
    view = TargetRepositoryView(target.resolve())
    try:
        report = _claims(view, scopes, sessions, task_id)
        if view.finalize():
            raise ValueError("team inputs changed during review")
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        report = {"state": "unavailable", "overlaps": 0, "reason": str(exc)[:240]}
    return {**report, "authority": "none",
            "limitation": "Worktree versus recorded bytes only. No revision proof, liveness or lease verification. "
                          "Check stale or unverified claims with the owner; never infer release or take over."}
