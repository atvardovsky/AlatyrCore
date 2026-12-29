#!/usr/bin/env python3
"""Run a command with bounded inline output and store the full artifact."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from owned_process import group_options, terminate_tree
from runtime_store import MAX_BLOB_BYTES, put as store_put


SCHEMA_VERSION = 1
DEFAULT_INLINE_BYTES = 4096
DEFAULT_TAIL_LINES = 20
MAX_INLINE_BYTES = 1024 * 1024
MAX_TAIL_LINES = 200
MAX_TIMEOUT = 24 * 60 * 60


class CommandError(ValueError):
    """Invalid runner configuration."""


def _target(value: str) -> Path:
    target = Path(value).expanduser().resolve()
    if not target.is_dir():
        raise CommandError(f"target is not a directory: {value}")
    return target


def _capture(stdout, stderr, preview_limit: int):
    """Keep the original artifact prefix and the real end of the last stream."""
    for stream in (stdout, stderr):
        stream.flush()
    sizes = [os.fstat(stream.fileno()).st_size for stream in (stdout, stderr)]
    chunks = []
    total = 0
    last = None
    for stream, size, label in zip((stdout, stderr), sizes, (b"=== stdout ===\n", b"=== stderr ===\n")):
        if not size:
            continue
        last = stream
        header = (b"\n" if total else b"") + label
        total += len(header) + size
        chunks.append(header)
        stream.seek(0)
        chunks.append(stream.read(max(0, MAX_BLOB_BYTES - (total - size))))
    stored = b"".join(chunks)[:MAX_BLOB_BYTES]
    if total > len(stored) and last is not None:
        last.seek(max(0, sizes[1 if last is stderr else 0] - preview_limit))
        tail = last.read(preview_limit)
    else:
        tail = stored[-preview_limit:]
    return stored, tail, total, *sizes


def _summary(exit_code: int, stdout: str, stderr: str) -> str:
    lines = [line.strip() for line in (stdout + "\n" + stderr).splitlines() if line.strip()]
    if not lines:
        return f"exit {exit_code}; no output"
    first, last = lines[0][:400], lines[-1][:400]
    value = f"exit {exit_code}; {first}"
    if last != first:
        value += f" ... {last}"
    return value[:1000]


def _run(
    target: Path,
    command: list[str],
    *,
    shell: bool,
    timeout: int,
    preview_limit: int = DEFAULT_INLINE_BYTES,
) -> tuple[int, bool, bytes, bytes, int, int, int]:
    if not command:
        raise CommandError("a command is required after --")
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            process = subprocess.Popen(
                " ".join(command) if shell else command,
                cwd=target,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                shell=shell,
                **group_options(),
            )
        except FileNotFoundError:
            message = f"command not found: {command[0]}\n".encode()
            return 127, False, message, message, len(message), len(message), 0
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            terminate_tree(process)
        except KeyboardInterrupt:
            terminate_tree(process)
            raise
        exit_code = 124 if timed_out else process.returncode
        if exit_code is not None and exit_code < 0:
            exit_code = 128 + abs(exit_code)
        return (int(exit_code if exit_code is not None else 1), timed_out,
                *_capture(out, err, preview_limit))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--kind", default="command")
    parser.add_argument("--task")
    parser.add_argument("--summary")
    parser.add_argument("--max-inline-bytes", type=int, default=DEFAULT_INLINE_BYTES)
    parser.add_argument("--tail-lines", type=int, default=DEFAULT_TAIL_LINES)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--shell", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if not args.write:
            raise CommandError("bounded-run requires --write to store the artifact")
        if not 0 <= args.max_inline_bytes <= MAX_INLINE_BYTES:
            raise CommandError(f"--max-inline-bytes must be from 0 to {MAX_INLINE_BYTES}")
        if not 1 <= args.tail_lines <= MAX_TAIL_LINES:
            raise CommandError(f"--tail-lines must be from 1 to {MAX_TAIL_LINES}")
        if not 0 < args.timeout <= MAX_TIMEOUT:
            raise CommandError(f"--timeout must be from 1 to {MAX_TIMEOUT}")
        target = _target(str(args.target))
        command = list(args.command)
        if command and command[0] == "--":
            command = command[1:]
        if not command:
            raise CommandError("a command is required after --")
        preview_limit = max(4096, args.max_inline_bytes)
        exit_code, timed_out, stored, tail, total, stdout_size, stderr_size = _run(
            target, command, shell=args.shell, timeout=args.timeout, preview_limit=preview_limit)
        capture_truncated = stdout_size > MAX_BLOB_BYTES or stderr_size > MAX_BLOB_BYTES
        store_truncated = total > len(stored)
        summary = (args.summary or _summary(exit_code, stored[:4096].decode("utf-8", "replace"),
                                            tail[-4096:].decode("utf-8", "replace")))[:1000]
        try:
            record = store_put(
                target,
                kind=args.kind,
                task=args.task,
                summary=summary,
                data=stored,
            )
        except (OSError, ValueError) as exc:
            print(f"FAIL: bounded-run could not store output: {exc}", file=sys.stderr)
            return 2
        inline, inline_truncated = _preview(stored, tail, total, args.max_inline_bytes, args.tail_lines)
        result: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "kind": "bounded-run",
            "exit_code": exit_code,
            "timed_out": timed_out,
            "stdout_bytes": stdout_size,
            "stderr_bytes": stderr_size,
            "total_bytes": total,
            "stored_bytes": len(stored),
            "capture_truncated": capture_truncated,
            "store_truncated": store_truncated,
            "inline_truncated": inline_truncated,
            "summary": summary,
            "digest": record["entry"]["digest"],
            "path": record["path"],
            "inline": inline,
        }
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=True), end="\n")
        else:
            print(
                f"bounded-run exit={exit_code} stdout={stdout_size}B stderr={stderr_size}B "
                f"stored={len(stored)}B inline_truncated={'yes' if inline_truncated else 'no'}"
            )
            print(f"artifact: {record['path']}")
            print(f"digest: {record['entry']['digest']}")
            print(f"summary: {summary}")
            print("--- output ---")
            print(inline)
        return exit_code
    except (OSError, CommandError, ValueError) as exc:
        print(f"FAIL: bounded-run: {exc}", file=sys.stderr)
        return 2


def _preview(stored: bytes, tail: bytes, total: int, limit: int, lines: int) -> tuple[str, bool]:
    """Include the separator in the UTF-8 byte budget. Prefer the actual failure tail."""
    if total <= limit:
        raw = stored.decode("utf-8", "replace")
        if len(raw.encode("utf-8")) <= limit:
            return raw, False
    if not limit:
        return "", bool(total)
    marker = b"\n...[bounded tail]...\n"
    if limit < len(marker) + 16:
        marker = b""
    head_size = min(1024, (limit - len(marker)) // 2) if marker else 0
    head = stored[:head_size].decode("utf-8", "ignore")
    budget = limit - len(head.encode("utf-8")) - len(marker)
    final = "\n".join(tail[-budget:].decode("utf-8", "replace").splitlines()[-lines:])
    return head + marker.decode("ascii") + final.encode("utf-8")[-budget:].decode("utf-8", "ignore"), True


if __name__ == "__main__":
    raise SystemExit(main())
