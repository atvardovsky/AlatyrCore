#!/usr/bin/env python3
"""Audit RAM-backed test artifacts and memory pressure, then prune explicitly."""

from __future__ import annotations

import argparse
import ctypes
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from disk_guard import Candidate, GuardError, _redirect, _remove, entry_stats, explicit_directory, protected_locations

SCHEMA_VERSION = 1
DEFAULT_OLDER_DAYS = 1
DEFAULT_TOP = 10
MAX_OLDER_DAYS = 3650
MAX_TOP = 50
GIB = 1024**3
def _default_shm_root() -> Path | None:
    if not sys.platform.startswith("linux"):
        return None
    candidate = Path("/dev/shm")
    return candidate if candidate.is_dir() and not candidate.is_symlink() else None


def _gib(value: int | float) -> str:
    return f"{value / GIB:.2f} GiB"


def read_meminfo(path: Path) -> dict[str, int] | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    return parse_meminfo(lines)


def parse_meminfo(lines: list[str]) -> dict[str, int] | None:
    values: dict[str, int] = {}
    for line in lines:
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        fields = raw.split()
        if not fields:
            continue
        try:
            values[key] = int(fields[0]) * 1024
        except ValueError:
            continue
    if "MemAvailable" not in values and "MemFree" in values:
        values["MemAvailable"] = values["MemFree"] + values.get("Buffers", 0) + values.get(
            "Cached", 0
        )
    return values or None


