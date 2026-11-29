#!/usr/bin/env python3
"""Audit disk pressure and prune explicitly allowlisted stale artifacts."""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 1
DEFAULT_OLDER_DAYS = 7
DEFAULT_TOP = 10
MAX_OLDER_DAYS = 3650
MAX_TOP = 50
GIB = 1024**3


class GuardError(ValueError):
    """Invalid guard configuration or unsafe operation."""


@dataclass(frozen=True)
class Candidate:
    path: Path
    bytes: int
    newest_mtime: float
    kind: str
    allowed_root: Path

    def as_json(self, now: float) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "bytes": self.bytes,
            "age_days": round(max(0.0, (now - self.newest_mtime) / 86400), 2),
            "kind": self.kind,
        }


def _target(value: str) -> Path:
    target = Path(value).expanduser().resolve()
    if not target.is_dir():
        raise GuardError(f"target is not a directory: {value}")
    return target


def _allocated(stat: os.stat_result) -> int:
    blocks = getattr(stat, "st_blocks", 0)
    return blocks * 512 if blocks else stat.st_size


def entry_stats(path: Path) -> tuple[int, float]:
    """Return allocated bytes and newest mtime without following symlinks."""

    try:
        info = path.lstat()
    except OSError:
        return 0, 0.0
    if path.is_symlink() or not path.is_dir():
        return _allocated(info), info.st_mtime
    total = 0
    newest = 0.0
    for directory, dirnames, filenames in os.walk(
        path, topdown=True, followlinks=False
    ):
        current = Path(directory)
        dirnames[:] = [
            name for name in dirnames if not (current / name).is_symlink()
        ]
        for name in filenames:
            child = current / name
            try:
                child_info = child.lstat()
            except OSError:
                continue
            total += _allocated(child_info)
            newest = max(newest, child_info.st_mtime)
    return total, newest or info.st_mtime


def _inside(path: Path, root: Path) -> bool:
    try:
        return path.resolve().is_relative_to(root.resolve())
    except OSError:
        return False


def _target_root(target: Path, value: str) -> Path:
    relative = Path(value)
    if relative.is_absolute():
        raise GuardError(f"target root must be relative: {value}")
    root = (target / relative).resolve()
    if not _inside(root, target) or root == target:
        raise GuardError(f"target root escapes the target: {value}")
    if root.is_symlink():
        raise GuardError(f"target root must not be a symlink: {value}")
    if not root.is_dir():
        raise GuardError(f"target root is not a directory: {value}")
    return root


def _target_candidates(
    root: Path,
    cache_names: set[str],
    cutoff: float,
) -> Iterable[Candidate]:
    if cache_names:
        for directory, dirnames, _ in os.walk(root, topdown=True, followlinks=False):
            current = Path(directory)
            keep: list[str] = []
            for name in dirnames:
                child = current / name
                if child.is_symlink():
                    continue
                if name in cache_names:
                    size, newest = entry_stats(child)
                    if newest < cutoff:
                        yield Candidate(child, size, newest, "target-cache", root)
                    continue
                keep.append(name)
            dirnames[:] = keep
        return
    for child in sorted(root.iterdir()):
        if child.is_symlink():
            continue
        size, newest = entry_stats(child)
        if newest < cutoff:
            yield Candidate(child, size, newest, "target-artifact", root)


def _temp_candidates(
    root: Path,
    patterns: list[str],
    cutoff: float,
) -> Iterable[Candidate]:
    if root == Path(root.anchor):
        raise GuardError("temporary root must not be a filesystem root")
    if root.is_symlink() or not root.is_dir():
        raise GuardError(f"temporary root is not a regular directory: {root}")
    for child in sorted(root.iterdir()):
        if child.is_symlink() or not any(
            fnmatch.fnmatch(child.name, pattern) for pattern in patterns
        ):
            continue
        size, newest = entry_stats(child)
        if newest < cutoff:
            yield Candidate(child, size, newest, "temporary", root)


