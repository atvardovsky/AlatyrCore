#!/usr/bin/env python3
"""Read bounded worktree prerequisites before task work; not adapter acceptance."""

from __future__ import annotations

import argparse
import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path

from adapter_health_views import tooling_comparison
from target_adapter_validation.context import TargetRepositoryView
from target_adapter_validation.worktree_routing import branch_policy, current_branch, literal_branch_ref, routing_issues
from task_evidence_contract import task_schema
from target_validation_support import GitEvidenceView, is_target_relative_path
from yaml_support import safe_load
from yaml import YAMLError
from analysis_strategy_contract import MAX_PROBLEM_MODEL_FILE_BYTES, MAX_ACTIVE_PROJECTION_FILE_BYTES

ROOT = Path(__file__).resolve().parents[1]
INDEX = ".ai/assistant/active-tasks.json"


def repair_prerequisites(view: TargetRepositoryView, model: dict) -> list[str]:
    from test_execution_contract import REPAIR_OBLIGATION, REPAIR_POLICY, repair_review_capture_failures, policy_projection_failures
    obligations = model.get("proof_obligations")
    if not isinstance(obligations, list) or any(not isinstance(row, dict) for row in obligations):
        return ["selected model proof obligations are malformed"]
    if not any(row.get("id") == REPAIR_OBLIGATION for row in obligations):
        return []
    if not isinstance(model.get("incident"), dict):
        return ["captured repair review requires a valid incident identity"]
    bounded = view.read_bytes_result(view.target / REPAIR_POLICY, max_bytes=512 * 1024)
    if bounded.value is None:
        return ["repair-review policy is missing, escaped or oversized"]
    policy = view.read_json_result(view.target / REPAIR_POLICY)
    failures = repair_review_capture_failures(model, None if policy.error else policy.value)
    if failures:
        return failures
    owner = policy.value["execution_contract"]["canonical_policy"]
    if owner != REPAIR_POLICY:
        bounded = view.read_bytes_result(view.target / owner, max_bytes=512 * 1024)
        if bounded.value is None:
            return ["repair-review canonical policy is missing, escaped or oversized"]
        canonical = view.read_json_result(view.target / owner)
        if canonical.error:
            return ["repair-review canonical policy is unavailable"]
        return policy_projection_failures(policy.value, canonical.value)
    return []


def bound_bytes(view: TargetRepositoryView, binding: dict, *, limit: int = MAX_PROBLEM_MODEL_FILE_BYTES) -> tuple[bytes | None, str]:
    path = binding.get("path")
    if not isinstance(path, str) or not is_target_relative_path(path):
        return None, "unsafe"
    try:
        result = view.read_bytes_result(view.target / path, max_bytes=limit)
    except (OSError, ValueError):
        return None, "unavailable"
    if result.value is None:
        return None, "missing" if result.status.state.value == "missing" else "unavailable"
    if hashlib.sha256(result.value).hexdigest() != binding.get("sha256"):
        return result.value, "conflict"
    return result.value, "bound"


def _takeover_view(target, view, task_id, session_uid):
    from team_task_control import read_team_tasks, takeover_tasks
    from session_presence_store import operate

    selected = takeover_tasks(read_team_tasks(view), task_id)
    scopes = ["path:" + row["record"] for row in selected if "record" in row and len(row["record"]) <= 115]
    peers = operate(target, "status", session_uid=session_uid, scope=scopes if 0 < len(scopes) <= 8 else None)
    coordination = peers.get("coordination") or {}
    return {"tasks": selected, "selected_task_id": task_id,
            "peer_observation": {key: coordination.get(key) for key in
                                 ("reported_overlaps", "unknown_scope_peers", "same_worktree_uncertain")},
            "peer_observation_available": peers.get("enabled") is True,
            "admission_state": "fresh-client-admission-required",
            "next_action": "review current request and ownership before any launch"}


