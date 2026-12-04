"""Exact historical storage identities; never aliases for current authority."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
from typing import Any

MAX_INDEX_BYTES = 4 * 1024 * 1024
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024
MAX_ENTRIES = 4096
PURPOSES = frozenset({"historical-witness", "historical-package", "predecessor-verification"})
ROOTS = {"approval-record": ".ai/assistant/approvals/", "change-package": ".ai/assistant/change-packages/"}


def exact_path(value: Any) -> str:
    if (not isinstance(value, str) or not value or len(value) > 2048
            or any(ord(char) < 32 or ord(char) == 127 for char in value)
            or any(char in value for char in "*?[]\\:") or value.startswith("/")
            or any(part in {"", ".", ".."} for part in value.split("/"))
            or PurePosixPath(value).as_posix() != value):
        raise ValueError("retained evidence requires an exact target-relative path")
    return value


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


def strict_json(content: bytes):
    def reject_constant(value):
        raise ValueError("non-JSON constant: " + value)
    return json.loads(content.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant)


def read_regular(view, name: str, *, limit=MAX_ARTIFACT_BYTES) -> bytes:
    name = exact_path(name)
    path = view.target / name
    for candidate in (path, *path.parents):
        if candidate == view.target:
            break
        if candidate.is_symlink():
            raise ValueError("retained evidence must not traverse symlinks")
    before = path.stat()
    if not path.is_file() or before.st_nlink != 1:
        raise ValueError("retained evidence must be a single-linked regular file")
    # A cached validation snapshot is not a fresh retained-artifact read. Compare
    # with a bounded descriptor read, including equal-size/restored-mtime changes.
    flags = (
        os.O_RDONLY | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    )
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        if (opened.st_dev, opened.st_ino, opened.st_nlink, opened.st_size) != (before.st_dev, before.st_ino, 1, before.st_size):
            raise ValueError("retained file changed before descriptor acquisition")
        chunks = []; remaining = limit + 1
        while remaining:
            chunk = os.read(fd, min(65536, remaining))
            if not chunk:
                break
            chunks.append(chunk); remaining -= len(chunk)
        fresh = b"".join(chunks)
        final_descriptor = os.fstat(fd)
        # Windows path and descriptor views can report different timestamps.
        if (final_descriptor.st_size, final_descriptor.st_mtime_ns, final_descriptor.st_ctime_ns, final_descriptor.st_nlink) != (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns, opened.st_nlink):
            raise ValueError("retained descriptor changed during read")
    finally:
        os.close(fd)
    read = view.read_bytes_result(path, max_bytes=limit)
    after = path.stat()
    identity = lambda stat: (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_nlink)
    if read.error is not None or read.value is None or read.value != fresh or len(fresh) > limit or identity(before) != identity(after) or read.status != view.status(path):
        raise ValueError("retained evidence is unavailable, mutated or exceeds its byte limit")
    return read.value


def bound_file(view, ref, *, limit=MAX_ARTIFACT_BYTES):
    if not isinstance(ref, dict) or set(ref) != {"path", "sha256"}:
        raise ValueError("reference must contain exactly path and sha256")
    if not isinstance(ref["sha256"], str) or re.fullmatch(r"[a-f0-9]{64}", ref["sha256"]) is None:
        raise ValueError("reference must bind a full SHA-256")
    content = read_regular(view, ref["path"], limit=limit)
    if hashlib.sha256(content).hexdigest() != ref["sha256"]:
        raise ValueError("retained evidence hash mismatch: " + ref["path"])
    return content


@dataclass(frozen=True)
class RetainedArtifact:
    original_path: str
    storage_path: str
    content: bytes
    sha256: str


class RetentionIndex:
    """Validate the entire opt-in index before exposing a historical lookup."""

    def __init__(self, view, index: str):
        self.view = view
        self.index = exact_path(index)
        data = strict_json(read_regular(view, index, limit=MAX_INDEX_BYTES))
        if (not isinstance(data, dict) or set(data) != {"schema_version", "record_kind", "authority", "decision", "entries"}
                or type(data["schema_version"]) is not int or data["schema_version"] != 1
                or data["record_kind"] != "alatyr-retained-evidence-index" or data["authority"] != "none"):
            raise ValueError("invalid retained evidence index contract")
        bound_file(view, data["decision"])
        entries = data["entries"]
        if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_ENTRIES:
            raise ValueError("retained evidence index requires a bounded nonempty entry list")
        artifacts = {}
        names = set()
        destinations = set()
        total_bytes = 0
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"original_path", "retained_path", "sha256", "kind", "reason"}:
                raise ValueError("invalid retained evidence entry fields")
            original = exact_path(entry["original_path"])
            storage = exact_path(entry["retained_path"])
            root = ROOTS.get(entry["kind"]) if isinstance(entry["kind"], str) else None
            if (not root or not original.startswith(root) or "/" in original[len(root):]
                    or not original.endswith((".json", ".md"))
                    or not re.fullmatch(re.escape(root) + r"(?:archive|records)/\d{4}-(0[1-9]|1[0-2])/[^/]+", storage)
                    or Path(original).name != Path(storage).name):
                raise ValueError("retained kind/path is not an exact monthly historical artifact")
            if (original.casefold() in names or storage.casefold() in destinations
                    or (view.target / original).exists() or (view.target / original).is_symlink()
                    or not isinstance(entry["reason"], str) or not entry["reason"].strip()):
                raise ValueError("ambiguous, duplicate or unreviewed retained identity")
            if original == index or storage == index or data["decision"]["path"] in {original, storage}:
                raise ValueError("retained evidence cannot authorize its own storage binding")
            content = bound_file(view, {"path": storage, "sha256": entry["sha256"]})
            total_bytes += len(content)
            if total_bytes > 64 * 1024 * 1024:
                raise ValueError("retained evidence exceeds total byte budget")
            names.add(original.casefold()); destinations.add(storage.casefold())
            artifacts[original] = RetainedArtifact(original, storage, content, entry["sha256"])
        self.artifacts = artifacts

    def read(self, original_path: str, expected_sha256: str, *, purpose: str) -> RetainedArtifact:
        if purpose not in PURPOSES:
            raise ValueError("retained evidence cannot provide current authority")
        original_path = exact_path(original_path)
        artifact = self.artifacts.get(original_path)
        if artifact is None or expected_sha256 != artifact.sha256:
            raise ValueError("unregistered retained identity or consumer digest mismatch")
        content = bound_file(self.view, {"path": artifact.storage_path, "sha256": expected_sha256})
        if (self.view.target / original_path).exists() or content != artifact.content:
            raise ValueError("retained identity changed during historical consumption")
        return artifact


def load_retention_bindings(view):
    """The presence of the target-owned registry is explicit historical opt-in."""
    name = ".ai/assistant/retained-evidence-index.json"
    if not hasattr(view, "_historical_retention_index"):
        candidate = view.target / name
        present = view.status(candidate).exists
        view._historical_retention_index = RetentionIndex(view, name) if present or candidate.is_symlink() else None
    return view._historical_retention_index


def historical_artifact(view, name, *, purpose, expected_sha256=None):
    """Call only at an explicitly historical consumer; do not replace filesystem APIs."""
    if purpose not in PURPOSES:
        raise ValueError("retained evidence cannot provide current authority")
    name = exact_path(name)
    candidate = view.target / name
    if candidate.exists() or candidate.is_symlink():
        content = read_regular(view, name)
        digest = hashlib.sha256(content).hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError("historical consumer digest mismatch")
        return RetainedArtifact(name, name, content, digest)
    index = load_retention_bindings(view)
    item = index.artifacts.get(name) if index is not None else None
    if item is None:
        raise ValueError("unavailable historical identity: " + name)
    return index.read(name, expected_sha256 or item.sha256, purpose=purpose)