def _unique(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    result: list[Path] = []
    for path in paths:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            result.append(path)
    return result


def _filesystems(target: Path, temp_roots: list[Path]) -> list[dict[str, Any]]:
    roots = _unique([target, *temp_roots])
    result = []
    for root in roots:
        try:
            usage = shutil.disk_usage(root)
        except OSError as exc:
            raise GuardError(f"cannot inspect filesystem at {root}: {exc}") from exc
        result.append(
            {
                "path": str(root),
                "total_bytes": usage.total,
                "used_bytes": usage.used,
                "free_bytes": usage.free,
                "used_percent": round(usage.used * 100 / usage.total, 2)
                if usage.total
                else 0.0,
            }
        )
    return result


def _top_level(target: Path, limit: int) -> list[dict[str, Any]]:
    if limit <= 0:
        return []
    rows = []
    for child in target.iterdir():
        if child.is_symlink():
            continue
        size, newest = entry_stats(child)
        rows.append(
            {
                "path": str(child),
                "relative": child.relative_to(target).as_posix(),
                "bytes": size,
                "age_days": round(max(0.0, (time.time() - newest) / 86400), 2),
            }
        )
    rows.sort(key=lambda row: row["bytes"], reverse=True)
    return rows[:limit]


def _collect(args: argparse.Namespace, target: Path, now: float) -> list[Candidate]:
    candidates: list[Candidate] = []
    cutoff = now - args.older_than_days * 86400
    for value in args.target_root:
        root = _target_root(target, value)
        candidates.extend(_target_candidates(root, set(), cutoff))
    cache_names = set(args.cache_name)
    for value in args.cache_root:
        root = _target_root(target, value)
        candidates.extend(_target_candidates(root, cache_names, cutoff))
    if args.temp_root:
        if not args.temp_pattern:
            raise GuardError("--temp-root requires at least one --temp-pattern")
        temp_cutoff = now - args.temp_older_days * 86400
        for value in args.temp_root:
            root = Path(value).expanduser().resolve()
            candidates.extend(_temp_candidates(root, args.temp_pattern, temp_cutoff))
    unique: dict[str, Candidate] = {}
    for candidate in candidates:
        unique.setdefault(str(candidate.path.resolve()), candidate)
    return sorted(unique.values(), key=lambda item: item.bytes, reverse=True)


def _audit(args: argparse.Namespace) -> int:
    target = _target(args.target)
    now = time.time()
    temp_roots = [Path(value).expanduser().resolve() for value in args.temp_root]
    filesystems = _filesystems(target, temp_roots)
    candidates = _collect(args, target, now)
    result = {
        "schema_version": SCHEMA_VERSION,
        "mode": "audit",
        "target": str(target),
        "filesystems": filesystems,
        "top": _top_level(target, args.top),
        "candidates": [candidate.as_json(now) for candidate in candidates],
        "reclaimable_bytes": sum(candidate.bytes for candidate in candidates),
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        print(f"disk-guard audit target={target}")
        for filesystem in filesystems:
            print(
                f"filesystem {filesystem['path']}: "
                f"{_gib(filesystem['free_bytes'])} free, "
                f"{filesystem['used_percent']:.1f}% used"
            )
        if result["top"]:
            print("top target entries:")
            for row in result["top"]:
                print(f"  {_gib(row['bytes']):>10}  {row['relative']}")
        print(f"stale candidates: {len(candidates)}")
        for candidate in candidates:
            print(
                f"  {_gib(candidate.bytes):>10}  {candidate.kind:<16} "
                f"{_display(candidate.path, target)}"
            )
        print(f"reclaimable: {_gib(result['reclaimable_bytes'])}")
    if args.fail_below_gb is not None:
        limit = args.fail_below_gb * GIB
        if any(filesystem["free_bytes"] < limit for filesystem in filesystems):
            return 1
    return 0


def _preflight(args: argparse.Namespace) -> int:
    target = _target(args.target)
    temp_roots = [Path(value).expanduser().resolve() for value in args.temp_root]
    filesystems = _filesystems(target, temp_roots)
    limit = args.min_free_gb * GIB
    failures = [
        filesystem for filesystem in filesystems if filesystem["free_bytes"] < limit
    ]
    result = {
        "schema_version": SCHEMA_VERSION,
        "mode": "preflight",
        "target": str(target),
        "min_free_bytes": int(limit),
        "filesystems": filesystems,
        "ok": not failures,
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        for filesystem in filesystems:
            state = "OK" if filesystem["free_bytes"] >= limit else "LOW"
            print(
                f"{state}: {filesystem['path']} has "
                f"{_gib(filesystem['free_bytes'])} free; "
                f"requires {_gib(limit)}"
            )
    return 0 if not failures else 1


def _remove(candidate: Candidate) -> None:
    path = candidate.path
    if path.is_symlink():
        raise GuardError(f"refusing to remove symlink: {path}")
    if not _inside(path, candidate.allowed_root) or path.resolve() == candidate.allowed_root:
        raise GuardError(f"path escapes its allowed root: {path}")
    if os.path.ismount(path):
        raise GuardError(f"refusing to remove a mount point: {path}")
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def _prune(args: argparse.Namespace) -> int:
    target = _target(args.target)
    if not args.target_root and not args.cache_root and not (
        args.include_temp and args.temp_root
    ):
        raise GuardError(
            "prune requires --target-root, --cache-root or --include-temp with --temp-root"
        )
    now = time.time()
    candidates = _collect(args, target, now)
    if not args.include_temp:
        candidates = [item for item in candidates if item.kind != "temporary"]
    removed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    if args.apply:
        for candidate in candidates:
            try:
                _remove(candidate)
                removed.append(candidate.as_json(now))
            except (OSError, GuardError) as exc:
                failed.append({**candidate.as_json(now), "error": str(exc)})
    failed_paths = {item["path"] for item in failed}
    result = {
        "schema_version": SCHEMA_VERSION,
        "mode": "prune",
        "target": str(target),
        "applied": bool(args.apply),
        "selected": [candidate.as_json(now) for candidate in candidates],
        "removed": removed,
        "failed": failed,
        "selected_bytes": sum(candidate.bytes for candidate in candidates),
        "removed_bytes": sum(
            candidate.bytes
            for candidate in candidates
            if args.apply and str(candidate.path) not in failed_paths
        ),
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        action = "REMOVE" if args.apply else "WOULD REMOVE"
        for candidate in candidates:
            print(
                f"{action}: {_gib(candidate.bytes):>10} "
                f"{candidate.kind:<16} {_display(candidate.path, target)}"
            )
        print(
            f"{'removed' if args.apply else 'selected'} "
            f"{len(candidates)} entries, "
            f"{_gib(result['selected_bytes'])}"
        )
        for failure in failed:
            print(f"FAILED: {failure['path']}: {failure['error']}", file=sys.stderr)
    return 1 if failed else 0


def _gib(value: int) -> str:
    return f"{value / GIB:.2f} GiB"


def _display(path: Path, target: Path) -> str:
    try:
        return path.relative_to(target).as_posix()
    except ValueError:
        return str(path)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--target", required=True)
    parser.add_argument("--target-root", action="append", default=[])
    parser.add_argument("--cache-root", action="append", default=[])
    parser.add_argument("--cache-name", action="append", default=[])
    parser.add_argument("--temp-root", action="append", default=[])
    parser.add_argument("--temp-pattern", action="append", default=[])
    parser.add_argument("--older-than-days", type=int, default=DEFAULT_OLDER_DAYS)
    parser.add_argument("--temp-older-days", type=int, default=DEFAULT_OLDER_DAYS)
    parser.add_argument("--json", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    audit = subparsers.add_parser("audit", allow_abbrev=False)
    _add_common(audit)
    audit.add_argument("--top", type=int, default=DEFAULT_TOP)
    audit.add_argument("--fail-below-gb", type=float)
    preflight = subparsers.add_parser("preflight", allow_abbrev=False)
    _add_common(preflight)
    preflight.add_argument("--min-free-gb", type=float, default=10.0)
    prune = subparsers.add_parser("prune", allow_abbrev=False)
    _add_common(prune)
    prune.add_argument("--apply", action="store_true")
    prune.add_argument("--include-temp", action="store_true")
    return parser


def _validate(args: argparse.Namespace) -> None:
    if not 0 <= args.older_than_days <= MAX_OLDER_DAYS:
        raise GuardError(f"--older-than-days must be 0..{MAX_OLDER_DAYS}")
    if not 0 <= args.temp_older_days <= MAX_OLDER_DAYS:
        raise GuardError(f"--temp-older-days must be 0..{MAX_OLDER_DAYS}")
    if args.cache_root and not args.cache_name:
        raise GuardError("--cache-root requires at least one --cache-name")
    if args.cache_name and not args.cache_root:
        raise GuardError("--cache-name requires at least one --cache-root")
    if getattr(args, "top", 0) < 0 or getattr(args, "top", 0) > MAX_TOP:
        raise GuardError(f"--top must be 0..{MAX_TOP}")
    if getattr(args, "min_free_gb", 0) < 0:
        raise GuardError("--min-free-gb must be non-negative")
    fail_below = getattr(args, "fail_below_gb", None)
    if fail_below is not None and fail_below < 0:
        raise GuardError("--fail-below-gb must be non-negative")


def main() -> int:
    args = build_parser().parse_args()
    try:
        _validate(args)
        if args.mode == "audit":
            return _audit(args)
        if args.mode == "preflight":
            return _preflight(args)
        return _prune(args)
    except (OSError, GuardError, ValueError) as exc:
        print(f"FAIL: disk-guard: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