def _command_text(arguments: list[str]) -> str | None:
    try:
        result = subprocess.run(
            arguments, capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def _mac_memory() -> dict[str, int] | None:
    raw_total = _command_text(["sysctl", "-n", "hw.memsize"])
    if raw_total is None:
        return None
    try:
        total = int(raw_total.strip())
    except ValueError:
        return None
    vm = _command_text(["vm_stat"]) or ""
    page_match = re.search(r"page size of (\d+) bytes", vm)
    page_size = int(page_match.group(1)) if page_match else 4096
    pages = {}
    for name in ("free", "inactive", "speculative"):
        match = re.search(rf"Pages {name}:\s+(\d+)", vm)
        pages[name] = int(match.group(1)) if match else 0
    available = (pages["free"] + pages["inactive"] + pages["speculative"]) * page_size
    swap_total = swap_free = 0
    swap = _command_text(["sysctl", "-n", "vm.swapusage"]) or ""
    for key, pattern in (("total", r"total = ([0-9.]+)([MG])"), ("free", r"free = ([0-9.]+)([MG])")):
        match = re.search(pattern, swap)
        if match:
            value = float(match.group(1)) * (1024**3 if match.group(2) == "G" else 1024**2)
            if key == "total":
                swap_total = int(value)
            else:
                swap_free = int(value)
    return {
        "MemTotal": total,
        "MemAvailable": available,
        "SwapTotal": swap_total,
        "SwapFree": swap_free,
    }


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _windows_memory() -> dict[str, int] | None:
    if sys.platform != "win32":
        return None
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    try:
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
    except (AttributeError, OSError):
        return None
    total_page = int(status.ullTotalPageFile)
    free_page = int(status.ullAvailPageFile)
    total_phys = int(status.ullTotalPhys)
    free_phys = int(status.ullAvailPhys)
    return {
        "MemTotal": total_phys,
        "MemAvailable": free_phys,
        "SwapTotal": max(0, total_page - total_phys),
        "SwapFree": max(0, free_page - free_phys),
    }


def _psutil_memory() -> dict[str, int] | None:
    try:
        import psutil  # type: ignore
    except ImportError:
        return None
    try:
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
    except (OSError, RuntimeError):
        return None
    return {
        "MemTotal": int(memory.total),
        "MemAvailable": int(memory.available),
        "SwapTotal": int(swap.total),
        "SwapFree": int(swap.free),
    }


def read_memory(path: Path | None) -> dict[str, int] | None:
    if path is not None:
        return read_meminfo(path)
    if sys.platform.startswith("linux"):
        return read_meminfo(Path("/proc/meminfo"))
    if sys.platform == "darwin":
        return _mac_memory()
    if sys.platform == "win32":
        return _windows_memory()
    return _psutil_memory()


def _memory_view(meminfo: dict[str, int] | None) -> dict[str, Any]:
    if meminfo is None:
        return {"available": False}
    total = meminfo.get("MemTotal", 0)
    available = meminfo.get("MemAvailable", 0)
    swap_total = meminfo.get("SwapTotal", 0)
    swap_free = meminfo.get("SwapFree", 0)
    return {
        "available": True,
        "total_bytes": total,
        "available_bytes": available,
        "available_percent": round(available * 100 / total, 2) if total else 0.0,
        "swap_total_bytes": swap_total,
        "swap_free_bytes": swap_free,
        "shmem_bytes": meminfo.get("Shmem", 0),
    }


def _shm_view(root: Path) -> dict[str, Any]:
    if root.is_symlink() or not root.is_dir():
        raise GuardError(f"shared-memory root is not a regular directory: {root}")
    usage = shutil.disk_usage(root)
    total = usage.total
    free = usage.free
    used = usage.used
    return {
        "path": str(root),
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free,
        "used_percent": round(used * 100 / total, 2) if total else 0.0,
    }


def _open_paths() -> set[Path] | None:
    paths: set[Path] = set()
    if not sys.platform.startswith("linux"):
        return None
    proc = Path("/proc")
    if not proc.is_dir():
        return None
    for fd in proc.glob("[0-9]*/fd/*"):
        try:
            paths.add(fd.resolve(strict=False))
        except OSError:
            continue
    return paths


def _is_active(path: Path, open_paths: set[Path] | None) -> bool:
    if open_paths is None:
        return False
    resolved = path.resolve(strict=False)
    return any(item == resolved or resolved in item.parents for item in open_paths)


def _candidates(
    root: Path,
    patterns: list[str],
    cutoff: float,
    open_paths: set[Path] | None,
) -> list[Candidate]:
    if not patterns:
        return []
    result: list[Candidate] = []
    protected = protected_locations()
    for child in sorted(root.iterdir()):
        if _redirect(child) or not any(
            fnmatch.fnmatch(child.name, pattern) for pattern in patterns
        ):
            continue
        if child in protected or child.name.lower() == ".git" or os.path.ismount(child):
            continue
        size, newest = entry_stats(child, for_cleanup=True)
        if newest < cutoff and not _is_active(child, open_paths):
            result.append(Candidate(child, size, newest, "shm-artifact", root))
    return result


def _top_entries(
    root: Path, patterns: list[str], limit: int, open_paths: set[Path] | None,
    measured: dict[Path, tuple[int, float]] | None = None,
) -> list[dict[str, Any]]:
    if limit <= 0:
        return []
    rows = []
    for child in root.iterdir():
        if _redirect(child):
            continue
        if patterns and not any(
            fnmatch.fnmatch(child.name, pattern) for pattern in patterns
        ):
            continue
        size, newest = measured[child] if measured and child in measured else entry_stats(child)
        rows.append(
            {
                "path": str(child),
                "bytes": size,
                "age_days": round(max(0.0, (time.time() - newest) / 86400), 2),
                "active": _is_active(child, open_paths),
            }
        )
    rows.sort(key=lambda row: row["bytes"], reverse=True)
    return rows[:limit]


def _audit(args: argparse.Namespace) -> int:
    root = _shm_root(args.shm_root)
    now = time.time()
    meminfo = read_memory(Path(args.meminfo).expanduser() if args.meminfo else None)
    open_paths = _open_paths() if root and (args.pattern or args.top) else None
    cutoff = now - args.older_than_days * 86400
    candidates = _candidates(root, args.pattern, cutoff, open_paths) if root else []
    result = {
        "schema_version": SCHEMA_VERSION,
        "mode": "audit",
        "shm_root": str(root) if root else None,
        "memory": _memory_view(meminfo),
        "shm": _shm_view(root) if root else None,
        "top": _top_entries(root, args.pattern, args.top, open_paths,
                            {item.path: (item.bytes, item.newest_mtime) for item in candidates}) if root else [],
        "candidates": [candidate.as_json(now) for candidate in candidates],
        "reclaimable_bytes": sum(candidate.bytes for candidate in candidates),
        "active_detection": "available" if open_paths is not None else "unavailable",
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        memory = result["memory"]
        if memory.get("available"):
            print(
                f"RAM: {_gib(memory['available_bytes'])} available of "
                f"{_gib(memory['total_bytes'])}; "
                f"swap {_gib(memory['swap_free_bytes'])} free"
            )
        shm = result["shm"]
        if shm:
            print(
                f"shm {shm['path']}: {_gib(shm['used_bytes'])} used, "
                f"{_gib(shm['free_bytes'])} free ({shm['used_percent']:.1f}%)"
            )
        else:
            print("shm root: not configured")
        if result["top"]:
            print("largest shm entries:")
            for row in result["top"]:
                state = " active" if row["active"] else ""
                print(f"  {_gib(row['bytes']):>10}  {row['path']}{state}")
        print(f"stale candidates: {len(candidates)}")
        for candidate in candidates:
            print(f"  {_gib(candidate.bytes):>10}  {candidate.path}")
        print(f"reclaimable: {_gib(result['reclaimable_bytes'])}")
    if args.fail_below_gb is not None:
        memory = result["memory"]
        shm = result["shm"]
        available = memory.get("available_bytes") or 0
        limit = args.fail_below_gb * GIB
        if (not memory.get("available")) or available < limit or (
            shm is not None and shm["free_bytes"] < limit
        ):
            return 1
    return 0


def _preflight(args: argparse.Namespace) -> int:
    root = _shm_root(args.shm_root)
    meminfo = read_memory(Path(args.meminfo).expanduser() if args.meminfo else None)
    memory = _memory_view(meminfo)
    shm = _shm_view(root) if root else None
    failures: list[str] = []
    if not memory.get("available"):
        failures.append("memory availability is unavailable")
    elif memory["available_bytes"] < args.min_available_gb * GIB:
        failures.append("available RAM is below the threshold")
    if shm is not None and shm["free_bytes"] < args.min_shm_free_gb * GIB:
        failures.append("shared-memory free space is below the threshold")
    if memory.get("available") and memory["swap_free_bytes"] < args.min_swap_free_gb * GIB:
        failures.append("free swap is below the threshold")
    result = {
        "schema_version": SCHEMA_VERSION,
        "mode": "preflight",
        "shm_root": str(root) if root else None,
        "memory": memory,
        "shm": shm,
        "min_available_bytes": int(args.min_available_gb * GIB),
        "min_shm_free_bytes": int(args.min_shm_free_gb * GIB),
        "min_swap_free_bytes": int(args.min_swap_free_gb * GIB),
        "ok": not failures,
        "failures": failures,
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        shm_free = _gib(shm["free_bytes"]) if shm else "not configured"
        print(
            f"{'OK' if not failures else 'LOW'}: "
            f"{_gib(memory.get('available_bytes') or 0)} RAM available, "
            f"{shm_free} shm free"
        )
        for failure in failures:
            print(f"  {failure}")
    return 0 if not failures else 1


def _prune(args: argparse.Namespace) -> int:
    if not args.pattern:
        raise GuardError("prune requires at least one --pattern")
    root = _shm_root(args.shm_root)
    if root is None:
        raise GuardError("prune requires --shm-root on this platform")
    now = time.time()
    open_paths = _open_paths()
    cutoff = now - args.older_than_days * 86400
    candidates = _candidates(root, args.pattern, cutoff, open_paths)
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
        "shm_root": str(root),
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
            print(f"{action}: {_gib(candidate.bytes):>10} {candidate.path}")
        print(
            f"{'removed' if args.apply else 'selected'} {len(candidates)} entries, "
            f"{_gib(result['selected_bytes'])}"
        )
        for failure in failed:
            print(f"FAILED: {failure['path']}: {failure['error']}", file=sys.stderr)
    return 1 if failed else 0


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--shm-root")
    parser.add_argument("--meminfo")
    parser.add_argument("--pattern", action="append", default=[])
    parser.add_argument("--older-than-days", type=int, default=DEFAULT_OLDER_DAYS)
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
    preflight.add_argument("--min-available-gb", type=float, default=2.0)
    preflight.add_argument("--min-shm-free-gb", type=float, default=1.0)
    preflight.add_argument("--min-swap-free-gb", type=float, default=0.0)
    prune = subparsers.add_parser("prune", allow_abbrev=False)
    _add_common(prune)
    prune.add_argument("--apply", action="store_true")
    return parser


def _shm_root(value: str | None) -> Path | None:
    root = Path(value).expanduser() if value else _default_shm_root()
    if root is None:
        return None
    root = explicit_directory(root, "shared-memory root")
    if not root.is_dir():
        raise GuardError(f"shared-memory root is not a regular directory: {root}")
    if not root.name or any(part.lower() == ".git" for part in root.parts):
        raise GuardError("shared-memory root must not be a filesystem root or Git metadata")
    return root


def _validate(args: argparse.Namespace) -> None:
    if not 0 <= args.older_than_days <= MAX_OLDER_DAYS:
        raise GuardError(f"--older-than-days must be 0..{MAX_OLDER_DAYS}")
    top = getattr(args, "top", 0)
    if not 0 <= top <= MAX_TOP:
        raise GuardError(f"--top must be 0..{MAX_TOP}")
    for name in ("fail_below_gb", "min_available_gb", "min_shm_free_gb", "min_swap_free_gb"):
        value = getattr(args, name, None)
        if value is not None and value < 0:
            raise GuardError(f"--{name.replace('_', '-')} must be non-negative")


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
        print(f"FAIL: ram-guard: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
