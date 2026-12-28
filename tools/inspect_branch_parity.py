#!/usr/bin/env python3
"""Compare committed product paths across local Git refs without publishing."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from cli_inputs import Once
from publication_preflight import COMMIT, _entries, _git, _paths, require_local_objects


MAX_PREVIEW = 64


def resolve(target: Path, value: str, side: str) -> str:
    if not value or len(value) > 1024 or any(ord(char) < 32 for char in value):
        raise ValueError(f"{side} requires a bounded local Git ref")
    try:
        revision = _git(target, "rev-parse", "--verify", "--end-of-options", value + "^{commit}").decode("ascii").strip()
    except ValueError as exc:
        raise ValueError(f"{side} does not resolve to an available local Git commit: {value}") from exc
    if not COMMIT.fullmatch(revision):
        raise ValueError(f"Git did not return an exact {side} commit")
    return revision


def covers(path: str, scope: str) -> bool:
    return path == scope or path.startswith(scope + "/")


def compare(target: Path, base: str, head: str, include: list[str], exclude: list[str]) -> dict:
    required = _paths(include, "included paths") if include else []
    ignored = _paths(exclude, "excluded paths") if exclude else []
    if any(covers(path, excluded) for path in required for excluded in ignored):
        raise ValueError("an excluded path cannot mask an entire explicitly included path")
    root = _git(target, "rev-parse", "--show-toplevel").decode("utf-8").rstrip("\r\n")
    if not root or Path(root).resolve() != target:
        raise ValueError("branch parity requires the Git worktree root")
    require_local_objects(target)
    left = resolve(target, base, "base")
    right = resolve(target, head, "head")
    if required:
        paths = _entries(target, left, required).keys() | _entries(target, right, required).keys()
        missing = [path for path in required if path not in paths]
        if missing:
            raise ValueError("included paths are absent from both commits: " + ", ".join(missing)[:500])
    diff = _git(target, "-c", "diff.relative=false", "diff", "--name-only", "-z", "--no-renames", "--no-ext-diff",
                "--ignore-submodules=none", left, right, "--", *required)
    changed = [path.decode("utf-8") for path in diff.split(b"\0") if path]
    differences = [path for path in changed if not any(covers(path, exclusion) for exclusion in ignored)]
    return {"state": "different" if differences else "selected-tree-equivalent",
            "base_revision": left, "head_revision": right, "included_paths": required, "excluded_paths": ignored,
            "differences": differences[:MAX_PREVIEW], "difference_count": len(differences),
            "differences_truncated": len(differences) > MAX_PREVIEW,
            "excluded_difference_count": len(changed) - len(differences)}


def promotion(target: Path, source: str, candidate: str, destination: str,
              include: list[str], exclude: list[str]) -> dict:
    """Compare product trees, never qualify an adapter on a product-only branch."""
    if not all(COMMIT.fullmatch(value) for value in (source, candidate, destination)):
        raise ValueError("promotion requires three exact lowercase commit IDs")
    protected = _paths(exclude, "protected exclusions") if exclude else [".ai"]
    if ".ai" not in protected:
        raise ValueError("product promotion must protect .ai")
    if any(covers(path, ignored) or covers(ignored, path) for path in include for ignored in protected):
        raise ValueError("review scope must be disjoint from protected exclusions")
    report = compare(target, source, candidate, include, protected)
    if (report["base_revision"], report["head_revision"]) != (source, candidate):
        raise ValueError("promotion refs must be exact commit objects")
    from merge_support import check_merge_checkout, clean_merge_candidate
    check_merge_checkout(target, destination, candidate)
    manifest = ".ai/alatyr.yaml"
    if _entries(target, source, [manifest]).get(manifest, ("",))[0] not in {"100644", "100755"}:
        raise ValueError("reviewed source must contain a committed adapter manifest")
    if any(_entries(target, revision, protected) for revision in (destination, candidate)):
        raise ValueError("protected support paths must be absent from both product revisions")
    # Check the whole incoming change even for selective promotion. A path
    # outside the review must never disappear behind a filtered tree diff.
    raw = _git(target, "-c", "diff.relative=false", "diff", "--name-only", "-z", "--no-renames",
               "--no-ext-diff", "--ignore-submodules=none", destination, candidate, "--")
    changed = [path.decode("utf-8") for path in raw.split(b"\0") if path]
    if not changed or (include and any(not any(covers(path, root) for root in include) for path in changed)):
        raise ValueError("destination delta is empty or contains unreviewed changes outside the selected scope")
    clean_merge_candidate(target, candidate)
    return {**report, "destination_base": destination, "reviewed_support_revision": source,
            "candidate_revision": candidate, "product_change_count": len(changed),
            "product_changes": changed[:MAX_PREVIEW], "product_changes_truncated": len(changed) > MAX_PREVIEW,
            "support_validated": False, "merge_ready": False,
            "next_action": "Verify support on the reviewed source separately; review owners, product tests and approval for this exact triple."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, type=Path, action=Once)
    parser.add_argument("--base", required=True, action=Once)
    parser.add_argument("--head", required=True, action=Once)
    parser.add_argument("--destination-base", action=Once, help="Bind a governed source and a clean, support-free product candidate to this exact destination commit.")
    parser.add_argument("--include", action="append", default=[])
    parser.add_argument("--exclude", action="append", default=[])
    args = parser.parse_args()
    common = {"schema_version": 1, "report_kind": "alatyr-branch-parity",
              "authorization_granted": False, "acceptance_granted": False, "live_remote_verified": False}
    try:
        target = args.target.resolve(strict=True)
        if args.destination_base is not None:
            common["report_kind"] = "alatyr-product-promotion"
            result = promotion(target, args.base, args.head, args.destination_base, args.include, args.exclude)
        else:
            result = compare(target, args.base, args.head, args.include, args.exclude)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({**common, "state": "unavailable", "reason": str(exc)[:500]}))
        return 2
    print(json.dumps({**common, **result}))
    return 1 if result["difference_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
