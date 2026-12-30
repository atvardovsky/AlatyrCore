#!/usr/bin/env python3
"""Report compact read-only health for an installed Alatyr target adapter."""

from __future__ import annotations

import argparse
import json
import hashlib
from pathlib import Path
from typing import Any

from capability_catalog import parse_catalog, catalog_modules
from adapter_health_views import finding_groups, tooling_comparison, work_overview, repair_plan

from validate_target_adapter import (
    AdapterValidatorConfig,
    BLOCKING_WARNING_CODES,
    Validator,
    findings_payload,
    load_validator_config,
)


def build_capability_advisory(
    *,
    target: Path,
    framework_source: Path | None,
    required_capabilities: list[str] | None,
) -> dict[str, Any]:
    requested = sorted(set(required_capabilities or []))
    advisory: dict[str, Any] = {
        "requested": requested,
        "missing_from_installation": [],
        "available_in_source": [],
        "unknown_to_source": [],
        "blocking": False,
        "comparison_basis": "module-ids-only",
        "limitation": "Catalog membership does not establish current contracts, target adoption or exercised evidence.",
    }
    if framework_source is None:
        if requested:
            advisory["blocking"] = True
            advisory["source_catalog_error"] = (
                "--framework-source is required for capability comparison"
            )
        return advisory

    source_catalog = framework_source / "framework" / "capabilities.json"
    target_catalog = target / ".ai" / "framework" / "capabilities.json"
    from target_adapter_validation.context import TargetRepositoryView

    def inspect(root, path, label):
        view = TargetRepositoryView(root.absolute())
        try:
            item = view.read_bytes_result(path.absolute(), max_bytes=1024 * 1024)
            if item.value is not None and not view.finalize():
                return set(catalog_modules(parse_catalog(item.value)))
        except (OSError, ValueError, RecursionError):
            pass
        advisory[label + "_catalog_error"] = str(path)
        return set()

    source_ids = inspect(framework_source, source_catalog, "source")
    installed_ids = inspect(target, target_catalog, "installed")
    advisory["available_in_source"] = sorted(source_ids - installed_ids)
    advisory["missing_from_installation"] = sorted(
        (set(requested) & source_ids) - installed_ids
    )
    advisory["unknown_to_source"] = sorted(set(requested) - source_ids)
    advisory["blocking"] = bool(
        advisory["missing_from_installation"] or advisory["unknown_to_source"]
        or (requested and ("source_catalog_error" in advisory or "installed_catalog_error" in advisory))
    )
    return advisory


