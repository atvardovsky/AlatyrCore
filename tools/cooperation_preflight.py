#!/usr/bin/env python3
"""Compose advisory session and declared test-resource checks without writes."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from plan_test_resources import resource_plan
from session_presence_contract import scope_reference
from session_presence_store import operate
from session_task_memory import task_memory as task_memory_report
from collaboration_observations import handoff_report, capacity_report, decode_observation, handoff_resource_scope
from target_adapter_validation.context import TargetRepositoryView


def preflight(target: Path, scopes: list[str], *, command_ids: list[str] | None = None,
              session_uid: str | None = None, source_contour: bool = False,
              handoff: dict | None = None, handoff_current: dict | None = None,
              capacity: dict | None = None, admission: dict | None = None,
              task_id: str | None = None, review_claims: bool = False) -> dict:
    parent_holds = {}
    if task_id is not None:
        from team_task_control import task_holds
        team = TargetRepositoryView(target)
        parent_holds = task_holds(team, [task_id])
        if team.finalize():
            raise ValueError("selected team task changed during cooperation inspection")
    resources = resource_plan(target, command_ids) if command_ids else None
    handoff_scopes = []
    intent = handoff_current.get("intent") if isinstance(handoff_current, dict) else None
    identity = intent.get("resource_id") if isinstance(intent, dict) else None
    reference = handoff_resource_scope(identity)
    if reference is not None:
        handoff_scopes.append(reference)
    selected = list(dict.fromkeys([*scopes, *(resources["presence_scope_refs"] if resources else []),
                                  *(admission["presence_scope_refs"] if admission else []), *handoff_scopes]))
    if not selected:
        raise ValueError("select at least one scope or registered test command")
    presence = operate(target, "status", scope=selected, session_uid=session_uid, source_contour=source_contour)
    if not isinstance(presence, dict):
        raise ValueError("presence observation must be a structured report")
    coordination = presence.get("coordination")
    valid = isinstance(coordination, dict) and all(type(coordination.get(key)) is int and coordination[key] >= 0 for key in ("reported_overlaps", "unknown_scope_peers", "same_worktree_uncertain"))
    coordination = coordination if isinstance(coordination, dict) else {}
    recovery = coordination.get("recovery")
    recovery = (
        [item for item in recovery if isinstance(item, dict)]
        if isinstance(recovery, list)
        else []
    )
    peers = presence.get("sessions")
    valid = (valid and isinstance(peers, list)
             and all(isinstance(peer, dict) and isinstance(peer.get("freshness"), str)
                     and peer["freshness"] in {"recent", "stale", "clock-uncertain"}
                     and isinstance(peer.get("overlap"), str)
                     and peer["overlap"] in {"reported-overlap", "no-direct-overlap", "unknown", "not-compared"}
                     for peer in peers)
             and type(presence.get("enabled")) is bool
             and type(presence.get("omitted_sessions")) is int and presence["omitted_sessions"] >= 0)
    memory_sessions = list(peers) if valid else []
    if valid and isinstance(presence.get("own_session"), dict):
        memory_sessions.append(presence["own_session"])
    if (
        valid
        and not source_contour
        and presence.get("omitted_sessions")
    ):
        complete = operate(
            target,
            "status",
            scope=selected,
            session_uid=session_uid,
            source_contour=source_contour,
            full=True,
        )
        if isinstance(complete, dict):
            memory_sessions = [
                item for item in complete.get("sessions", [])
                if isinstance(item, dict)
            ]
    task_memory = task_memory_report(
        target,
        memory_sessions,
        source_contour=source_contour,
    )
    lost_tasks = [
        item for item in task_memory.get("lost_candidates", [])
        if isinstance(item, dict)
    ]
    recovery.extend(lost_tasks)
    conflicts = (valid and (coordination["reported_overlaps"] > 0 or any(peer["overlap"] == "reported-overlap" for peer in peers))
                 or resources is not None and not resources["concurrent_eligible"]
                 or bool(lost_tasks) or bool(parent_holds))
    uncertain = (any(scope_reference(scope)[0] == "unknown" for scope in selected)
                 or not valid or not presence.get("enabled") or bool(presence.get("omitted_sessions"))
                 or bool(coordination.get("unknown_scope_peers"))
                 or bool(coordination.get("same_worktree_uncertain"))
                 or task_memory.get("state") == "unavailable"
                 or any(peer.get("freshness") != "recent" or peer.get("overlap") in {"unknown", "not-compared"}
                        for peer in (peers if valid else [])))
    handoff_view = handoff_report(handoff, handoff_current) if handoff is not None or handoff_current is not None else None
    capacity_view = capacity_report(capacity) if capacity is not None else None
    uncertain = uncertain or any(item is not None and item["state"] == "unresolved" for item in (handoff_view, capacity_view))
    claims = None
    if review_claims:
        if source_contour:
            raise ValueError("claim review requires target-owned team records")
        from support_triage import review_claims_for
        claims = review_claims_for(target, selected, memory_sessions, task_id)
        conflicts = conflicts or claims["overlaps"] > 0
        uncertain = uncertain or claims["state"] != "compared"
    decision = "coordinate-before-work" if conflicts else "unknown" if uncertain else "no-reported-conflict"
    if admission is not None and decision != "no-reported-conflict":
        admission = {**admission, "selected_ids": [], "allocated_slots": admission["running_slots"],
                     "held": {**admission["held"], **{key: decision for key in admission["selected_ids"]}},
                     "coordination_hold": decision}
        if "delivery" in admission:
            from rolling_delivery import coordination_hold
            coordination_hold(admission, decision)
    return {"schema_version": 1, "report_kind": "alatyr-cooperation-preflight", "scope": selected,
            "decision": decision,
            **({"claim_review": claims} if review_claims else {}),
            "presence": presence, "recovery": recovery, "task_memory": task_memory,
            "resources": resources,
            "handoff": handoff_view, "capacity": capacity_view,
            **({"task_holds": parent_holds} if task_id is not None else {}),
            **({"admission": admission} if admission is not None else {}),
            "limitation": "Advisory reported state only, not a reservation, liveness proof, isolation guarantee, authorization or command execution. Independent clones and unreported sessions are not observed."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--scope", action="append", default=[])
    parser.add_argument("--command", action="append", default=[])
    parser.add_argument("--session-uid")
    parser.add_argument("--source-contour", action="store_true")
    parser.add_argument("--handoff", help="Target-relative selected handoff observations; never an approval grant.")
    parser.add_argument("--handoff-current", help="Independent current intent and pin observations.")
    parser.add_argument("--capacity", help="Optional target-relative capacity observations, not a reservation.")
    parser.add_argument("--task-id", help="Check the parent team's current hold before dispatch.")
    parser.add_argument("--review-claims", action="store_true", help="Compare selected paths and task with recorded team claims and observed peers; no takeover.")
    parser.add_argument("--admission", help="Optional bounded projection of the existing task plan; proposes only.")
    parser.add_argument("--require-clear", action="store_true", help="Exit nonzero on reported conflict or uncertainty; does not reserve resources.")
    args = parser.parse_args()
    try:
        view = TargetRepositoryView(args.target.resolve())
        def load(path):
            if path is None:
                return None
            from target_validation_support import is_target_relative_path
            if not is_target_relative_path(path):
                raise ValueError("observation inputs must be target-relative paths")
            bounded = view.read_bytes_result(view.target / path, max_bytes=256 * 1024)
            if bounded.value is None:
                raise ValueError("observation input is unavailable or exceeds 256 KiB")
            return decode_observation(bounded.value)
        admission = None
        if args.admission is not None:
            from execution_admission import inspect_admission
            from target_validation_support import is_target_relative_path
            if not is_target_relative_path(args.admission):
                raise ValueError("admission must be target-relative")
            admission = inspect_admission(view, args.admission)
        report = preflight(args.target, args.scope, command_ids=args.command,
                           session_uid=args.session_uid, source_contour=args.source_contour,
                           handoff=load(args.handoff), handoff_current=load(args.handoff_current), capacity=load(args.capacity), admission=admission,
                           task_id=args.task_id, review_claims=args.review_claims)
        if admission is not None and admission["schema_version"] == 2 and view.finalize():
            raise ValueError("delivery inputs changed during cooperation inspection")
        print(json.dumps(report, indent=2))
        return 1 if args.require_clear and report["decision"] != "no-reported-conflict" else 0
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError) as exc:
        print(f"FAIL: cooperation preflight: {str(exc)[:400]}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
