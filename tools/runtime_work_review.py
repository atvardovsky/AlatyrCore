"""Bound selected target work to observed client delivery and a worker attempt."""

from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from cli_inputs import json_object
from context_input_snapshot import ContextInputSnapshot
from request_values import fields, integer, request_path, strings, text
from target_adapter_validation.assistant_capabilities import (
    CAPABILITY_INDEX_KIND, CAPABILITY_INDEX_SCHEMA_VERSION, SURFACE_CAPABILITY_KIND,
    SURFACE_CAPABILITY_SCHEMA_VERSION, capability_record_path,
)
from target_validation_support import parse_manifest_text


PHASES = ("inspect", "modify", "dispatch", "progress")
INDEX = ".ai/assistant/assistant-capabilities.json"
POLICY = ".ai/assistant/delegation-policy.json"
MAX_AGE = 60
WORK_LIMITS = {"tool_calls": 64, "elapsed_seconds": 900, "no_progress_seconds": 180,
               "input_tokens": 262144}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical_sha(value: object) -> str:
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def digest(value: object, label: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError(f"{label} requires a lowercase SHA-256 digest")
    return value


def epoch(value: object, label: str) -> float:
    try:
        ts = datetime.fromisoformat(text(value, label, 40).replace("Z", "+00:00"))
        if ts.tzinfo is None and len(value) != 10:
            raise ValueError
        return (ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)).timestamp()
    except (ValueError, OverflowError, OSError) as exc:
        raise ValueError(f"{label} requires an ISO date or offset timestamp") from exc


def fresh(record: dict, runtime: dict | None, now: float) -> None:
    for key in ("runtime_variant", "client_version"):
        declared = text(record.get(key), "declared " + key, 128)
        if runtime is not None and declared != runtime[key]:
            raise ValueError(f"observed {key} differs from the selected capability")
    text(record.get("evidence"), "installed capability evidence")
    if not epoch(record.get("verified_at"), "verified_at") <= now < epoch(record.get("expires_at"), "expires_at"):
        raise ValueError("capability evidence is not current")