def health_payload(
    *,
    target: Path,
    framework_source: Path | None = None,
    validation_phase: str = "acceptance",
    allow_placeholders: bool = False,
    strict_warnings: bool = False,
    allow_local_paths: list[str] | None = None,
    config_path: Path | None = None,
    required_capabilities: list[str] | None = None,
    include_incident_frontier: bool = False,
    current_task_id: str | None = None,
    include_work_overview: bool = False,
    initialization_task: str | None = None,
    approval_records: list[Path] | None = None,
    change_packages: list[Path] | None = None,
    historical_evidence_index: Path | None = None,
) -> dict[str, Any]:
    phase = "migration-staging" if allow_placeholders else validation_phase
    config, config_findings = load_validator_config(target, config_path)
    validator = Validator(
        target,
        framework_source=framework_source,
        diff_ref=None,
        approval_records=approval_records or [],
        enforce_approval_scope=initialization_task is not None,
        change_packages=change_packages or [],
        enforce_change_package=False,
        migration_diff=None,
        allow_placeholders=allow_placeholders,
        allow_local_paths=allow_local_paths or [],
        config=config,
        initial_findings=config_findings,
        validation_phase=phase,
        approval_archive_mode="full" if initialization_task is not None else "changed",
        historical_evidence_index=historical_evidence_index,
    )
    readiness = None
    if initialization_task is not None:
        from initialization_readiness import initialization_readiness
        readiness = initialization_readiness(validator, initialization_task)
        findings = validator.findings
    else:
        findings = validator.run()
    task_view = None
    if current_task_id is not None and initialization_task is None:
        from current_task_view import current_task_view
        task_view = current_task_view(validator, current_task_id)
        if task_view["state"] == "unknown":
            validator.error("ACTIVE_TASK_BINDING", "selected task disposition is unavailable; inspect current_task diagnostics", ".ai/assistant/active-tasks.json")
    payload = findings_payload(
        findings,
        target=target.resolve(),
        strict_warnings=strict_warnings,
        validation_phase=phase,
        installation_state=validator.installation_state,
        phase_telemetry=validator.phase_telemetry,
        approval_archive_summary=validator.approval_archive_summary,
        git_evidence=validator.git,
        validation_scope="changed" if initialization_task is not None else "full",
    )
    advisory = build_capability_advisory(
        target=target,
        framework_source=framework_source,
        required_capabilities=required_capabilities,
    )
    payload["capability_advisory"] = advisory
    from lifecycle_policy import POLICY, MAX_INPUT_BYTES, enforcement_status
    from target_adapter_validation.context import TargetFileState, TargetRepositoryView
    guard_view = TargetRepositoryView(target.resolve())
    guard_read = guard_view.read_bytes_result(target.resolve() / POLICY, max_bytes=MAX_INPUT_BYTES)
    payload["guard_activation"] = enforcement_status(guard_read.value)
    from validation_lane_policy import POLICY as LANES, MAX_BYTES, readiness as test_readiness
    test_read = guard_view.read_bytes_result(target.resolve() / ".ai/project/testing/test-first-policy.json",
                                             max_bytes=MAX_INPUT_BYTES)
    lane_read = (guard_view.read_bytes_result(target.resolve() / LANES, max_bytes=MAX_BYTES)
                 if test_read.value is not None else None)
    payload["validation_safety"] = test_readiness(test_read.value, lane_read.value if lane_read else None)
    if (guard_read.error and guard_read.status.state != TargetFileState.MISSING) or guard_view.finalize():
        payload["guard_activation"].update(state="unknown", diagnostic="Lifecycle policy is unreadable or changed during inspection.")
        payload["validation_safety"]["state"] = "unknown"
    if test_read.error and test_read.status.state != TargetFileState.MISSING:
        payload["validation_safety"]["state"] = "unknown"
    payload["checkout_context"] = validator.git.checkout_context()
    if readiness is not None:
        payload["initialization_readiness"] = readiness
        payload["exit_code"] = max(payload["exit_code"], int(readiness["state"] == "blocked"))
        if payload["exit_code"]:
            readiness["state"] = "blocked"
        payload["placeholder_validation"]["acceptance_eligible"] = False
    payload["repair_plan"] = repair_plan(validator.context, payload.get("findings", []))
    payload["tooling_comparison"] = tooling_comparison(validator.context, Path(__file__).resolve().parents[1])
    manifest_read = validator.context.read_bytes_result(target.resolve() / ".ai/alatyr.yaml", max_bytes=256 * 1024)
    payload["adapter_applicability"] = {
        "state": "not-detected" if manifest_read.status.state == TargetFileState.MISSING else
                 "adapter-present" if manifest_read.value is not None else "unverified",
        "guard_state": payload["guard_activation"]["state"],
        "validation_safety": payload["validation_safety"]["state"],
        "tooling_baseline": payload["tooling_comparison"]["state"],
        "scope": "current-worktree-only", "automatic_activation": False,
        "limitation": "Missing support does not prove intentional exclusion; disabled guards do not disable the whole adapter. Confirm target-owned branch/mode intent; never copy another worktree's adapter implicitly."}
    if include_work_overview:
        payload["work_overview"] = work_overview(validator.context)
    if task_view is not None:
        payload["current_task"] = task_view
    if include_incident_frontier:
        from incident_planning import incident_frontier
        path = validator.target_path(".ai/assistant/active-tasks.json")
        read = validator.context.read_bytes_result(path, max_bytes=512 * 1024)
        try:
            index = json.loads(read.value) if read.value is not None else None
        except (ValueError, UnicodeError, RecursionError):
            index = None
        payload["incident_frontier"] = incident_frontier(index)
        payload["incident_frontier"]["index_sha256"] = hashlib.sha256(read.value).hexdigest() if read.value is not None else None
    if advisory["blocking"]:
        payload.setdefault("adapter_health", {})["state"] = "blocked"
        placeholder = payload.setdefault("placeholder_validation", {})
        placeholder["acceptance_eligible"] = False
        blockers = placeholder.setdefault("acceptance_blockers", [])
        blockers.append("required capability is unavailable in the installed adapter")
        payload["exit_code"] = 1
    return payload


