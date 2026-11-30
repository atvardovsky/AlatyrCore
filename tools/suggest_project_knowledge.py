#!/usr/bin/env python3
"""Suggest bounded project-knowledge candidates from validated package summaries."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

if __package__:
    from .task_evidence_contract import task_projection_mismatches, task_schema
    from .target_adapter_validation.context import TargetRepositoryView
    from .change_package_contract import (
        KNOWLEDGE_CANDIDATE_STATUSES,
        package_index_projection_mismatches,
    )
else:
    from task_evidence_contract import task_projection_mismatches, task_schema
    from target_adapter_validation.context import TargetRepositoryView
    from change_package_contract import (
        KNOWLEDGE_CANDIDATE_STATUSES,
        package_index_projection_mismatches,
    )


PACKAGE_INDEX = Path(".ai/assistant/change-packages/index.json")
KNOWLEDGE_INDEX = Path(".ai/project/knowledge/index.json")
MAX_EVIDENCE_IDS = 8
TASK_INDEX = Path(".ai/assistant/active-tasks.json")


def recent_task_signals(target: Path, *, owners: set[str] | None = None) -> dict[str, Any]:
    """Inspect only registered closure headers; never scan arbitrary runtime logs."""
    try:
        view = TargetRepositoryView(target)
        index, index_sha = _read_task_object(view, TASK_INDEX.as_posix())
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        return {"coverage": "unavailable", "reason": f"current/recent task index unavailable: {exc}", "signals": []}
    bindings = [{"path": TASK_INDEX.as_posix(), "sha256": index_sha}]
    if not task_schema("active-task-index").is_valid(index):
        return {"coverage": "incomplete", "reason": "task index contract or entry limit is invalid", "source_sha256": index_sha, "source_files": bindings, "signals": []}
    tasks = index["tasks"]
    grouped: dict[tuple[str, str], list[str]] = {}
    incomplete = []
    seen = set()
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get("task_id"), str) or task["task_id"] in seen:
            incomplete.append("invalid or duplicate task header")
            continue
        seen.add(task["task_id"])
        if owners and not owners.intersection(task.get("canonical_owners", [])):
            continue
        if task.get("state") != "closed":
            incomplete.append(f"{task['task_id']}: active work has no closed receipt")
            continue
        binding = task["completion_evidence"]
        try:
            closure, actual_sha = _read_task_object(view, binding["path"])
        except (OSError, UnicodeError, ValueError, RecursionError):
            incomplete.append(f"{task['task_id']}: closure cannot be read")
            continue
        bindings.append({"path": binding["path"], "sha256": actual_sha})
        if actual_sha != binding["sha256"]:
            incomplete.append(f"{task['task_id']}: closure binding is unavailable or stale")
            continue
        if not task_schema("task-closure").is_valid(closure) or closure.get("task_id") != task["task_id"] or task_projection_mismatches(task, closure):
            incomplete.append(f"{task['task_id']}: closure identity or projection differs")
            continue
        delivery = closure.get("delivery")
        if not isinstance(delivery, dict) or delivery.get("implementation") != "complete" or delivery.get("evidence_finalization") != "final":
            incomplete.append(f"{task['task_id']}: closure is not finalized")
            continue
        task_owners = [owner for owner in string_values(closure.get("canonical_owners")) if target_owned_owner(owner)]
        if not task_owners:
            continue
        for kind, value in [("canonical-owner", owner) for owner in task_owners if not owners or owner in owners] + [("incident-family", closure.get("incident_family_id")), ("failed-gate", closure.get("latest_failed_gate_id"))]:
            if isinstance(value, str) and value not in {"", "none"}:
                grouped.setdefault((kind, value), []).append(task["task_id"])
    return {
        "coverage": "incomplete" if incomplete else "registered-only",
        "source_sha256": index_sha,
        "source_files": bindings,
        "registered_tasks": len(tasks),
        "limitations": incomplete[:MAX_EVIDENCE_IDS],
        "signals": [{"kind": key[0], "selector": key[1], "occurrences": len(ids), "task_ids": ids[:MAX_EVIDENCE_IDS], "next_action": "review-recurrence-and-existing-owner"} for key, ids in sorted(grouped.items()) if len(ids) >= 2],
        "reasoning_boundary": "Verified header identity is a review signal, not proof of repair correctness or complete historical discovery.",
    }


def _read_task_object(view: TargetRepositoryView, relative: str) -> tuple[dict[str, Any], str]:
    path = safe_target_path(view.target, relative)
    if path is None:
        raise ValueError(f"unavailable or unsafe artifact: {relative}")
    result = view.read_bytes_result(path, max_bytes=512 * 1024)
    if result.value is None or result.digest is None:
        raise ValueError(result.error or f"unavailable bounded artifact: {relative}")
    value = json.loads(result.value)
    if not isinstance(value, dict):
        raise ValueError(f"{relative} must contain a JSON object")
    return value, result.digest


def load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def string_values(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        dict.fromkeys(item for item in value if isinstance(item, str) and item)
    )


def target_owned_owner(value: Any) -> bool:
    """Portable installed framework rules are not target knowledge candidates."""
    if not isinstance(value, str) or not value or "{" in value or "}" in value:
        return False
    path = PurePosixPath(value.replace("\\", "/"))
    if not path.parts or path.is_absolute() or ".." in path.parts or ":" in path.parts[0]:
        return False
    return tuple(part.casefold() for part in path.parts[:2]) != (".ai", "framework")


def fact_owners(record: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    facts = record.get("changed_facts")
    if not isinstance(facts, list):
        return {}
    facts_by_owner: dict[str, list[str]] = {}
    for fact in facts:
        if not isinstance(fact, dict):
            continue
        fact_id = fact.get("id")
        owner = fact.get("canonical_owner")
        if isinstance(fact_id, str) and fact_id and target_owned_owner(owner):
            facts_by_owner.setdefault(owner, []).append(fact_id)
    return {
        owner: tuple(dict.fromkeys(fact_ids))
        for owner, fact_ids in sorted(facts_by_owner.items())
    }


def candidate_signals(
    record: dict[str, Any],
) -> tuple[tuple[str, dict[str, Any], tuple[str, ...]], ...]:
    routing = record.get("routing")
    areas = string_values(
        routing.get("project_areas") if isinstance(routing, dict) else None
    )
    owners = fact_owners(record)
    if not owners:
        return ()
    signals: list[tuple[str, dict[str, Any], tuple[str, ...]]] = []
    for owner, fact_ids in owners.items():
        if len(areas) == 1:
            signals.append(
                (
                    "project-area-canonical-owner",
                    {"project_area": areas[0], "canonical_owner": owner},
                    fact_ids,
                )
            )
        elif areas:
            signals.append(
                (
                    "cross-area-canonical-owner",
                    {"canonical_owner": owner},
                    fact_ids,
                )
            )

    incident = record.get("incident_continuity")
    if isinstance(incident, dict):
        family_id = incident.get("family_id")
        if isinstance(family_id, str) and family_id not in {"", "none"}:
            signals.append(
                ("incident-family", {"incident_family_id": family_id}, ())
            )
        failed_gate = incident.get("latest_failed_gate")
        if isinstance(failed_gate, dict):
            gate_id = failed_gate.get("id")
            if (
                isinstance(failed_gate.get("state"), str)
                and failed_gate.get("state") in {"open", "resolved"}
                and isinstance(gate_id, str)
                and gate_id not in {"", "none"}
            ):
                signals.append(("failed-gate", {"failed_gate_id": gate_id}, ()))
        iteration = incident.get("corrective_iteration")
        if isinstance(iteration, int) and not isinstance(iteration, bool) and iteration >= 1:
            for owner, fact_ids in owners.items():
                signals.append(
                    (
                        "corrective-owner",
                        {"canonical_owner": owner},
                        fact_ids,
                    )
                )
    return tuple(signals)


@dataclass
class CandidateEvidence:
    occurrences: int = 0
    package_ids: list[str] = field(default_factory=list)
    changed_fact_ids: list[str] = field(default_factory=list)
    verification_entries: list[dict[str, Any]] = field(default_factory=list, repr=False)
    _digest: Any = field(default_factory=hashlib.sha256, repr=False)

    def add(self, entry: dict[str, Any]) -> None:
        self.occurrences += 1
        package_id = entry["package_id"]
        self._digest.update(package_id.encode("utf-8"))
        self._digest.update(b"\0")
        if len(self.package_ids) < MAX_EVIDENCE_IDS:
            self.package_ids.append(package_id)
            self.verification_entries.append(entry)
        for fact_id in string_values(entry.get("changed_fact_ids")):
            self._digest.update(fact_id.encode("utf-8"))
            self._digest.update(b"\0")
            if fact_id not in self.changed_fact_ids:
                if len(self.changed_fact_ids) >= MAX_EVIDENCE_IDS:
                    break
                self.changed_fact_ids.append(fact_id)

    @property
    def evidence_sha256(self) -> str:
        return self._digest.hexdigest()


def candidate_id(
    kind: str, selector: dict[str, Any], evidence: CandidateEvidence
) -> str:
    if kind == "project-area-canonical-owner":
        identity = {
            "contract": 2,
            "kind": kind,
            "project_area": selector["project_area"],
            "canonical_owner": selector["canonical_owner"],
            "occurrences": evidence.occurrences,
            "package_ids": evidence.package_ids,
            "changed_fact_ids": evidence.changed_fact_ids,
            "evidence_sha256": evidence.evidence_sha256,
        }
    else:
        identity = {
            "contract": 3,
            "kind": kind,
            "selector": selector,
            "occurrences": evidence.occurrences,
            "package_ids": evidence.package_ids,
            "changed_fact_ids": evidence.changed_fact_ids,
            "evidence_sha256": evidence.evidence_sha256,
        }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return f"knowledge-candidate-{digest[:24]}"


def safe_target_path(target: Path, relpath: Any) -> Path | None:
    if not isinstance(relpath, str) or not relpath:
        return None
    relative = Path(relpath)
    if relative.is_absolute() or ".." in relative.parts:
        return None
    unresolved = target / relative
    if unresolved.is_symlink():
        return None
    candidate = unresolved.resolve()
    try:
        candidate.relative_to(target)
    except ValueError:
        return None
    if candidate.is_symlink() or not candidate.is_file():
        return None
    return candidate


def package_records(
    target: Path,
    root_index: dict[str, Any],
    source_bindings: list[dict[str, Any]],
) -> Iterator[Any]:
    records = root_index.get("records")
    if not isinstance(records, list):
        raise ValueError(f"{PACKAGE_INDEX} records must be a list")
    yield from records

    shards = root_index.get("shards", [])
    if not isinstance(shards, list):
        raise ValueError(f"{PACKAGE_INDEX} shards must be a list")
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for index, descriptor in enumerate(shards):
        if not isinstance(descriptor, dict):
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] must be an object")
        shard_id = descriptor.get("shard_id")
        relpath = descriptor.get("path")
        expected_sha = descriptor.get("sha256")
        expected_count = descriptor.get("record_count")
        if not isinstance(shard_id, str) or not shard_id or shard_id in seen_ids:
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] has an invalid shard_id")
        if not isinstance(relpath, str) or relpath in seen_paths:
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] has an invalid path")
        shard_path = safe_target_path(target, relpath)
        if shard_path is None:
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] path is unavailable")
        actual_sha = sha256(shard_path)
        if expected_sha != actual_sha:
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] SHA-256 differs")
        shard = load_object(shard_path)
        if (
            shard.get("schema_version") != 1
            or shard.get("index_kind") != "target-change-package-index-shard"
            or shard.get("shard_id") != shard_id
        ):
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] identity differs")
        shard_records = shard.get("records")
        if not isinstance(shard_records, list) or expected_count != len(shard_records):
            raise ValueError(f"{PACKAGE_INDEX} shards[{index}] record count differs")
        seen_ids.add(shard_id)
        seen_paths.add(relpath)
        source_bindings.append(
            {"path": relpath, "sha256": actual_sha, "record_count": len(shard_records)}
        )
        yield from shard_records


def aggregate_source_sha256(source_bindings: list[dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    for binding in source_bindings:
        digest.update(
            json.dumps(binding, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        digest.update(b"\0")
    return digest.hexdigest()


def verified_entry(target: Path, entry: dict[str, Any]) -> dict[str, Any] | None:
    record_path = safe_target_path(target, entry.get("record"))
    try:
        if record_path is not None and record_path.is_file():
            record = load_object(record_path)
        else:
            from retained_evidence import historical_artifact, strict_json
            from target_adapter_validation.context import TargetRepositoryView
            record = strict_json(historical_artifact(TargetRepositoryView(target), entry["record"], purpose="historical-package").content)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None
    return record if isinstance(record, dict) and not package_index_projection_mismatches(entry, record) else None


def promoted_candidate_ids(
    target: Path, knowledge_index: dict[str, Any]
) -> tuple[set[str], int]:
    candidate_ids: set[str] = set()
    invalid_records = 0
    descriptors = knowledge_index.get("promotion_records")
    if not isinstance(descriptors, list):
        return candidate_ids, invalid_records
    for descriptor in descriptors:
        if not isinstance(descriptor, dict):
            invalid_records += 1
            continue
        path = safe_target_path(target, descriptor.get("path"))
        if path is None:
            invalid_records += 1
            continue
        try:
            promotion = load_object(path)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            invalid_records += 1
            continue
        candidate = promotion.get("candidate")
        value = candidate.get("candidate_id") if isinstance(candidate, dict) else None
        if isinstance(value, str) and value:
            candidate_ids.add(value)
        else:
            invalid_records += 1
    return candidate_ids, invalid_records


def suggestions(
    target: Path,
    *,
    minimum_occurrences: int = 2,
    recommend_at_occurrences: int = 3,
    owners: list[str] | None = None,
    task_id: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    if minimum_occurrences < 2:
        raise ValueError("minimum_occurrences must be at least 2")
    if recommend_at_occurrences < minimum_occurrences:
        raise ValueError("recommend_at_occurrences must be at least minimum_occurrences")
    target = target.resolve()
    selected_owners = set(owners or [])
    if any(not target_owned_owner(owner) or safe_target_path(target, owner) is None for owner in selected_owners):
        raise ValueError("selected owners must be existing target-owned files")
    if limit is not None and (type(limit) is not int or not 1 <= limit <= 128):
        raise ValueError("candidate limit must be in 1..128")
    if task_id is not None:
        index, _ = _read_task_object(TargetRepositoryView(target), TASK_INDEX.as_posix())
        if not task_schema("active-task-index").is_valid(index):
            raise ValueError("selected task index is invalid")
        matching = [task for task in index["tasks"] if task["task_id"] == task_id]
        if len(matching) != 1:
            raise ValueError("select exactly one registered task")
        selected_owners.update(owner for owner in matching[0]["canonical_owners"] if target_owned_owner(owner))
        if not selected_owners:
            raise ValueError("selected task has no target-owned canonical owners")
        if any(safe_target_path(target, owner) is None for owner in selected_owners):
            raise ValueError("selected task canonical owners must exist")
    package_path = target / PACKAGE_INDEX
    knowledge_path = target / KNOWLEDGE_INDEX
    package_index = load_object(package_path)
    knowledge_index = load_object(knowledge_path)
    if (
        package_index.get("schema_version") != 1
        or package_index.get("index_kind") != "target-change-package-index"
    ):
        raise ValueError(f"{PACKAGE_INDEX} identity is invalid")
    root_sha = sha256(package_path)
    source_bindings = [
        {
            "path": PACKAGE_INDEX.as_posix(),
            "sha256": root_sha,
            "record_count": len(package_index.get("records", []))
            if isinstance(package_index.get("records"), list)
            else -1,
        }
    ]

    grouped_evidence: dict[tuple[str, str], CandidateEvidence] = {}
    terminal_records = 0
    duplicate_package_ids = 0
    ambiguous_package_ids: list[str] = []
    ambiguous_package_count = 0
    verified_package_ids: set[str] = set()
    rejected_package_ids: set[str] = set()
    seen_package_ids: set[str] = set()
    excluded_framework_packages = 0
    for record in package_records(target, package_index, source_bindings):
        if not isinstance(record, dict):
            continue
        if not isinstance(record.get("status"), str) or record.get("status") not in KNOWLEDGE_CANDIDATE_STATUSES:
            continue
        package_id = record.get("package_id")
        if not isinstance(package_id, str) or not package_id:
            continue
        if package_id in seen_package_ids:
            duplicate_package_ids += 1
            continue
        seen_package_ids.add(package_id)
        terminal_records += 1
        compact_owners = string_values(record.get("canonical_owners"))
        if selected_owners and not selected_owners.intersection(compact_owners):
            continue
        if compact_owners and all(not target_owned_owner(owner) for owner in compact_owners):
            excluded_framework_packages += 1
            continue
        verified = verified_entry(target, record)
        if verified is None:
            rejected_package_ids.add(package_id)
            continue
        verified_package_ids.add(package_id)
        routing = verified.get("routing")
        areas = string_values(
            routing.get("project_areas") if isinstance(routing, dict) else None
        )
        if len(areas) != 1:
            ambiguous_package_count += 1
            if len(ambiguous_package_ids) < MAX_EVIDENCE_IDS:
                ambiguous_package_ids.append(package_id)
        seen_signals: set[tuple[str, str]] = set()
        for kind, selector, fact_ids in candidate_signals(verified):
            if selected_owners and "canonical_owner" in selector and selector["canonical_owner"] not in selected_owners:
                continue
            selector_key = json.dumps(
                selector, sort_keys=True, separators=(",", ":")
            )
            key = (kind, selector_key)
            if key in seen_signals:
                continue
            seen_signals.add(key)
            evidence_entry = dict(record)
            evidence_entry["changed_fact_ids"] = list(fact_ids)
            grouped_evidence.setdefault(key, CandidateEvidence()).add(
                evidence_entry
            )

    existing_candidate_ids, invalid_promotions = promoted_candidate_ids(
        target, knowledge_index
    )
    candidates: list[dict[str, Any]] = []
    suppressed_candidate_ids: list[str] = []
    for key, evidence in sorted(grouped_evidence.items()):
        if evidence.occurrences < minimum_occurrences:
            continue
        kind, selector_text = key
        selector = json.loads(selector_text)
        identity = candidate_id(kind, selector, evidence)
        if identity in existing_candidate_ids:
            if len(suppressed_candidate_ids) < MAX_EVIDENCE_IDS:
                suppressed_candidate_ids.append(identity)
            continue
        candidates.append(
            {
                "candidate_id": identity,
                "candidate_kind": kind,
                "selector": selector,
                "occurrences": evidence.occurrences,
                "verified_occurrences": evidence.occurrences,
                "verified_evidence_samples": len(evidence.package_ids),
                "package_ids": evidence.package_ids,
                "changed_fact_ids": evidence.changed_fact_ids,
                "evidence_sha256": evidence.evidence_sha256,
                "evidence_truncated": evidence.occurrences > len(evidence.package_ids),
                "next_action": "review-for-promotion",
                "review_recommended": (
                    evidence.occurrences >= recommend_at_occurrences
                ),
            }
        )

    existing_promotions = knowledge_index.get("promotion_records")
    existing_count = len(existing_promotions) if isinstance(existing_promotions, list) else 0
    task_discovery = recent_task_signals(target, owners=selected_owners)
    if limit is not None:
        signals = task_discovery["signals"]
        task_discovery["omitted_signals"] = max(0, len(signals) - limit)
        task_discovery["signals"] = signals[:limit]
    source_bindings.extend(task_discovery.get("source_files", [{"path": TASK_INDEX.as_posix(), "state": task_discovery["coverage"]}]))
    return {
        "schema_version": 3,
        "report_kind": "project-knowledge-candidate-suggestions",
        "source": PACKAGE_INDEX.as_posix(),
        "source_sha256": aggregate_source_sha256(source_bindings),
        "source_files": source_bindings,
        "knowledge_index_sha256": sha256(knowledge_path),
        "minimum_occurrences": minimum_occurrences,
        "recommend_at_occurrences": recommend_at_occurrences,
        "validated_or_completed_packages_considered": terminal_records,
        "candidate_projection_verified_packages": len(verified_package_ids),
        "candidate_projection_rejected_packages": len(rejected_package_ids),
        "duplicate_package_ids_ignored": duplicate_package_ids,
        "excluded_non_target_owner_packages": excluded_framework_packages,
        "recent_task_discovery": task_discovery,
        "ambiguous_package_count": ambiguous_package_count,
        "ambiguous_package_ids": ambiguous_package_ids,
        "ambiguous_evidence_truncated": (
            ambiguous_package_count > len(ambiguous_package_ids)
        ),
        "existing_promotions": existing_count,
        "invalid_promotion_records_ignored": invalid_promotions,
        "suppressed_existing_candidates": len(suppressed_candidate_ids),
        "suppressed_candidate_ids": suppressed_candidate_ids,
        "selection": {"task_id": task_id, "canonical_owners": sorted(selected_owners),
                      "candidate_count": len(candidates), "omitted_candidates": max(0, len(candidates) - limit) if limit is not None else 0},
        "candidates": candidates[:limit] if limit is not None else candidates,
        "automatic_promotion_performed": False,
        "reasoning_boundary": (
            "Repeated validated projections are discovery evidence only. A project owner "
            "must review meaning, freshness, conflicts, and canonical ownership before "
            "promotion. Input digests support external cache decisions but are not trusted "
            "as semantic proof."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--minimum-occurrences", type=int, default=2)
    parser.add_argument("--recommend-at-occurrences", type=int, default=3)
    parser.add_argument("--owner", action="append", default=[], help="Select existing canonical target owners before opening package records.")
    parser.add_argument("--task-id", help="Use one registered task's canonical owners for completion-time proposals.")
    parser.add_argument("--limit", type=int, help="Bound displayed proposals; omitted count remains explicit.")
    args = parser.parse_args()
    if args.minimum_occurrences < 2:
        parser.error("--minimum-occurrences must be at least 2")
    if args.recommend_at_occurrences < args.minimum_occurrences:
        parser.error(
            "--recommend-at-occurrences must be at least --minimum-occurrences"
        )
    try:
        report = suggestions(
            args.target,
            minimum_occurrences=args.minimum_occurrences,
            recommend_at_occurrences=args.recommend_at_occurrences,
            owners=args.owner, task_id=args.task_id, limit=args.limit,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