def checkout_roles(target: Path, manifest: dict, manifest_sha: str | None, publication_ref: str | None) -> dict:
    from inspect_branch_parity import resolve

    def observe(ref, role):
        if not ref:
            return {"ref": None, "revision": None, "state": "not-selected"}
        try:
            if ref != "HEAD" and not literal_branch_ref(target, ref):
                raise ValueError("not a literal branch ref")
            revision = resolve(target, ref, role)
        except ValueError:
            revision = None
        return {"ref": ref, "revision": revision, "state": "observed-locally" if revision else "unavailable"}

    canonical = branch_policy(manifest).get("alatyr_development_branch")
    policy = observe(f"refs/heads/{canonical}" if isinstance(canonical, str) and canonical else None, "policy")
    return {"policy_source": {"working_manifest": ".ai/alatyr.yaml" if manifest_sha else None,
                              "manifest_sha256": manifest_sha, "declared_branch": policy,
                              "matches_committed_policy": "not-checked"},
            "execution_checkout": {"root": str(target), "branch": current_branch(target) or None,
                                   **observe("HEAD", "execution")},
            "publication_destination": observe(publication_ref, "publication"),
            "live_remote_verified": False, "authority": "none"}


def readiness(target: Path, source: Path | None = None, task_id: str | None = None,
              *, allow_detached: bool = False, takeover: bool = False,
              session_uid: str | None = None, full_inventory: bool = False,
              show_roles: bool = False, publication_ref: str | None = None) -> dict:
    target = target.resolve()
    view = TargetRepositoryView(target)
    issues = []
    takeover_view = None
    selected_ids = set()
    if takeover and not task_id:
        raise ValueError("takeover requires an explicit task ID")
    if takeover and full_inventory:
        raise ValueError("takeover and full inventory cannot be combined")
    manifest_data: dict = {}
    manifest_sha = None
    source_path = None
    state_path = ".ai/assistant/installation-state.json"
    accepted = False
    baseline = {"state": "not-observed"}
    bindings = []

    def blocked() -> bool:
        return any(issue.get("blocking", True) for issue in issues)

    def finish(inventory_scope: str) -> dict:
        roles = checkout_roles(target, manifest_data, manifest_sha, publication_ref) if show_roles or publication_ref else None
        if view.finalize():
            issues.append({"code": "WORKTREE_INPUT_MUTATED", "path": ".ai/",
                           "next_action": "recheck changed prerequisite inputs before continuing"})
        return {"schema_version": 1, "report_kind": "alatyr-worktree-readiness",
                "state": "blocked" if blocked() else "ready-for-context-review",
                "source": str(source_path) if source_path is not None else None,
                "baseline": baseline, "task_bindings": bindings, "issues": issues,
                "task_inventory_scope": inventory_scope,
                **({"checkout_roles": roles} if roles is not None else {}),
                **({"takeover": takeover_view} if takeover else {}),
                "authorization_granted": False, "acceptance_granted": False,
                "limitation": "Prerequisite identities only, not content integrity, semantic readiness, permission or full adapter validation."}
    try:
        manifest = view.read_bytes_result(target / ".ai/alatyr.yaml", max_bytes=512 * 1024)
        data = safe_load(manifest.value.decode("utf-8")) if manifest.value is not None else None
        manifest_data = data if isinstance(data, dict) else {}
        manifest_sha = manifest.digest if isinstance(data, dict) else None
        installation = data.get("installation") if isinstance(data, dict) else None
        route = installation.get("state_record") if isinstance(installation, dict) else None
        if isinstance(route, str) and is_target_relative_path(route):
            state_path = route
            bounded = view.read_bytes_result(target / route, max_bytes=512 * 1024)
            state = view.read_json_result(target / route) if bounded.value is not None else None
            accepted = (installation.get("state") == "accepted" and state is not None and not state.error
                        and isinstance(state.value, dict) and state.value.get("current_state") == "accepted")
    except (OSError, UnicodeError, ValueError, YAMLError):
        pass
    for issue in routing_issues(
        target, manifest_data, acceptance=False, allow_detached=allow_detached
    ):
        issues.append(
            {
                "code": issue["code"],
                "path": issue["path"],
                "next_action": issue["message"],
                "blocking": issue["blocking"],
                **({"destination": issue["destination"]} if "destination" in issue else {}),
            }
        )
    if blocked() and not full_inventory:
        if takeover:
            takeover_view = {"state": "worktree-route-required", "selected_task_id": task_id, "tasks": [],
                             "admission_state": "fresh-client-admission-required"}
        return finish("not-checked")
    try:
        resolver = runpy.run_path(str(ROOT / "templates/target/.ai/assistant/tools/alatyr_delegate.py"))["resolve_source"]
        source_path = resolver(target, source)
        baseline = tooling_comparison(view, source_path)
        if baseline["state"] != "same-declared-versions":
            issues.append({"code": "WORKTREE_BASELINE", "path": ".ai/alatyr.yaml", "next_action": "assess-upgrade; do not use mismatched source tools for target writes"})
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        baseline = {"state": "unknown"}
        issues.append({"code": "WORKTREE_SOURCE", "path": ".ai/local/framework-source", "next_action": str(exc)})
    if takeover:
        takeover_view = _takeover_view(target, view, task_id, session_uid)
        selected = takeover_view["tasks"]
        selected_ids = {task_id, *(row["task_id"] for row in selected)}
        issues.extend({"code": "WORKTREE_TAKEOVER_HOLD", "task_id": row["task_id"],
                       "path": row.get("record"), "next_action": row["next_action"]}
                      for row in selected if row["hold"])
    if not accepted:
        issues.append({"code": "WORKTREE_INSTALLATION", "path": state_path, "next_action": "inspect installation state; finish or repair the target update"})
    # Keep explicit diagnostic inventory and selected takeover available, but
    # do not walk task history just to confirm an already blocked preflight.
    selected_inventory = task_id is not None and not full_inventory
    if blocked() and not (selected_inventory or full_inventory or takeover):
        return finish("not-checked")
    raw = view.read_bytes_result(target / INDEX, max_bytes=512 * 1024)
    tasks = None
    if raw.value is not None:
        try:
            index = json.loads(raw.value)
            if task_schema("active-task-index").is_valid(index):
                tasks = index["tasks"]
        except (ValueError, UnicodeError, RecursionError):
            pass
    if tasks is None or len({task["task_id"] for task in tasks}) != len(tasks):
        issues.append({"code": "WORKTREE_TASK_INDEX", "path": INDEX, "next_action": "repair the registered task index"})
    else:
        if task_id is not None and not any(task["task_id"] == task_id for task in tasks):
            issues.append({"code": "WORKTREE_TASK_UNREGISTERED", "path": INDEX, "task_id": task_id, "next_action": "register the selected task explicitly"})
        for task in tasks:
            if (takeover and task["task_id"] not in selected_ids
                    or selected_inventory and not takeover and task["task_id"] != task_id):
                continue
            binding = task["problem_model"]
            if task["state"] == "historical-evidence-missing":
                from historical_task_evidence import load_loss_disposition
                try:
                    loss = load_loss_disposition(view, GitEvidenceView(target), task, tasks)
                    bindings.append({"task_id": task["task_id"], "path": binding["path"],
                                     "state": "historical-evidence-missing", "resumable": False,
                                     "unresolved_outcomes": loss["unresolved_outcomes"]})
                    if task_id == task["task_id"]:
                        issues.append({"code": "WORKTREE_TASK_EVIDENCE_LOST", "task_id": task_id, "path": INDEX,
                                       "next_action": "not resumable; recover and review original evidence or authorize a new independent task"})
                except (OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError) as exc:
                    issues.append({"code": "WORKTREE_TASK_EVIDENCE_LOSS_INVALID", "task_id": task["task_id"],
                                   "path": INDEX, "next_action": str(exc)})
                continue
            if task["state"] != "active" or binding is None:
                continue
            current, runtime_state = bound_bytes(view, binding)
            witness = task.get("analysis_handoff")
            retained = {}
            if isinstance(witness, dict):
                for name in ("model", "projection"):
                    entry = witness[name]
                    raw, status = bound_bytes(view, entry, limit=MAX_PROBLEM_MODEL_FILE_BYTES if name == "model" else MAX_ACTIVE_PROJECTION_FILE_BYTES)
                    valid = (status == "bound" and entry["path"].startswith(f".ai/assistant/task-evidence/{task['task_id']}/")
                             and (name != "model" or entry["sha256"] == binding["sha256"]))
                    if valid:
                        retained[name] = raw
                    else:
                        issues.append({"code": "WORKTREE_HANDOFF_EVIDENCE", "task_id": task["task_id"], "path": entry["path"],
                                       "next_action": "recover exact reviewed handoff evidence; do not restore from missing or conflicting bytes"})
            foreign_retained = runtime_state == "missing" and task_id != task["task_id"] and len(retained) == 2
            present = runtime_state == "bound" or foreign_retained
            item = {"task_id": task["task_id"], "path": binding["path"],
                    "state": "retained-bound" if foreign_retained else "runtime-bound" if present else "recovery-required"}
            bindings.append(item)
            if not present:
                action = ("restore-task from the reviewed analysis_handoff, then recheck" if runtime_state == "missing" and len(retained) == 2
                          else "preserve and reconcile conflicting runtime evidence" if runtime_state == "conflict"
                          else "recover exact original bytes; do not copy a different model or retire the task")
                issues.append({"code": "WORKTREE_TASK_EVIDENCE", **item, "next_action": action})
            raw_model = current if runtime_state == "bound" else retained.get("model")
            if raw_model is None:
                continue
            try:
                model = json.loads(raw_model)
                if task_id == task["task_id"] and isinstance(model, dict):
                    for failure in repair_prerequisites(view, model):
                        issues.append({"code": "WORKTREE_OPTIONAL_PREREQUISITE", "task_id": task_id,
                                       "path": ".ai/project/testing/test-first-policy.json",
                                       "reason": failure,
                                       "next_action": "reconcile policy adoption with the owner before implementation; preserve captured obligations and evidence"})
                route = model.get("active_projection") if isinstance(model, dict) else None
                relative = route.get("path") if isinstance(route, dict) else None
                if not isinstance(relative, str) or not is_target_relative_path(relative):
                    raise ValueError("active projection route is unavailable")
                projection = view.read_bytes_result(target / relative, max_bytes=MAX_ACTIVE_PROJECTION_FILE_BYTES)
                expected = witness["projection"]["sha256"] if isinstance(witness, dict) else None
                if projection.value is None:
                    if not foreign_retained:
                        raise ValueError("active runtime projection is unavailable; restore exact handoff bytes or recover original evidence")
                elif expected is not None:
                    if hashlib.sha256(projection.value).hexdigest() != expected:
                        raise ValueError("preserve and reconcile conflicting runtime projection")
                else:
                    value = json.loads(projection.value)
                    source = value.get("source_model") if isinstance(value, dict) else None
                    if not isinstance(source, dict) or source.get("path") != binding["path"] or source.get("sha256") != binding["sha256"]:
                        raise ValueError("active projection source binding differs")
            except (OSError, ValueError, UnicodeError, RecursionError) as exc:
                issues.append({"code": "WORKTREE_TASK_PROJECTION", "task_id": task["task_id"], "path": binding["path"], "next_action": str(exc)})
    return finish("selected" if selected_inventory or takeover else "all")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--framework-source", type=Path)
    parser.add_argument("--task-id")
    parser.add_argument("--require-ready", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--takeover", action="store_true", help="Inspect a selected task handoff without adopting authority.")
    mode.add_argument("--full-inventory", action="store_true", help="Inspect task bindings even when prerequisites are blocked.")
    parser.add_argument("--session-uid")
    parser.add_argument("--checkout-roles", action="store_true", help="Show separate local policy, execution and publication identities.")
    parser.add_argument("--publication-ref", help="Observe an explicit local branch or remote-tracking ref; never fetch.")
    parser.add_argument(
        "--allow-detached",
        action="store_true",
        help="allow a detached release/tag checkout when the development branch is configured",
    )
    args = parser.parse_args()
    try:
        if args.publication_ref is not None and not literal_branch_ref(args.target, args.publication_ref):
            raise ValueError("publication ref must be a literal full local branch or remote-tracking ref")
        report = readiness(
            args.target, args.framework_source, args.task_id,
            allow_detached=args.allow_detached, takeover=args.takeover, session_uid=args.session_uid,
            full_inventory=args.full_inventory, show_roles=args.checkout_roles, publication_ref=args.publication_ref,
        )
        print(json.dumps(report, indent=2))
        return 1 if args.require_ready and report["state"] != "ready-for-context-review" else 0
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
