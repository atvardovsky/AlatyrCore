"""Bind read-only support checks to the exact committed integration result."""

from __future__ import annotations

from contextlib import redirect_stdout
from os.path import lexists
from pathlib import Path
import subprocess
import sys
from typing import Callable

from candidate_git import COMMIT, _clean_candidate, _git, require_local_objects

IN_PROGRESS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")


def clean_merge_candidate(target: Path, candidate: str) -> None:
    _clean_candidate(target, candidate)
    options = [part for marker in IN_PROGRESS for part in ("--git-path", marker)]
    paths = _git(target, "rev-parse", *options).decode("utf-8").splitlines()
    if len(paths) != len(IN_PROGRESS) or not all(paths):
        raise ValueError("could not check in-progress Git operations")
    if any(lexists(target / path) for path in paths):
        raise ValueError("integration candidate requires no in-progress Git operation")


def check_merge_checkout(target: Path, base: str, candidate: str) -> None:
    if not all(isinstance(value, str) and COMMIT.fullmatch(value) for value in (base, candidate)):
        raise ValueError("destination base and candidate must be full lowercase Git commit IDs")
    if base == candidate:
        raise ValueError("integration candidate must be distinct from the destination base")
    require_local_objects(target)
    for revision in (base, candidate):
        resolved = _git(target, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
        if resolved.strip().decode("ascii") != revision:
            raise ValueError("destination base and candidate must identify exact local commits")
    if _git(target, "merge-base", base, candidate).strip().decode("ascii") != base:
        raise ValueError("candidate must incorporate the exact destination base")
    clean_merge_candidate(target, candidate)


def check_merge_support(target: Path, base: str, candidate: str,
                        run_checks: Callable[[], tuple[int, str | None]], *,
                        qualify: Callable[[], dict] | None = None) -> tuple[int, dict]:
    report = {"schema_version": 1, "report_kind": "alatyr-merge-support",
              "state": "unverified", "destination_base": base, "candidate_revision": candidate,
              "failed_step": None, "authorization_granted": False, "acceptance_granted": False,
              "limitation": "Structural support checks only; review merged facts and owners separately. "
                            "No remote refs, merge authority or product acceptance established."}
    if qualify:
        report.update(report_kind="alatyr-merge-readiness",
                      limitation="Relies on a trusted caller's current task, refs, and review pin. "
                                 "Does not authenticate the producer, authorize merging or prove product acceptance.")
    try:
        check_merge_checkout(target, base, candidate)
        if qualify:
            report["review_binding"] = qualify()
        with redirect_stdout(sys.stderr):
            code, failed = run_checks()
        clean_merge_candidate(target, candidate)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as exc:
        return 2, {**report, "reason": str(exc)[:500],
                   "next_action": "Resolve the candidate or check input, then rerun on the exact checkout."}
    if code != 0:
        return 1, {**report, "state": "blocked", "failed_step": failed,
                   "next_action": "Inspect the failed check, resolve owner conflicts before regenerating support, and recheck the new candidate."}
    if qualify:
        return 0, {**report, "state": "merge-ready",
                   "next_action": "Recheck the live refs and task revision at admission; merge requires separate authority."}
    return 0, {**report, "state": "support-verified",
               "next_action": "Review logical integrity and any approvals for this exact integration result."}


def require_detached_candidate(target: Path) -> None:
    if _git(target, "rev-parse", "--abbrev-ref", "HEAD").strip() != b"HEAD":
        raise ValueError("merge inspection requires an explicitly detached candidate")
