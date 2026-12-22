#!/usr/bin/env python3
"""Compare explicit deployable Git paths and selected evidence; never publish."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

from target_validation_support import is_target_relative_path
from path_spec import logical_path
from candidate_git import COMMIT, MAX_OUTPUT, _clean_candidate, _git, require_local_objects

MAX_PATHS = 64


def _paths(paths: list[str], label: str = "required project paths") -> list[str]:
    if not isinstance(paths, list) or not 1 <= len(paths) <= MAX_PATHS:
        raise ValueError(f"select 1 to {MAX_PATHS} exact {label}")
    for path in paths:
        if (not isinstance(path, str) or len(path) > 1024 or not is_target_relative_path(path)
                or "\\" in path or "\x00" in path or path != PurePosixPath(path).as_posix()
                or any(part in {".", "..", ".git"} for part in path.split("/"))):
            raise ValueError(f"{label} must be contained POSIX file/subtree names")
        logical_path(path, pattern=True)  # Glyphs remain literal Git names, never patterns.
    if len(set(paths)) != len(paths):
        raise ValueError(f"{label} must not be duplicated")
    return paths


def _entries(target: Path, revision: str, paths: list[str]) -> dict[str, tuple[str, str, str]]:
    result = {}
    for row in _git(target, "ls-tree", "-t", "-z", "--full-tree", revision, "--", *paths).split(b"\0"):
        if not row:
            continue
        metadata, separator, name = row.partition(b"\t")
        parts = metadata.split()
        if not separator or len(parts) != 3:
            raise ValueError("Git returned an invalid tree entry")
        path = name.decode("utf-8")
        mode, kind, oid = (part.decode("ascii") for part in parts)
        if path in result or kind not in {"blob", "tree", "commit"} or not COMMIT.fullmatch(oid):
            raise ValueError("Git returned unsupported or duplicate tree entries")
        result[path] = (mode, kind, oid)
    return result




def publication_preflight(target: Path, source_revision: str, candidate_revision: str,
                          required_paths: list[str], *, absent_paths: list[str] | None = None,
                          context_index: str | None = None, context_paths: list[str] | None = None,
                          test_commands: list[str] | None = None) -> dict:
    paths = _paths(required_paths)
    absent = _paths(absent_paths, "absent paths") if absent_paths else []
    leaves = _paths(context_paths, "context paths") if context_paths else []
    if bool(context_index) != bool(leaves):
        raise ValueError("select --context-index and at least one --context-path together")
    commands = test_commands or []
    if (len(commands) > MAX_PATHS or any(not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,128}", name) for name in commands)
            or len(set(commands)) != len(commands)):
        raise ValueError("select bounded unique canonical test command IDs")
    # Refuse partial-clone discovery before any object lookup could fetch data.
    require_local_objects(target)
    for revision in (source_revision, candidate_revision):
        if not isinstance(revision, str) or not COMMIT.fullmatch(revision):
            raise ValueError("source and candidate must be immutable full lowercase Git commit IDs")
        resolved = _git(target, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode("ascii").strip()
        if resolved != revision:
            raise ValueError("source and candidate must identify exact local commits")
    source = _entries(target, source_revision, paths)
    candidate = _entries(target, candidate_revision, paths)
    failures = []
    for path in paths:
        left, right = source.get(path), candidate.get(path)
        if left is None or right is None:
            failures.append({"path": path, "reason": "required path is missing in source or candidate"})
        elif left[1] == "commit" or right[1] == "commit":
            failures.append({"path": path, "reason": "selected gitlink contents are not supported"})
        elif left != right:
            failures.append({"path": path, "reason": "required Git object type, mode or content differs"})
    if absent:
        forbidden = _entries(target, candidate_revision, absent)
        failures.extend({"path": path, "reason": "retired or forbidden path still exists in candidate"}
                        for path in absent if path in forbidden)
    if not failures and (leaves or commands):
        from publication_candidate_evidence import context_failures, test_evidence_failures

        _clean_candidate(target, candidate_revision)
        entries = lambda selected: _entries(target, candidate_revision, selected)
        if leaves:
            _paths([context_index], "context index paths")
            failures.extend(context_failures(target, context_index, leaves, entries))
        if commands:
            failures.extend(test_evidence_failures(target, candidate_revision, commands, entries))
        _clean_candidate(target, candidate_revision)
    return {"schema_version": 1, "report_kind": "alatyr-publication-preflight",
            "state": "different" if failures else "selected-tree-equivalent",
            "source_revision": source_revision, "candidate_revision": candidate_revision,
            "required_paths": paths, "absent_paths": absent, "context_index": context_index,
            "context_paths": leaves, "test_commands": commands, "failures": failures,
            "authorization_granted": False,
            "scope_completeness": "target-review-required",
            "publication_performed": False, "live_remote_verified": False,
            "limitation": "Selected Git paths and explicitly requested evidence only. Evidence is inspected, not executed or independently attested. Unselected paths, external gitlink contents and runtime behavior are not validated. Consume this exact candidate ID or repeat the comparison. Existing closure/publication checks still apply."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--candidate-ref", required=True)
    parser.add_argument("--path", action="append", required=True)
    parser.add_argument("--absent-path", action="append")
    parser.add_argument("--context-index")
    parser.add_argument("--context-path", action="append")
    parser.add_argument("--require-test-command", action="append")
    args = parser.parse_args()
    try:
        result = publication_preflight(
            args.target.resolve(), args.source_ref, args.candidate_ref, args.path,
            absent_paths=args.absent_path, context_index=args.context_index,
            context_paths=args.context_path, test_commands=args.require_test_command,
        )
        print(json.dumps(result, indent=2))
        return 1 if result["failures"] else 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"state": "unavailable", "error": str(exc), "publication_performed": False}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
