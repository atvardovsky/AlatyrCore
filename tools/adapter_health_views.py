"""Bounded derived health views; no acceptance, repair or registry ownership."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from target_adapter_validation.context import TargetRepositoryView
from target_validation_support import is_target_relative_path, is_unresolved_value, parse_manifest


VERSION_PATHS = {"framework": "VERSION", "adapter_schema": "ADAPTER_SCHEMA_VERSION", "template": "TEMPLATE_VERSION"}


def tooling_comparison(view: TargetRepositoryView, source: Path) -> dict[str, Any]:
    producer = TargetRepositoryView(source.resolve())
    versions = {}
    for key, name in VERSION_PATHS.items():
        read = producer.read_bytes_result(producer.target / name, max_bytes=1024)
        try:
            value = read.value.decode("utf-8").strip() if read.value is not None else None
        except UnicodeError:
            value = None
        versions[key] = value if value and not is_unresolved_value(value) else None
    installed = {key: None for key in VERSION_PATHS}
    pin = None
    path = view.target / ".ai/alatyr.yaml"
    read = view.read_bytes_result(path, max_bytes=512 * 1024)
    if read.value is not None:
        try:
            manifest = parse_manifest(view.text_source(path))
        except (ValueError, UnicodeError):
            manifest = None
        if manifest is not None and not manifest.parse_failures:
            for key, location in (("framework", ("framework", "version")), ("adapter_schema", ("schema_version",)), ("template", ("framework", "template_version"))):
                scalar = manifest.scalars.get(location)
                installed[key] = scalar.value if scalar is not None and not is_unresolved_value(scalar.value) else None
            scalar = manifest.scalars.get(("framework", "source_commit")) or manifest.scalars.get(("framework", "baseline"))
            pin = scalar.value if scalar is not None else None
    known = all(value is not None for value in (*versions.values(), *installed.values()))
    state = ("same-declared-versions" if versions == installed else "different-tooling-baseline") if known else "unknown"
    from tooling_identity import tooling_identity
    identity = tooling_identity(producer, view, pin)
    if identity["revision_identity"] == "different-recorded-revision":
        state = "different-tooling-baseline"
    if identity["active_task_reader"]["state"] in {"unsupported-format", "invalid-contract"}:
        state = "incompatible-reader-contract"
    if producer.finalize():
        state = "unknown"
    return {"state": state, "producer_versions": versions, "installed_versions": installed,
            "producer_identity": identity,
            "installed_baseline": pin, "next_action": "assess-upgrade" if state == "different-tooling-baseline" else "inspect-findings",
            "acceptance_granted": False, "findings_waived": False,
            "limitation": "Versions, observed revision and selected reader format only, not complete installed/producer integrity or semantic compatibility. Unknown identity stays unverified; no findings are waived."}


def finding_groups(findings: list[dict[str, Any]], *, task_id: str | None = None,
                   by_input: bool = True) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    for index, item in enumerate(findings):
        details = item.get("details")
        details = details if isinstance(details, dict) else {}
        path, digest = finding_input(details) if by_input else (None, None)
        key = (item["level"], item["code"], path or item.get("path"), digest)
        group = groups.setdefault(key, {"level": key[0], "code": key[1], "path": key[2],
                                        "message": item["message"], "count": 0, "finding_indexes": [],
                                        "selected_task_count": 0})
        group["count"] += 1
        group["selected_task_count"] += int(task_id is not None and details.get("task_id") == task_id)
        group["finding_indexes"].append(index)
    return [group for group in groups.values() if group["selected_task_count"]] + [
        group for group in groups.values() if not group["selected_task_count"]]


def finding_input(details: dict) -> tuple[str | None, str | None]:
    # Use only structured bindings emitted by validators, not paths parsed from messages.
    for key in ("runtime_binding", "evidence_binding"):
        binding = details.get(key)
        if isinstance(binding, dict):
            path, digest = binding.get("path"), binding.get("sha256")
            if (isinstance(path, str) and is_target_relative_path(path)
                    and isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest)):
                return path, digest
    return None, None


def warning_changes(report: dict, baseline: dict) -> dict:
    """Advisory multiset comparison. A changed input is not unchanged evidence."""
    from collections import Counter
    from incident_planning import reconcile_findings

    def bindings(payload):
        counts = Counter()
        for item in payload["findings"]:
            if item["level"] != "warning":
                continue
            details = item.get("details", {})
            if not isinstance(details, dict):
                raise ValueError("invalid warning details")
            path, digest = finding_input(details)
            if path is None and ("runtime_binding" in details or "evidence_binding" in details):
                raise ValueError("invalid structured warning input")
            owner = details.get("task_id")
            if owner is not None and not isinstance(owner, str):
                raise ValueError("invalid warning task identity")
            counts[(item["code"], item.get("path"), item["message"], path, digest, owner)] += 1
        return counts

    unknown = {"state": "unknown", "limitation": "No comparable baseline. All current findings still apply."}
    if reconcile_findings(report, baseline)["state"] != "comparable":
        return unknown
    try:
        current, previous = bindings(report), bindings(baseline)
    except ValueError:
        return unknown
    return {"state": "comparable", "introduced": sum((current - previous).values()),
            "carried": sum((current & previous).values()), "not_observed": sum((previous - current).values()),
            "limitation": "Warning occurrences only. Absence does not prove repair; no finding is waived."}


def repair_plan(view: TargetRepositoryView, findings: list[dict[str, Any]]) -> dict[str, Any]:
    """Explain observed prerequisites without waiving or reclassifying findings."""
    # Prefer artifact bindings emitted by the canonical evidence resolver. A
    # valid model must not hide a missing or conflicting runtime projection.
    task_codes = {"ACTIVE_TASK_BINDING", "ACTIVE_TASK_DIGEST", "ACTIVE_TASK_REHYDRATION_REQUIRED"}
    steps = []
    step_ids = set()
    routed_tasks = set()
    for item in findings:
        details = item.get("details")
        if item["level"] != "error" or item["code"] not in task_codes or not isinstance(details, dict):
            continue
        binding = details.get("runtime_binding", details.get("evidence_binding"))
        task_id = details.get("task_id")
        if not isinstance(binding, dict) or not isinstance(task_id, str):
            continue
        path = binding.get("path")
        if not isinstance(path, str) or not is_target_relative_path(path):
            continue
        step_id = f"task-artifact:{task_id}:{path}"
        if step_id in step_ids:
            continue
        step_ids.add(step_id)
        routed_tasks.add(task_id)
        steps.append({"id": step_id, "kind": "prerequisite", "task_id": task_id,
                      "path": path, "expected_sha256": binding.get("sha256"),
                      "action": details["action"],
                      "requires": ["worktree-preflight", "current-scope-modify-authorization"],
                      "explanation": "Recover only exact reviewed evidence; inspect restore-task only with valid retained sources. Preserve conflicts and recheck freshness and authorization before work."})
    tasks = None
    if any(item["level"] == "error" and item["code"] in task_codes
           and not any(isinstance((item.get("details") or {}).get(key), dict) for key in ("runtime_binding", "evidence_binding")) for item in findings):
        index, _ = _overview_index(view, ".ai/assistant/active-tasks.json", "tasks")
        if index is not None:
            tasks = index["tasks"]
    if tasks is not None:
        from analysis_strategy_contract import MAX_PROBLEM_MODEL_FILE_BYTES, MAX_ACTIVE_PROJECTION_FILE_BYTES
        for task in tasks:
            if task.get("task_id") in routed_tasks:
                continue
            binding = task.get("problem_model")
            if task.get("state") != "active" or not isinstance(binding, dict) or not isinstance(binding.get("path"), str):
                continue
            relative = binding["path"]
            if not is_target_relative_path(relative):
                continue
            content = view.read_bytes_result(view.target / relative, max_bytes=MAX_PROBLEM_MODEL_FILE_BYTES)
            if content.value is not None and content.digest == binding.get("sha256"):
                continue
            witness = task.get("analysis_handoff")
            selected_recovery = any(item["code"] == "ACTIVE_TASK_REHYDRATION_REQUIRED" and item["message"].startswith(f"{task.get('task_id')}:") for item in findings)
            if content.value is None and isinstance(witness, dict) and not selected_recovery:
                retained = True
                for name, limit in (("model", MAX_PROBLEM_MODEL_FILE_BYTES), ("projection", MAX_ACTIVE_PROJECTION_FILE_BYTES)):
                    entry = witness.get(name)
                    path = entry.get("path") if isinstance(entry, dict) else None
                    if not isinstance(path, str) or not is_target_relative_path(path) or not path.startswith(f".ai/assistant/task-evidence/{task.get('task_id')}/"):
                        retained = False
                        break
                    raw = view.read_bytes_result(view.target / path, max_bytes=limit)
                    if raw.value is None or raw.digest != entry.get("sha256") or name == "model" and entry.get("sha256") != binding.get("sha256"):
                        retained = False
                        break
                if retained:
                    continue
            steps.append({"id": f"task-evidence:{task.get('task_id')}", "kind": "prerequisite",
                          "task_id": task.get("task_id"), "path": relative,
                          "expected_sha256": binding.get("sha256"),
                          "action": "reconcile-conflicting-evidence" if content.value is not None else "inspect-reviewed-handoff-for-restore" if isinstance(task.get("analysis_handoff"), dict) else "recover-exact-evidence",
                          "requires": ["worktree-preflight", "current-scope-modify-authorization"],
                          "explanation": "Recover only the registered bytes; another model version is not evidence recovery. Recheck freshness and authorization before work."})
    prerequisite_ids = [step["id"] for step in steps]
    grouped = finding_groups(findings, by_input=False)
    historical = [group for group in grouped if group["level"] != "error" and any(token in group["code"] for token in ("HISTORICAL", "SNAPSHOT"))]
    for group in grouped:
        if group["level"] != "error":
            continue
        steps.append({"id": f"finding:{group['finding_indexes'][0]}", "kind": "finding-review",
                      "code": group["code"], "path": group["path"],
                      "finding_indexes": group["finding_indexes"],
                      "requires": prerequisite_ids if group["code"] in task_codes else [],
                      "action": "revalidate-after-prerequisite-recovery" if group["code"] in task_codes else "inspect-canonical-owner",
                      "explanation": group["message"]})
    return {"state": "derived-guidance", "steps": steps,
            "historical_attention_groups": historical, "findings_preserved": len(findings),
            "acceptance_granted": False, "findings_waived": False,
            "limitation": "Observed binding prerequisites, not inferred domain causality; full findings and acceptance remain unchanged."}


def _overview_index(view: TargetRepositoryView, path: str, field: str) -> tuple[dict[str, Any] | None, str | None]:
    if not is_target_relative_path(path):
        return None, "owner path is unsafe"
    read = view.read_bytes_result(view.target / path, max_bytes=512 * 1024)
    if read.value is None:
        return None, "owner index is unavailable"
    result = view.read_json_result(view.target / path)
    data = result.value
    if result.error or not isinstance(data, dict) or not isinstance(data.get(field), list) or len(data[field]) > 128:
        return None, "owner index is malformed or exceeds 128 entries"
    if any(not isinstance(row, dict) for row in data[field]):
        return None, "owner index entries must be objects"
    return data, None


def work_overview(view: TargetRepositoryView) -> dict[str, Any]:
    task_path = ".ai/assistant/active-tasks.json"
    team_path = ".ai/assistant/team/active-work-index.json"
    manifest_path = view.target / ".ai/alatyr.yaml"
    routing_error = None
    if view.read_bytes_result(manifest_path, max_bytes=512 * 1024).value is not None:
        try:
            manifest = parse_manifest(view.text_source(manifest_path))
        except (ValueError, UnicodeError):
            manifest = None
        if manifest is None or manifest.parse_failures:
            routing_error = "team owner routing is unavailable from the malformed manifest"
        else:
            scalar = manifest.scalars.get(("team_collaboration", "active_work_index"))
            if scalar is not None:
                team_path = scalar.value
    tasks, task_error = _overview_index(view, task_path, "tasks")
    team, team_error = (None, routing_error) if routing_error else _overview_index(view, team_path, "entries")
    active = None
    if tasks is not None:
        from incident_planning import incident_frontier
        frontier = incident_frontier(tasks)
        if frontier["state"] == "derived":
            active = len(frontier["retained_active"])
        else:
            task_error = "task headers are invalid; active count is unknown"
    return {"state": "reported-owner-views", "authority": "none", "acceptance_granted": False,
            "analysis_tasks": {"path": task_path, "active_count": active, "diagnostic": task_error},
            "team_claims": {"path": team_path, "reported_entries": len(team["entries"]) if team is not None else None,
                            "recorded_at": team.get("generated_at") if team is not None and isinstance(team.get("generated_at"), str) and len(team["generated_at"]) <= 128 else None,
                            "freshness": "not-verified", "diagnostic": team_error},
            "sessions": {"state": "not-observed", "next_action": "cooperation-preflight"},
            "limitation": "Independent owners, not a merged registry. Empty team claims do not mean no active tasks; dates and headers do not establish current liveness or coordination."}
