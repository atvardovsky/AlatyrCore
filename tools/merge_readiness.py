"""Verify an externally trusted review against the selected merge request."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

from cli_inputs import json_object
from candidate_git import COMMIT, _git

MAX_REVIEW_BYTES = 64 * 1024


def concrete(value: object, limit: int = 1024) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= limit and value == value.strip()
            and value.isprintable() and not value.startswith(("{", "<"))
            and value.lower() not in {"unknown", "none", "pending", "unverified", "unavailable"})


def read_review(target: Path, path: Path, digest: str) -> dict:
    path = path.resolve()
    if path == target or target in path.parents or not path.is_file():
        raise ValueError("merge review must be a regular file outside the candidate checkout")
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("merge review requires a trusted SHA-256 pin")
    with path.open("rb") as stream:
        raw = stream.read(MAX_REVIEW_BYTES + 1)
    if len(raw) > MAX_REVIEW_BYTES or sha256(raw).hexdigest() != digest:
        raise ValueError("merge review exceeds its byte limit or differs from its trusted pin")
    return json_object(raw, "merge review")


def reviewed_integration(target: Path, base: str, candidate: str, head: str,
                         method: object, integration_ref: object) -> None:
    if not COMMIT.fullmatch(head):
        raise ValueError("reviewed head must be a full lowercase Git commit ID")
    resolved = _git(target, "rev-parse", "--verify", "--end-of-options", head + "^{commit}")
    if resolved.strip().decode("ascii") != head:
        raise ValueError("reviewed head must identify an exact local commit")
    if _git(target, "merge-base", head, base, allowed_codes=(0, 1)).strip().decode("ascii") == head:
        raise ValueError("reviewed head is already part of the destination base")
    if method == "ancestry":
        if _git(target, "merge-base", head, candidate, allowed_codes=(0, 1)).strip().decode("ascii") != head:
            raise ValueError("candidate does not incorporate the selected reviewed head")
    elif method in ("squash", "rebase"):
        if not concrete(integration_ref):
            raise ValueError("rewritten integration requires a trusted integration reference")
    else:
        raise ValueError("unknown merge integration method")


def qualify_review(target: Path, base: str, candidate: str, args) -> dict:
    review = read_review(target, args.merge_review, args.merge_review_sha256)
    binding = {"repository_id": args.merge_repository, "task_id": args.merge_task,
               "task_revision": args.merge_task_revision, "reviewed_head": args.reviewed_head,
               "destination_base": base, "candidate_revision": candidate}
    if not concrete(args.merge_repository, 256) or not concrete(args.merge_task, 128) or args.merge_task_revision < 0:
        raise ValueError("merge readiness requires a resolved repository, task and current task revision")
    if (type(review.get("schema_version")) is not int or review["schema_version"] != 1
            or review.get("review_kind") != "alatyr-merge-review"
            or type(review.get("task_revision")) is not int
            or any(review.get(key) != value for key, value in binding.items())):
        raise ValueError("merge review does not bind the selected repository, revisions and task")
    method = review.get("integration_method")
    reviewed_integration(target, base, candidate, args.reviewed_head, method, review.get("integration_ref"))
    logical = review.get("logical_review")
    owners = logical.get("checked_owners") if isinstance(logical, dict) else None
    if (not isinstance(owners, list) or not 1 <= len(owners) <= 64
            or any(not concrete(owner) for owner in owners) or len(set(owners)) != len(owners)
            or logical.get("state") != "resolved" or not concrete(logical.get("evidence_ref"))):
        raise ValueError("merge readiness requires resolved combined logical review and checked canonical owners")
    approval = review.get("approval")
    if (not isinstance(approval, dict) or approval.get("state") not in ("required", "not-required")
            or not concrete(approval.get("evidence_ref"))):
        raise ValueError("merge readiness requires a revision-bound approval disposition")
    if approval["state"] == "required" and not args.approval_record:
        raise ValueError("protected merge requires approval records for the combined diff")
    return {**binding, "review_sha256": args.merge_review_sha256, "integration_method": method,
            "logical_review_ref": logical["evidence_ref"], "approval_ref": approval["evidence_ref"]}
