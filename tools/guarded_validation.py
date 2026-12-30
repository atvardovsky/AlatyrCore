"""Exact registered launches; tests require discovery and verified cleanup."""

from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

from project_evidence import ProjectEvidence
from test_execution_contract import REPAIR_POLICY as POLICY

POLICY = ".ai/project/testing/test-first-policy.json"


def _confirm_control(target, payload, task_id, review, *, phase="before launch"):
    from lifecycle_checkpoints import session_status
    from team_task_control import task_holds
    from target_adapter_validation.context import TargetRepositoryView

    team = TargetRepositoryView(target)
    holds = task_holds(team, [task_id])
    if team.finalize():
        raise ValueError("team task state changed during review")
    if holds:
        raise ValueError(holds[task_id])
    state = session_status(target, payload["session_id"])
    if state["status"] != "bound" or state.get("request_id") != payload["alatyr_action"]["request_id"]:
        raise ValueError("request was interrupted, superseded, ended or expired")
    if "terminal_valid_until" in review:
        from action_prerequisites import terminal_window_current
        if not terminal_window_current(review, time.time()):
            raise ValueError("terminal prerequisite expired " + phase)


def run_validation(target: Path, provider: str, payload: dict, argv: list[str], *, runner=None) -> dict:
    from lifecycle_checkpoints import handle
    action = payload.get("alatyr_action")
    if not isinstance(action, dict) or not isinstance(action.get("validation"), dict) or not action["validation"].get("execution_evidence"):
        raise ValueError("run-validation requires an action with validation.execution_evidence")
    result = handle(target, provider, "before-action", payload, procedural=True)
    if result["status"] != "request-consistent" or result["checkpoint_required"]:
        return {**result, "status": "launch-blocked", "checkpoint_required": True, "command_started": False}
    selected = result.get("validation_command")
    if not isinstance(selected, dict) or argv != selected["argv"]:
        raise ValueError("actual argv must exactly equal the target-owned registered argv; no implicit filters or shell parsing")
    if runner is None:
        from owned_process import run_owned
        runner = run_owned
    completed = None
    attempted = False
    lane_result = None
    try:
        with ProjectEvidence(target) as snapshot:
            for path, expected in selected["input_sha256"].items():
                if hashlib.sha256(snapshot.exact(path)).hexdigest() != expected:
                    raise ValueError("validation input changed before launch: " + path)
            def recheck():
                snapshot.verify()
                _confirm_control(target, payload, action["task_id"], result)

            if selected["kind"] == "automated-test" and not selected.get("lane", {}).get("cases"):
                raise ValueError("automated tests require exact approved discovery; no direct launch")
            if "lane" in selected:
                from validation_lane import run_lane
                compact = {**result, "validation_command": {k: v for k, v in selected.items() if k != "lane"}}
                lane_result = run_lane(target, selected["lane"], argv, compact, recheck, snapshot.verify, runner)
            else:
                recheck()
                # Target-owned commands retain their own fixture, resource and teardown guards.
                attempted = True
                completed = runner(argv, cwd=target, shell=False,
                    stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr, check=False,
                    timeout=action["validation"]["estimated_seconds"])
        # Snapshot exit verifies inputs. Mutable holds and session intent are not file inputs.
        if lane_result is None or not lane_result["checkpoint_required"]:
            _confirm_control(target, payload, action["task_id"], result, phase="at handoff")
        if lane_result is not None:
            return lane_result
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        if lane_result is not None:
            started = lane_result["command_started"]
            report = {**lane_result, "status": "execution-unverified" if started else "launch-blocked",
                      "checkpoint_required": True, "reason": str(exc)[:400]}
            report.pop("artifact", None)
            report["failure_phase"] = "handoff"
            report["limitation"] = "Earlier phase observations only; final handoff was not verified. Do not retry automatically."
            return report
        if not attempted:
            return {**result, "status": "launch-blocked", "checkpoint_required": True,
                    "command_started": False, "reason": str(exc)[:300]}
        return {**result, "status": "execution-unverified", "checkpoint_required": True,
                "command_started": True if completed is not None else None,
                "child_exit_code": completed.returncode if completed is not None else None,
                "reason": str(exc)[:500] + "; retain the attempt and diagnose before retry"}
    return {**result, "status": "command-finished", "command_started": True,
            "child_exit_code": completed.returncode, "checkpoint_required": completed.returncode != 0,
            "acceptance_granted": False, "authorization_granted": False,
            "limitation": "Exact registered child only; no automatic retry, history receipt, semantic acceptance, native interception or descendant cleanup is supplied."}