def object_value(value: object, label: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def bound_evidence(snapshot: ContextInputSnapshot, value: dict, label: str) -> str:
    path = request_path(value["path"])
    expected = digest(value["sha256"], label)
    raw = snapshot.read(snapshot.root / path, max_bytes=65536)
    if not raw.strip() or sha(raw) != expected:
        raise ValueError(f"{label} is empty or differs from its bound bytes")
    return expected


def selected_record(snapshot: ContextInputSnapshot, surface: str | None = None) -> tuple[str, dict]:
    manifest = parse_manifest_text(snapshot.read(snapshot.root / ".ai/alatyr.yaml", max_bytes=128 * 1024).decode())
    if manifest.parse_failures:
        raise ValueError("installed manifest is invalid: " + manifest.parse_failures[0])
    supported = {row.value for row in manifest.lists.get(("supported_assistants",), [])}
    if surface is not None and (surface == "generic" or surface not in supported):
        raise ValueError(f"observed surface {surface} is not specifically adopted; review assistant adoption")
    index = json_object(snapshot.read(snapshot.root / INDEX, max_bytes=65536), "capability index")
    selected = object_value(index.get("state_evidence"), "capability selection").get("selected_surface")
    if surface is None:
        surface = text(selected, "selected surface", 48)
        if re.fullmatch(r"[a-z][a-z0-9-]{0,47}", surface) is None or surface == "generic" or surface not in supported:
            raise ValueError("no named surface is selected and adopted for runtime review")
    path = capability_record_path(surface)
    if (index.get("schema_version") != CAPABILITY_INDEX_SCHEMA_VERSION
            or index.get("capability_kind") != CAPABILITY_INDEX_KIND
            or selected != surface
            or object_value(index.get("surfaces"), "capability surfaces").get(surface) != path):
        raise ValueError(f"observed surface {surface} differs from the selected installed capability")
    record = json_object(snapshot.read(snapshot.root / path, max_bytes=65536), "surface capability")
    state = object_value(record.get("surface_state"), "surface state")
    if (record.get("schema_version") != SURFACE_CAPABILITY_SCHEMA_VERSION
            or record.get("capability_kind") != SURFACE_CAPABILITY_KIND or record.get("assistant_surface") != surface
            or state.get("overall") not in ("supported", "limited") or state.get("selected_for_target") != "yes"
            or state.get("verified_for_target") != "yes" or state.get("evidence_state") != "current"):
        raise ValueError("selected surface capability is not verified for this target")
    return surface, record


def entry_bytes(snapshot: ContextInputSnapshot, record: dict, runtime: dict | None, now: float) -> bytes:
    entry = object_value(record.get("instruction_loading"), "instruction loading")
    fresh(entry, runtime, now)
    if entry.get("route") != "supported":
        raise ValueError("selected surface does not verify instruction delivery")
    entry_path = request_path(entry.get("selected_entry_path"))
    return snapshot.read(snapshot.root / entry_path, max_bytes=256 * 1024)


def capability(snapshot: ContextInputSnapshot, runtime: dict, now: float) -> dict:
    _, record = selected_record(snapshot, runtime["surface"])
    raw = entry_bytes(snapshot, record, runtime, now)
    if sha(raw) != runtime["entry_sha256"]:
        raise ValueError("the observed instruction entry does not match current target bytes; reload it")
    return record


def transport_limits(snapshot: ContextInputSnapshot, record: dict, runtime: dict | None, now: float) -> dict:
    from delegation_evidence import _validate_policy_limits
    transport = object_value(record.get("subagent_delegation"), "delegation capability")
    fresh(transport, runtime, now)
    if (transport.get("route") != "supported" or transport.get("dispatch_backend") not in ("native", "external")
            or transport.get("explicit_delegation") != "supported" or transport.get("tool_restrictions") != "supported"
            or transport.get("dispatch_backend") == "native" and transport.get("native_subagents") != "supported"
            or transport.get("worker_context_mode") not in ("isolated-explicit", "inherited-measured")):
        raise ValueError("no verified bounded dispatch route; keep the obligation with the primary")
    policy = json_object(snapshot.read(snapshot.root / POLICY, max_bytes=65536), "delegation policy")
    if policy.get("state") != "enabled":
        raise ValueError("target delegation policy is not enabled")
    _, _, policy_limits = _validate_policy_limits(policy)
    return policy_limits


def adoption_readiness(target: Path, *, now: float | None = None) -> dict:
    """Assess stored prerequisites only, never infer what the live host loaded."""
    now = time.time() if now is None else now
    result = {"schema_version": 1, "report_kind": "alatyr-runtime-adoption-readiness",
              "selected_surface": None, "instruction_review": {}, "worker_review": {},
              "live_observation_verified": False, "native_interception_verified": False,
              "authorization_granted": False, "acceptance_granted": False}
    pending = {"state": "awaiting-live-observation",
               "reason": "Stored prerequisites are present; review exact client delivery and current observations."}
    try:
        with ContextInputSnapshot(target.resolve(), regular_files_only=True, max_inputs=5) as snapshot:
            surface, record = selected_record(snapshot)
            result["selected_surface"] = surface
            entry_bytes(snapshot, record, None, now)
            result["instruction_review"] = pending
            try:
                transport_limits(snapshot, record, None, now)
            except (OSError, ValueError, RuntimeError) as exc:
                result["worker_review"] = {"state": "capability-review-required", "reason": str(exc)[:500]}
            else:
                result["worker_review"] = pending
    except (OSError, ValueError, RuntimeError) as exc:
        result["instruction_review"] = {"state": "capability-review-required", "reason": str(exc)[:500]}
        result["worker_review"] = {"state": "instruction-review-required", "reason": "Qualify the selected instruction route first."}
    return result


def dispatch(snapshot: ContextInputSnapshot, record: dict, runtime: dict, plan: object,
             now: float) -> tuple[dict, str, dict]:
    from delegation_evidence import CHARACTERS_PER_WORD_LIMIT, enforce_character_limit

    policy_limits = transport_limits(snapshot, record, runtime, now)
    plan = fields(plan, {"attempt_id", "issued_at", "question", "obligation_ids", "observation_ref", "context_path", "context_sha256",
                         "max_context_words", "limits"}, "worker plan")
    text(plan["attempt_id"], "attempt_id", 128)
    bound_evidence(snapshot, fields(plan["observation_ref"], {"path", "sha256"}, "observation reference"),
                   "checkpoint and counter delivery evidence")
    issued = integer(plan["issued_at"], "issued_at", 1, int(now))
    question = text(plan["question"], "worker question", 500)
    obligations = strings(plan["obligation_ids"], "assigned obligation IDs", minimum=1)
    limits = fields(plan["limits"], set(WORK_LIMITS), "worker limits")
    for key, maximum in WORK_LIMITS.items():
        integer(limits[key], key, 1, maximum)
    if limits["no_progress_seconds"] > limits["elapsed_seconds"]:
        raise ValueError("no-progress limit exceeds elapsed limit")
    word_limit = integer(plan["max_context_words"], "max_context_words", 1, policy_limits["max_context_words_total"])
    raw = snapshot.read(snapshot.root / request_path(plan["context_path"]),
                        max_bytes=word_limit * CHARACTERS_PER_WORD_LIMIT * 4)
    payload = raw.decode("utf-8")
    if sha(raw) != digest(plan["context_sha256"], "worker context"):
        raise ValueError("worker context changed after preparation")
    words = len(payload.split())
    if not words or words > word_limit:
        raise ValueError(f"worker context has {words} words; allocation is {word_limit}")
    enforce_character_limit(len(payload), word_limit, "worker context")
    header, separator, body = raw.partition(b"\n")
    if (not separator or not body.strip() or json_object(header, "worker payload header") != {
            "mode": "inspect-only", "question": question, "obligation_ids": obligations}):
        raise ValueError("worker payload must bind the exact inspect-only question and assigned obligation IDs")
    binding = {"runtime": {key: value for key, value in runtime.items() if key != "observed_at"},
               "plan": plan, "inputs": {path.relative_to(snapshot.root).as_posix(): value
                                         for path, value in snapshot.inputs.items()}}
    return plan, canonical_sha(binding), {
        "issued_at": issued, "words": words, "characters": len(payload)}


COUNTERS = ("tool_calls", "uncached_input_tokens", "cache_read_tokens")
CHECKPOINT_FIELDS = {"admission_sha256", "worker_id", "observed_at", "progress_count", "progress_sha256", "terminal", *COUNTERS}


def require_continuation(previous: object, current: dict, proofs: list) -> None:
    if previous is None:
        return
    previous = fields(previous, CHECKPOINT_FIELDS, "previous worker checkpoint")
    if (previous["admission_sha256"] != current["admission_sha256"] or previous["worker_id"] != current["worker_id"]
            or previous["terminal"] is not False):
        raise ValueError("a different or stopped worker cannot continue this attempt")
    count = integer(previous["progress_count"], "previous progress count", 0, len(proofs))
    if canonical_sha(proofs[:count]) != previous["progress_sha256"]:
        raise ValueError("continuation must retain earlier progress unchanged, including first observation timestamps")
    for key in ("observed_at", *COUNTERS):
        integer(previous[key], "previous " + key, 0, current[key])


def progress(snapshot: ContextInputSnapshot, plan: dict, runtime: dict, value: object,
             previous: object, admission: str, now: float) -> tuple[list[str], dict]:
    row = fields(value, {"worker_id", "attempt_id", "parent_session_id", "observed_at", "tool_calls", "uncached_input_tokens", "cache_read_tokens",
                         "progress"}, "worker observation")
    if (text(row["worker_id"], "worker_id", 128) == runtime["session_id"]
            or row["attempt_id"] != plan["attempt_id"] or row["parent_session_id"] != runtime["session_id"]):
        raise ValueError("reported worker does not belong to this parent and attempt")
    start = plan["issued_at"]
    observed = integer(row["observed_at"], "worker observed_at", start, int(now))
    if now - observed > MAX_AGE:
        raise ValueError("worker observation is stale; stop and report partial evidence")
    counters = {key: integer(row[key], key, 0, 2**53 - 1) for key in COUNTERS}
    proofs = row["progress"]
    if not isinstance(proofs, list) or len(proofs) > len(plan["obligation_ids"]):
        raise ValueError("progress requires at most one first evidence claim per assigned obligation")
    checkpoint = {"admission_sha256": admission, "worker_id": row["worker_id"], "observed_at": observed,
                  "progress_count": len(proofs), "progress_sha256": canonical_sha(proofs), **counters}
    require_continuation(previous, checkpoint, proofs)
    covered, seen = set(), set()
    last_progress = start
    longest_gap = 0
    for item in proofs:
        item = fields(item, {"obligation_id", "first_observed_at", "path", "sha256"}, "progress evidence")
        obligation = text(item["obligation_id"], "progress obligation ID")
        if obligation not in plan["obligation_ids"] or obligation in covered:
            raise ValueError("progress cannot duplicate or expand the assigned obligations")
        stamp = integer(item["first_observed_at"], "first_observed_at", last_progress, observed)
        proof = bound_evidence(snapshot, item, "progress evidence")
        if proof in seen or proof in (plan["context_sha256"], plan["observation_ref"]["sha256"]):
            raise ValueError("progress requires distinct evidence, not a reread of the packet or telemetry setup")
        covered.add(obligation)
        seen.add(proof)
        longest_gap = max(longest_gap, stamp - last_progress)
        last_progress = stamp
    measured = {"tool_calls": counters["tool_calls"], "input_tokens": counters["uncached_input_tokens"] + counters["cache_read_tokens"],
                "elapsed_seconds": int(now) - start, "no_progress_seconds": max(longest_gap, int(now) - last_progress)}
    stops = [key for key, value in measured.items() if value >= plan["limits"][key]]
    if covered == set(plan["obligation_ids"]):
        stops.append("return-for-primary-review")
    return stops, {"worker_id": row["worker_id"], "measured": measured,
                   "checkpoint": {**checkpoint, "terminal": bool(stops)},
                   "unreported_obligation_ids": [item for item in plan["obligation_ids"] if item not in covered]}


def review(target: Path, phase: str, payload: dict, *, now: float | None = None) -> dict:
    from lifecycle_checkpoints import decision

    now = time.time() if now is None else now
    if phase not in PHASES:
        raise ValueError("invalid runtime review phase")
    required = {"runtime"}
    if phase in ("dispatch", "progress"):
        required.add("plan")
    if phase == "progress":
        required.update({"admission_sha256", "observation", "previous_checkpoint"})
    try:
        fields(payload, required, "runtime review")
        runtime = fields(payload["runtime"], {"surface", "runtime_variant", "client_version", "provider", "model",
                                            "session_id", "cwd", "entry_sha256", "observed_at"}, "active runtime")
        stamp = integer(runtime["observed_at"], "runtime observed_at", 1, int(now))
        if now - stamp > MAX_AGE:
            raise ValueError("active runtime observation is stale")
        for key in set(runtime) - {"observed_at", "cwd", "entry_sha256"}:
            text(runtime[key], key, 128)
        if re.fullmatch(r"[a-z][a-z0-9-]{0,47}", runtime["surface"]) is None:
            raise ValueError("invalid observed assistant surface")
        cwd = Path(text(runtime["cwd"], "active cwd", 4096))
        if not cwd.is_absolute() or cwd.resolve(strict=True) != target:
            raise ValueError("active session cwd does not match the reviewed target root")
        digest(runtime["entry_sha256"], "observed instruction entry")
        with ContextInputSnapshot(target, regular_files_only=True, max_inputs=40) as snapshot:
            record = capability(snapshot, runtime, now)
            if phase in ("inspect", "modify"):
                result = decision("runtime-matched", "Observed instruction delivery matches the selected surface; current authorization still applies.")
            else:
                plan, admission, measurement = dispatch(snapshot, record, runtime, payload["plan"], now)
                if phase == "dispatch":
                    if now - plan["issued_at"] > MAX_AGE or now - plan["issued_at"] >= plan["limits"]["no_progress_seconds"]:
                        raise ValueError("worker plan is too old for initial dispatch")
                    result = {**decision("dispatch-reviewed", "Launch only the exact packet with verified bounded observation; no native cutoff is established."),
                              "admission_sha256": admission, "context": measurement, "limits": plan["limits"]}
                else:
                    if digest(payload["admission_sha256"], "retained admission") != admission:
                        raise ValueError("worker attempt, client, packet, policy or allocation changed since dispatch")
                    stops, observed = progress(snapshot, plan, runtime, payload["observation"],
                                               payload["previous_checkpoint"], admission, now)
                    status = ("return-for-primary-review" if "return-for-primary-review" in stops else
                              "return-partial" if stops else "continue-reviewed")
                    result = {**decision(status,
                                         "Stop work and return the evidence to the primary." if stops else
                                         "Continue bounded work on the same obligations; no evidence or action is accepted here.", block=bool(stops)),
                              "stop_reasons": stops, **observed}
        return result
    except (OSError, UnicodeError, ValueError, RuntimeError, RecursionError) as exc:
        return decision("inspect-only" if phase == "inspect" else "runtime-review-required",
                        str(exc)[:500], block=phase != "inspect")
