"""Compatibility and provenance helpers for target-mutating source tools."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from target_validation_support import is_placeholder, load_manifest_object


ROOT = Path(__file__).resolve().parents[1]
SOURCE_TEMPLATE_TARGET = ROOT / "templates" / "target"


@dataclass(frozen=True)
class RepositoryState:
    available: bool
    revision: str
    dirty_paths: tuple[str, ...]
    dirty_path_count: int
    dirty_paths_truncated: bool
    dirty_paths_sha256: str


def _path_set_sha256(paths: list[str]) -> str:
    digest = hashlib.sha256()
    for path in sorted(set(paths)):
        digest.update(path.encode("utf-8", errors="surrogateescape"))
        digest.update(b"\0")
    return f"sha256:{digest.hexdigest()}"


def repository_state(root: Path, *, limit: int = 50) -> RepositoryState:
    """Read revision and dirty paths from one cross-platform Git status call."""

    if limit < 0:
        raise ValueError("repository-state path limit must be non-negative")

    result = subprocess.run(
        ["git", "status", "--porcelain=v2", "--branch", "-z", "--untracked-files=all"],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        return RepositoryState(False, "unavailable", (), 0, False, "unavailable")

    revision = "unavailable"
    paths: list[str] = []
    records = result.stdout.split(b"\0")
    expect_original_path = False
    for record in records:
        if expect_original_path:
            paths.append(record.decode("utf-8", errors="surrogateescape"))
            expect_original_path = False
            continue
        if not record:
            continue
        if record.startswith(b"# branch.oid "):
            revision = record[len(b"# branch.oid ") :].decode(
                "utf-8", errors="replace"
            )
            continue
        path: bytes | None = None
        if record.startswith((b"? ", b"! ")):
            path = record[2:]
        elif record.startswith(b"1 "):
            fields = record.split(b" ", 8)
            path = fields[8] if len(fields) == 9 else None
        elif record.startswith(b"2 "):
            fields = record.split(b" ", 9)
            path = fields[9] if len(fields) == 10 else None
            expect_original_path = path is not None
        elif record.startswith(b"u "):
            fields = record.split(b" ", 10)
            path = fields[10] if len(fields) == 11 else None
        if path is not None:
            paths.append(path.decode("utf-8", errors="surrogateescape"))
    unique_paths = list(dict.fromkeys(paths))
    return RepositoryState(
        True,
        revision,
        tuple(unique_paths[:limit]),
        len(unique_paths),
        len(unique_paths) > limit,
        _path_set_sha256(unique_paths),
    )


def source_revision(source_root: Path = ROOT) -> str:
    return repository_state(source_root, limit=1).revision


def dirty_paths(root: Path, *, limit: int = 50) -> list[str]:
    return list(repository_state(root, limit=limit).dirty_paths)


def worktree_state(root: Path) -> str:
    paths = dirty_paths(root, limit=1)
    return "dirty" if paths else "clean"


def file_sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha256(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def source_versions(source_root: Path = ROOT) -> dict[str, str]:
    return {
        "framework_version": (source_root / "VERSION").read_text(encoding="utf-8").strip(),
        "adapter_schema_version": (
            source_root / "ADAPTER_SCHEMA_VERSION"
        ).read_text(encoding="utf-8").strip(),
        "template_version": (
            source_root / "TEMPLATE_VERSION"
        ).read_text(encoding="utf-8").strip(),
    }


def source_template_target(target: Path, *, source_root: Path = ROOT) -> bool:
    """Return true for committed target templates in this source repository."""

    try:
        return target.resolve() == (source_root / "templates" / "target").resolve()
    except OSError:
        return False


def target_versions(target: Path) -> dict[str, str]:
    return manifest_versions(load_manifest_object(target / ".ai" / "alatyr.yaml"))


def manifest_versions(manifest: dict) -> dict[str, str]:
    framework = manifest.get("framework")
    framework = framework if isinstance(framework, dict) else {}
    return {
        "framework_version": str(framework.get("version", "")),
        "adapter_schema_version": str(manifest.get("schema_version", "")),
        "template_version": str(framework.get("template_version", "")),
    }


def unresolved_version(value: str) -> bool:
    return not value or is_placeholder(value)


def exact_git_revision(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value) is not None


def producer_head(root: Path) -> str | None:
    """Resolve producer HEAD without falling through to an enclosing checkout."""
    if not (root / ".git").exists():
        return None
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0")
    try:
        result = subprocess.run(["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=root,
                                env=environment, capture_output=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    revision = result.stdout.decode("ascii", errors="replace").strip()
    return revision if result.returncode == 0 and exact_git_revision(revision) else None


def assert_write_compatible(
    target: Path,
    *,
    tool_name: str,
    migration_staging: bool = False,
    source_root: Path = ROOT,
) -> None:
    """Reject target writes when the running source and target contract differ."""

    current = source_versions(source_root)
    manifest = load_manifest_object(target / ".ai/alatyr.yaml")
    installed = manifest_versions(manifest)
    mismatches = [
        f"{key}: target={installed[key] or '<missing>'} source={current[key]}"
        for key in sorted(current)
        if not unresolved_version(installed[key]) and installed[key] != current[key]
    ]
    if mismatches and not migration_staging:
        raise ValueError(
            f"{tool_name} refuses to write with mismatched Alatyr versions; "
            "run an explicit migration-staging operation first: "
            + "; ".join(mismatches)
        )
    framework = manifest.get("framework")
    pin = framework.get("source_commit") if isinstance(framework, dict) else None
    if not migration_staging and exact_git_revision(pin):
        observed = producer_head(source_root)
        if observed != pin:
            raise ValueError(f"{tool_name} refuses to write: framework.source_commit={pin}, producer HEAD="
                             f"{observed or 'unverified'}; use the pinned checkout or explicit migration staging")


def generation_provenance(
    target: Path,
    *,
    tool_name: str,
    source_root: Path = ROOT,
) -> dict[str, Any]:
    manifest_path = target / ".ai" / "alatyr.yaml"
    versions = source_versions(source_root)
    if source_template_target(target, source_root=source_root):
        return {
            "schema_version": 2,
            "provenance_kind": "source-template",
            "tool": tool_name,
            "source_revision": "source-template",
            "source_worktree_state": "clean",
            "source_dirty_paths": [],
            "source_dirty_path_count": 0,
            "source_dirty_paths_truncated": False,
            "source_dirty_paths_sha256": _path_set_sha256([]),
            "target_manifest": ".ai/alatyr.yaml",
            "target_manifest_digest": file_sha256(manifest_path)
            if manifest_path.is_file()
            else "unavailable",
            "target_worktree_state": "clean",
            "target_dirty_paths": [],
            "target_dirty_path_count": 0,
            "target_dirty_paths_truncated": False,
            "target_dirty_paths_sha256": _path_set_sha256([]),
            **versions,
        }
    source_state = repository_state(source_root)
    source_dirty_paths = (
        list(source_state.dirty_paths)
        if source_state.available
        else ["<git-state-unavailable>"]
    )
    try:
        same_repository = target.resolve() == source_root.resolve()
    except OSError:
        same_repository = False
    target_state = source_state if same_repository else repository_state(target)
    target_dirty_paths = (
        list(target_state.dirty_paths)
        if target_state.available
        else ["<git-state-unavailable>"]
    )
    return {
        "schema_version": 2,
        "tool": tool_name,
        "source_revision": source_state.revision,
        "source_worktree_state": "dirty" if source_dirty_paths else "clean",
        "source_dirty_paths": source_dirty_paths,
        "source_dirty_path_count": source_state.dirty_path_count,
        "source_dirty_paths_truncated": source_state.dirty_paths_truncated,
        "source_dirty_paths_sha256": source_state.dirty_paths_sha256,
        "target_manifest": ".ai/alatyr.yaml",
        "target_manifest_digest": file_sha256(manifest_path)
        if manifest_path.is_file()
        else "unavailable",
        "target_worktree_state": "dirty" if target_dirty_paths else "clean",
        "target_dirty_paths": target_dirty_paths,
        "target_dirty_path_count": target_state.dirty_path_count,
        "target_dirty_paths_truncated": target_state.dirty_paths_truncated,
        "target_dirty_paths_sha256": target_state.dirty_paths_sha256,
        **versions,
    }


def generation_provenance_from_manifest_text(
    target: Path,
    *,
    tool_name: str,
    manifest_text: str,
    source_root: Path = ROOT,
) -> dict[str, Any]:
    if source_template_target(target, source_root=source_root):
        return {
            "schema_version": 2,
            "provenance_kind": "source-template",
            "tool": tool_name,
            "source_revision": "source-template",
            "source_worktree_state": "clean",
            "source_dirty_paths": [],
            "source_dirty_path_count": 0,
            "source_dirty_paths_truncated": False,
            "source_dirty_paths_sha256": _path_set_sha256([]),
            "target_manifest": ".ai/alatyr.yaml",
            "target_manifest_digest": text_sha256(manifest_text),
            "target_worktree_state": "clean",
            "target_dirty_paths": [],
            "target_dirty_path_count": 0,
            "target_dirty_paths_truncated": False,
            "target_dirty_paths_sha256": _path_set_sha256([]),
            **source_versions(source_root),
        }
    provenance = generation_provenance(
        target,
        tool_name=tool_name,
        source_root=source_root,
    )
    provenance["target_manifest_digest"] = text_sha256(manifest_text)
    return provenance


DYNAMIC_GENERATED_BY_FIELDS = {
    "source_revision",
    "source_worktree_state",
    "source_dirty_paths",
    "source_dirty_path_count",
    "source_dirty_paths_truncated",
    "source_dirty_paths_sha256",
    "target_worktree_state",
    "target_dirty_paths",
    "target_dirty_path_count",
    "target_dirty_paths_truncated",
    "target_dirty_paths_sha256",
}


def normalized_generated_json(value: dict[str, Any]) -> dict[str, Any]:
    """Return a comparison-safe copy of a generated JSON object."""

    normalized = copy.deepcopy(value)
    normalized.pop("generated_by", None)
    return normalized


def generated_json_equivalent(expected: str, actual: str) -> bool:
    try:
        expected_object = json.loads(expected)
        actual_object = json.loads(actual)
    except json.JSONDecodeError:
        return expected == actual
    if not isinstance(expected_object, dict) or not isinstance(actual_object, dict):
        return expected_object == actual_object
    return normalized_generated_json(expected_object) == normalized_generated_json(
        actual_object
    )


def generation_provenance_errors(
    value: Any,
    *,
    expected_tool: str | None = None,
) -> list[str]:
    if not isinstance(value, dict):
        return ["generated_by must be an object"]
    required = {
        "schema_version",
        "tool",
        "source_revision",
        "source_worktree_state",
        "source_dirty_paths",
        "source_dirty_path_count",
        "source_dirty_paths_truncated",
        "source_dirty_paths_sha256",
        "target_manifest",
        "target_manifest_digest",
        "target_worktree_state",
        "target_dirty_paths",
        "target_dirty_path_count",
        "target_dirty_paths_truncated",
        "target_dirty_paths_sha256",
        "framework_version",
        "adapter_schema_version",
        "template_version",
    }
    missing = sorted(required - set(value))
    errors = [f"generated_by missing {field}" for field in missing]
    if value.get("schema_version") != 2:
        errors.append("generated_by.schema_version must be 2")
    if expected_tool is not None and value.get("tool") != expected_tool:
        errors.append(
            f"generated_by.tool must be {expected_tool}, got {value.get('tool')}"
        )
    if value.get("source_worktree_state") not in {"clean", "dirty"}:
        errors.append("generated_by.source_worktree_state must be clean or dirty")
    if value.get("target_worktree_state") not in {"clean", "dirty"}:
        errors.append("generated_by.target_worktree_state must be clean or dirty")
    for field in ["source_dirty_paths", "target_dirty_paths"]:
        paths = value.get(field)
        if not isinstance(paths, list) or not all(
            isinstance(path, str) and path for path in paths
        ):
            errors.append(f"generated_by.{field} must be a string list")
    for prefix in ["source", "target"]:
        paths = value.get(f"{prefix}_dirty_paths")
        count = value.get(f"{prefix}_dirty_path_count")
        truncated = value.get(f"{prefix}_dirty_paths_truncated")
        digest = value.get(f"{prefix}_dirty_paths_sha256")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            errors.append(
                f"generated_by.{prefix}_dirty_path_count must be a non-negative integer"
            )
        if not isinstance(truncated, bool):
            errors.append(
                f"generated_by.{prefix}_dirty_paths_truncated must be boolean"
            )
        if not (
            digest == "unavailable"
            or isinstance(digest, str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
        ):
            errors.append(f"generated_by.{prefix}_dirty_paths_sha256 is invalid")
        if isinstance(paths, list) and isinstance(count, int):
            unavailable_marker = (
                paths == ["<git-state-unavailable>"]
                and count == 0
                and truncated is False
                and digest == "unavailable"
            )
            if unavailable_marker:
                continue
            if count < len(paths):
                errors.append(
                    f"generated_by.{prefix}_dirty_path_count is smaller than retained paths"
                )
            if truncated is False and count != len(paths):
                errors.append(
                    f"generated_by.{prefix}_dirty_path_count differs from untruncated paths"
                )
            if truncated is True and count <= len(paths):
                errors.append(
                    f"generated_by.{prefix}_dirty_paths_truncated lacks omitted paths"
                )
    return errors


def source_template_provenance_errors(
    value: Any,
    *,
    expected_tool: str | None = None,
) -> list[str]:
    """Validate stable provenance for committed source template artifacts."""

    errors = generation_provenance_errors(value, expected_tool=expected_tool)
    if not isinstance(value, dict):
        return errors
    if value.get("provenance_kind") != "source-template":
        errors.append("generated_by.provenance_kind must be source-template")
    if value.get("source_revision") != "source-template":
        errors.append("generated_by.source_revision must be source-template")
    if value.get("source_dirty_paths") != []:
        errors.append("generated_by.source_dirty_paths must be empty in source templates")
    if value.get("target_dirty_paths") != []:
        errors.append("generated_by.target_dirty_paths must be empty in source templates")
    if value.get("source_worktree_state") != "clean":
        errors.append("generated_by.source_worktree_state must be clean in source templates")
    if value.get("target_worktree_state") != "clean":
        errors.append("generated_by.target_worktree_state must be clean in source templates")
    for prefix in ["source", "target"]:
        if value.get(f"{prefix}_dirty_path_count") != 0:
            errors.append(
                f"generated_by.{prefix}_dirty_path_count must be zero in source templates"
            )
        if value.get(f"{prefix}_dirty_paths_truncated") is not False:
            errors.append(
                f"generated_by.{prefix}_dirty_paths_truncated must be false in source templates"
            )
        if value.get(f"{prefix}_dirty_paths_sha256") != _path_set_sha256([]):
            errors.append(
                f"generated_by.{prefix}_dirty_paths_sha256 must bind an empty set"
            )
    return errors