def _baseline(path: Path) -> dict:
    from cli_inputs import json_object
    from target_adapter_validation.context import TargetRepositoryView
    view = TargetRepositoryView(path.parent.resolve())
    read = view.read_bytes_result(view.target / path.name, max_bytes=16 * 1024 * 1024)
    if read.value is None or view.finalize():
        raise ValueError("baseline must be a stable regular report of at most 16 MiB")
    return json_object(read.value, "baseline report")


def finding_line(finding: dict[str, Any]) -> str:
    code = finding.get("code", "<unknown>")
    message = finding.get("message", "")
    path = finding.get("path")
    suffix = f" [{path}]" if path else ""
    return f"- {code}: {message}{suffix}"


def render_text(payload: dict[str, Any], *, mode: str = "doctor") -> str:
    health = payload.get("adapter_health", {})
    layers = payload.get("health_layers", {})
    evidence = payload.get("evidence", {})
    counts = payload.get("counts", {})
    placeholder = payload.get("placeholder_validation", {})
    findings = [
        item for item in payload.get("findings", []) if isinstance(item, dict)
    ]
    blocking, attention = [], []
    for item in findings:
        level = item.get("level")
        if level == "error" or (level == "warning" and item.get("code") in BLOCKING_WARNING_CODES):
            blocking.append(item)
        elif level == "warning":
            attention.append(item)
    current_task = payload.get("current_task")
    task_id = current_task.get("task_id") if isinstance(current_task, dict) else None
    repairs = health.get("repair_operations") or []
    advisory = payload.get("capability_advisory", {})
    accepted = placeholder.get("acceptance_eligible") is True

    def display(value: Any) -> str:
        return str(value) if value not in {None, ""} else "unavailable"

    lines = [
        f"Alatyr adapter health: {display(health.get('state'))}",
        "Guard activation: " + display(payload.get("guard_activation", {}).get("state")) + "; configuration is not verified interception",
        "Test discovery and cleanup: " + display(payload.get("validation_safety", {}).get("state"))
        + "; required for guarded tests, not automatic shell interception",
        f"Installation state: {display(payload.get('installation_state'))}",
        "Adapter applicability: " + display(payload.get("adapter_applicability", {}).get("state")) + "; current worktree only",
        (
            "Health layers: "
            f"installation={display(layers.get('installation', {}).get('state'))} "
            f"support={display(layers.get('support', {}).get('state'))} "
            f"current_change={display(layers.get('current_change', {}).get('state'))}"
        ),
        f"Validation phase: {display(payload.get('validation_phase'))}",
        f"Acceptance eligible: {'yes' if accepted else 'no'}",
        f"Evidence basis: {display(evidence.get('basis'))}",
        f"Observed revision: {display(evidence.get('observed_revision'))}",
        f"Observed branch: {display(evidence.get('observed_branch'))}",
        f"Historical approval blockers: {layers.get('approval_archive', {}).get('blocking_findings', 0)} (separate from selected change)",
        (
            "Findings: "
            f"errors={counts.get('errors', 0)} "
            f"blocking_warnings={counts.get('blocking_warnings', 0)} "
            f"warnings={counts.get('warnings', 0)} "
            f"info={counts.get('info', 0)}"
        ),
        (
            "Repair operations: "
            + (
                ", ".join(repairs[:3])
                if repairs and mode == "doctor"
                else "run doctor for prioritized repair routes"
                if repairs
                else "none"
            )
        ),
        "Automatic repair performed: false",
    ]
    comparison = payload.get("tooling_comparison")
    readiness = payload.get("initialization_readiness")
    if isinstance(readiness, dict):
        lines.append("Initialization readiness: " + readiness["state"] + "; not authorization or acceptance")
        architecture = readiness["architecture"]
        lines.append("Related architecture reviews: " + str(len(architecture.get("routes", {}))) + "; distinct stale input groups: " + str(len(architecture.get("input_groups", []))))
    checkout = payload.get("checkout_context")
    if isinstance(checkout, dict):
        lines.append("Checkout: " + str(checkout["root"]) + " (" + str(checkout["worktree"]) + ")")
        tracking = checkout["tracking"]
        lines.append("Tracking: " + str(tracking["ref"]) + "; ahead=" + str(tracking["ahead"]) + "; behind=" + str(tracking["behind"]) + " (local refs only; not authority)")
    if isinstance(comparison, dict):
        lines.append("Tooling baseline: " + comparison["state"])
        copy = comparison.get("producer_identity", {}).get("point_keeper_copy")
        if copy is not None and copy["state"] != "same-bytes":
            lines.append("Point-keeper copy: " + copy["state"] + "; review provenance before relying on it.")
        lines.append("Producer versions: " + json.dumps(comparison["producer_versions"], sort_keys=True))
        lines.append("Installed versions: " + json.dumps(comparison["installed_versions"], sort_keys=True))
        if comparison["state"] == "different-tooling-baseline":
            lines.append("Next: assess-upgrade; migration comparison does not prove corruption of the installed baseline. Existing findings still apply.")
    missing = advisory.get("missing_from_installation") or []
    unknown = advisory.get("unknown_to_source") or []
    available = advisory.get("available_in_source") or []
    if missing:
        lines.append("Required capabilities missing from installation: " + ", ".join(missing))
    if unknown:
        lines.append("Unknown required capabilities: " + ", ".join(unknown))
    if available and mode == "doctor":
        lines.append("Capabilities available after assessment/update: " + ", ".join(available))
    limitation = evidence.get("limitation")
    if isinstance(limitation, str) and limitation:
        lines.append(f"Limitation: {limitation}")
    frontier = payload.get("incident_frontier")
    if isinstance(frontier, dict):
        lines.append("Incident frontier: " + str(frontier.get("state", "unknown")))
        lines.append("Active tasks retained: " + str(len(frontier.get("retained_active", []))))
        lines.append("Frontier task IDs: " + ", ".join(frontier.get("frontier", [])[:4]))
        lines.append("Retained active ancestor IDs: " + ", ".join(frontier.get("active_ancestor_ids", [])[:4]))
        lines.append("Declared failed gates: " + ", ".join(frontier.get("declared_failed_gates", [])[:4]))
        lines.extend("Frontier issue: " + str(error)[:480] for error in frontier.get("errors", [])[:2])
        lines.append("Frontier is navigation only; all ancestor duties and canonical checks remain.")
    current = payload.get("current_task")
    if current is not None:
        lines.extend(["", "Selected task: " + str(current["task_id"]),
                      "Disposition: " + current["state"] + " (not acceptance)"])
        runtime = current.get("runtime_readiness")
        if isinstance(runtime, dict):
            lines.append("Selected runtime: " + runtime["state"] + " (not execution permission)")
        if "selected_context" in current:
            lines.append("Selected context: " + current["selected_context"]["state"] + " (bound references only)")
        if "delivery" in current:
            lines.append("Recorded delivery: " + json.dumps(current["delivery"], sort_keys=True))
        outcome = current.get("incident_outcome")
        if isinstance(outcome, dict):
            original = outcome.get("original_case")
            lines.append("Original incident outcome: " + outcome["state"])
            if isinstance(original, dict):
                lines.append("Original expected outcome: " + original["expected_outcome"])
                lines.append("Original case source: " + original["source_ref"])
            lines.append("Component passes do not establish original-outcome acceptance.")
        readiness = current.get("execution_readiness", {})
        focus = current.get("execution_focus", {})
        if focus:
            lines.append("Execution focus: " + focus["state"] + " (not authorization)")
            lines.extend("Re-anchor: " + row["reason"] for row in focus.get("reanchor_signals", []))
            action = focus.get("next_action")
            if action is not None:
                lines.append("Proposed obligation: " + action["obligation_id"])
                lines.append("Completion condition: " + action["completion_condition"])
            if focus.get("recovery"):
                lines.append("Focus recovery: " + focus["recovery"])
        lines.append("Declared ready obligations: " + ", ".join(readiness.get("ready", [])))
        controls = current.get("incident_controls", {})
        lines.append("Repair review: " + controls.get("adoption", "unknown") + "; evidence: " + current["repair_evidence"]["state"])
        lines.extend("- " + item for item in current["diagnostics"][:8])
        preflight = current.get("repair_preflight")
        if isinstance(preflight, dict):
            lines.append("Related repair preflight: " + preflight["state"])
            lines.append("Next incident action: " + preflight["next_action"])
            if preflight.get("recovery_guidance"):
                lines.append("Captured requirement recovery: " + preflight["recovery_guidance"])
    overview = payload.get("work_overview")
    if isinstance(overview, dict):
        lines.append("Active analysis tasks: " + str(overview["analysis_tasks"]["active_count"]))
        lines.append("Reported team claims: " + str(overview["team_claims"]["reported_entries"]) + " (freshness not verified)")
        lines.append(overview["limitation"])
    delta = payload.get("warning_changes")
    if delta is not None:
        if delta["state"] == "comparable":
            lines.append(f"Warning occurrences: {delta['introduced']} new, {delta['carried']} carried, "
                         f"{delta['not_observed']} no longer observed (not proof of repair; none waived)")
        else:
            lines.append("Warning changes: unknown; check report compatibility. No warnings waived.")
    if mode == "status" and findings:
        lines.append("Finding details: run doctor for prioritized findings")
        return "\n".join(lines) + "\n"

    if blocking:
        lines.append("")
        lines.append("Blocking findings:")
        groups = finding_groups(blocking, task_id=task_id)
        lines.extend(finding_line(item) + (f" ({item['count']} findings; full details in JSON)" if item["count"] > 1 else "") for item in groups[:5])
        if len(groups) > 5:
            lines.append(f"Additional blocking groups: {len(groups) - 5}")
    plan = payload.get("repair_plan", {})
    prerequisites = [step for step in plan.get("steps", []) if step.get("kind") == "prerequisite"]
    if prerequisites:
        lines.append("")
        lines.append("Evidence prerequisites (before revalidation):")
        for step in prerequisites[:3]:
            lines.append(f"- {step['action']}: task {step['task_id']} [{step['path']}]; preserve exact digest {step['expected_sha256']}")
        if len(prerequisites) > 3:
            lines.append(f"Additional prerequisite steps in JSON: {len(prerequisites) - 3}")
    if attention:
        lines.append("")
        lines.append("Attention findings:")
        groups = finding_groups(attention, task_id=task_id)
        lines.extend(finding_line(item) + (f" ({item['count']} findings; full details in JSON)" if item["count"] > 1 else "") for item in groups[:5])
        if len(groups) > 5:
            lines.append(f"Additional attention groups: {len(groups) - 5}")
    if len(blocking) + len(attention) < len(findings):
        hidden = len(findings) - len(blocking) - len(attention)
        lines.append(f"Additional non-blocking findings: {hidden}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--framework-source", type=Path)
    parser.add_argument(
        "--validation-phase",
        choices=["acceptance", "migration-staging"],
        default="acceptance",
    )
    parser.add_argument(
        "--allow-placeholders",
        action="store_true",
        help="Compatibility alias for --validation-phase migration-staging.",
    )
    parser.add_argument("--allow-local-path", action="append", default=[])
    parser.add_argument("--strict-warnings", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--required-capability",
        action="append",
        default=[],
        help="Capability required by the current task; repeat as needed.",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--triage", action="store_true", help="Status only: sample bounded owner indexes, not full validation or acceptance.")
    parser.add_argument("--incident-frontier", action="store_true", help="Include an advisory bounded task-header view; does not narrow validation.")
    parser.add_argument("--current-task", help="Exact registered task ID for bound disposition and control adoption; never acceptance.")
    parser.add_argument("--initialization", action="store_true", help="Inspect registered prerequisites before large-task execution; requires --current-task and never grants acceptance.")
    parser.add_argument("--approval-record", type=Path, action="append", default=[])
    parser.add_argument("--change-package", type=Path, action="append", default=[])
    parser.add_argument("--historical-evidence-index", type=Path)
    parser.add_argument("--work-overview", action="store_true", help="Show bounded independent task/team owner views, not liveness or acceptance.")
    parser.add_argument(
        "--mode",
        choices=["status", "doctor"],
        default="doctor",
        help="status emits compact health only; doctor includes repair routes and findings.",
    )
    comparison = parser.add_mutually_exclusive_group()
    comparison.add_argument("--comparison-snapshot", action="store_true",
                            help="Bind a default health JSON report for later comparison.")
    comparison.add_argument("--baseline-validation-report", type=Path,
                            help="Compare warnings with an earlier snapshot; never waive findings.")
    args = parser.parse_args()
    compare = args.comparison_snapshot or args.baseline_validation_report is not None
    if compare and (args.triage or args.initialization or args.config or args.allow_local_path
                    or args.required_capability or args.current_task or args.historical_evidence_index
                    or args.framework_source or args.change_package or args.approval_record):
        parser.error("comparison requires ordinary health checks with default validation inputs")
    if args.comparison_snapshot and not args.json:
        parser.error("--comparison-snapshot requires --json")
    if args.triage:
        if (args.mode != "status" or args.validation_phase != "acceptance" or args.allow_placeholders
                or args.allow_local_path or args.strict_warnings or args.config or args.required_capability
                or args.incident_frontier or args.current_task or args.initialization or args.approval_record
                or args.change_package or args.historical_evidence_index or args.work_overview):
            parser.error("--triage is only for status without validation or additional diagnostic selections")
        from support_triage import triage
        preview = triage(args.target.resolve(), args.framework_source or Path(__file__).resolve().parents[1])
        if args.json:
            print(json.dumps(preview, indent=2))
        else:
            print("Triage only (not validated):", preview["state"])
            for name, value in preview["observations"].items():
                shown = json.dumps(value, ensure_ascii=True) if isinstance(value, str) else value
                print(f"{name}: {shown if shown is not None else 'unknown'}")
            print(preview["next_action"])
        return 2 if preview["state"] == "unavailable" else 0
    if args.initialization and (not args.current_task or args.allow_placeholders or args.validation_phase != "acceptance"):
        parser.error("--initialization requires --current-task and resolved acceptance-mode inputs")
    if not args.initialization and (args.approval_record or args.change_package):
        parser.error("explicit approval/package selections require --initialization")

    if compare:
        from plan_target_upgrade import comparison_context
        producer = Path(__file__).resolve().parents[1]
        checkout = args.target.resolve()
        try:
            baseline = _baseline(args.baseline_validation_report) if args.baseline_validation_report else None
        except (ValueError, OSError, RecursionError, RuntimeError) as exc:
            parser.error(str(exc))
        before = comparison_context(producer, checkout)
    payload = health_payload(
        target=args.target,
        framework_source=args.framework_source,
        validation_phase=args.validation_phase,
        allow_placeholders=args.allow_placeholders,
        strict_warnings=args.strict_warnings,
        allow_local_paths=args.allow_local_path,
        config_path=args.config,
        required_capabilities=args.required_capability,
        include_incident_frontier=args.incident_frontier,
        current_task_id=args.current_task,
        include_work_overview=args.work_overview,
        initialization_task=args.current_task if args.initialization else None,
        approval_records=args.approval_record,
        change_packages=args.change_package,
        historical_evidence_index=args.historical_evidence_index,
    )
    if compare:
        payload["comparison_context"] = before if before and before == comparison_context(producer, checkout) else {}
        if baseline is not None:
            from adapter_health_views import warning_changes
            payload["warning_changes"] = warning_changes(payload, baseline)
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_text(payload, mode=args.mode), end="")
    return int(payload.get("exit_code", 1))


if __name__ == "__main__":
    raise SystemExit(main())
