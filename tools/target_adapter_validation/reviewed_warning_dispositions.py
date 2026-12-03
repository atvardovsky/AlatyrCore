"""Opt-in exact historical notices, separate from generic severity overrides."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
from pathlib import Path

from retained_evidence import (
    MAX_INDEX_BYTES, bound_file, exact_path, historical_artifact,
    load_retention_bindings, read_regular, strict_json,
)

HISTORICAL_CODES = frozenset({
    "APPROVAL_PATCH_CHANGED", "APPROVAL_PLAN_FILE_MISSING", "APPROVAL_PLAN_HASH_MISMATCH",
    "ENGINEERING_EVIDENCE_SNAPSHOT_HISTORICAL", "PACKAGE_SNAPSHOT_HISTORICAL",
    "TASK_CLOSURE_BLOCKED", "TASK_CLOSURE_PROVISIONAL", "TASK_PUBLICATION_HISTORICAL",
})
LIMITATION_CODE = "DELEGATION_SHARED_WRITE_ISOLATION"


class ReviewedDispositions:
    def __init__(self, sink, selected: Path):
        self.sink = sink
        self.name = exact_path(str(selected.relative_to(sink.target)) if selected.is_absolute() else str(selected))
        if sink.validation_scope != "full" or sink.approval_archive_mode != "full":
            raise ValueError("reviewed dispositions require full validation and full approval audit")
        raw = read_regular(sink.context, self.name, limit=MAX_INDEX_BYTES)
        data = strict_json(raw)
        fields = {"schema_version", "record_kind", "authority", "reviewed_by", "reviewed_at", "decision", "owner", "entries"}
        if (not isinstance(data, dict) or set(data) != fields or type(data["schema_version"]) is not int
                or data["schema_version"] != 1 or data["record_kind"] != "alatyr-reviewed-warning-dispositions"
                or data["authority"] != "none" or not isinstance(data["reviewed_by"], str)
                or not data["reviewed_by"].strip()):
            raise ValueError("invalid reviewed warning disposition contract")
        reviewed = datetime.fromisoformat(data["reviewed_at"].replace("Z", "+00:00"))
        if reviewed.tzinfo is None or reviewed > datetime.now(timezone.utc):
            raise ValueError("review time requires an offset and must not be in the future")
        for field in ("decision", "owner"):
            bound_file(sink.context, data[field])
            if data[field]["path"] == self.name or data[field]["path"].startswith(".ai/framework/"):
                raise ValueError("review requires independent target-owned decision and owner")
        entries = data["entries"]
        if not isinstance(entries, list) or not 1 <= len(entries) <= 4096:
            raise ValueError("review requires 1 to 4096 exact findings")
        self.entries = {}
        portable = set()
        self.used = set()
        unique_sources = set()
        source_bytes = 0
        self.decision = data["decision"]
        self.owner = data["owner"]
        self.index_digest = hashlib.sha256(raw).hexdigest()
        self._selected_key = None
        self._selected_authority: frozenset[str] = frozenset()
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"path", "sha256", "code", "message", "classification", "reason"}:
                raise ValueError("review entry must contain exact source/finding/classification fields")
            name = exact_path(entry["path"])
            if not isinstance(entry["sha256"], str) or re.fullmatch(r"[a-f0-9]{64}", entry["sha256"]) is None:
                raise ValueError("review must bind a full source SHA-256")
            code = entry["code"]
            if not isinstance(code, str) or code not in HISTORICAL_CODES | {LIMITATION_CODE}:
                raise ValueError("finding code is not an eligible historical advisory")
            expected = "acknowledged-known-limitation" if code == LIMITATION_CODE else "acknowledged-historical-gap"
            if entry["classification"] != expected:
                raise ValueError("review classification does not match finding kind")
            for field in ("reason", "message"):
                if not isinstance(entry[field], str) or not entry[field].strip() or len(entry[field]) > 4096:
                    raise ValueError("review requires a bounded literal message and concrete reason")
            if name in {self.name, data["decision"]["path"], data["owner"]["path"]}:
                raise ValueError("review cannot classify its own authority inputs")
            artifact = historical_artifact(sink.context, name, expected_sha256=entry["sha256"], purpose="historical-witness")
            if name not in unique_sources:
                source_bytes += len(artifact.content)
                unique_sources.add(name)
                if source_bytes > 64 * 1024 * 1024:
                    raise ValueError("reviewed source byte budget exceeded")
            key = (name, code, entry["message"])
            normalized = (name.casefold(), code, entry["message"])
            if normalized in portable:
                raise ValueError("duplicate reviewed finding identity")
            portable.add(normalized); self.entries[key] = entry

    def _current_authority(self) -> frozenset[str]:
        selected = frozenset(self.sink.rel(p).casefold()
                             for p in (*self.sink.approval_records, *self.sink.change_packages))
        if selected != self._selected_key:
            retained = load_retention_bindings(self.sink.context)
            aliases = (item.original_path.casefold() for item in retained.artifacts.values()
                       if item.storage_path.casefold() in selected) if retained and selected else ()
            self._selected_authority = selected.union(aliases)
            self._selected_key = selected
        return self._selected_authority

    def disposition(self, code, message, path, *, eligible):
        key = (path, code, message)
        entry = self.entries.get(key)
        if entry is None:
            return None
        if path.casefold() in self._current_authority() or not eligible:
            self.sink.error("REVIEWED_WARNING_CURRENT_CONFLICT", "historical review cannot classify selected or current authority", path)
            return None
        self.used.add(key)
        return {"original_level": "warning", "source": {"path": path, "sha256": entry["sha256"]},
                "index": {"path": self.name, "sha256": self.index_digest}, "decision": self.decision,
                "owner": self.owner, "classification": entry["classification"], "reason": entry["reason"],
                "authority": "none"}

    def finish(self):
        if self.used != self.entries.keys():
            raise ValueError("review contains unobserved, changed or current findings; no dispositions are accepted")
