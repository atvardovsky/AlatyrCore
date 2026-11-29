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


def _read_stream(stream, limit: int) -> tuple[bytes, bool, int]:
    stream.flush()
    size = os.fstat(stream.fileno()).st_size
    stream.seek(0)
    data = stream.read(limit)
    return data, size > limit, size


def _combined(stdout: bytes, stderr: bytes) -> bytes:
    parts = []
    if stdout:
        parts.append(b"=== stdout ===\n" + stdout)
    if stderr:
        parts.append(b"=== stderr ===\n" + stderr)
    return b"\n".join(parts) if parts else b""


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
) -> tuple[int, bool, bytes, bytes, bytes, bool, int, int]:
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
            )
        except FileNotFoundError:
            message = f"command not found: {command[0]}\n".encode()
            return 127, False, message, b"", message, False, len(message), 0
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
        stdout, stdout_truncated, stdout_size = _read_stream(out, MAX_BLOB_BYTES)
        stderr, stderr_truncated, stderr_size = _read_stream(err, MAX_BLOB_BYTES)
        exit_code = 124 if timed_out else process.returncode
        if exit_code is not None and exit_code < 0:
            exit_code = 128 + abs(exit_code)
        return (
            int(exit_code if exit_code is not None else 1),
            timed_out,
            stdout,
            stderr,
            _combined(stdout, stderr),
            stdout_truncated or stderr_truncated,
            stdout_size,
            stderr_size,
        )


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
        (
            exit_code,
            timed_out,
            stdout,
            stderr,
            combined,
            capture_truncated,
            stdout_size,
            stderr_size,
        ) = _run(target, command, shell=args.shell, timeout=args.timeout)
        stored = combined[:MAX_BLOB_BYTES]
        store_truncated = len(combined) > MAX_BLOB_BYTES
        summary = (args.summary or _summary(exit_code, stdout.decode("utf-8", "replace"), stderr.decode("utf-8", "replace")))[:1000]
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
        total = len(combined)
        if total <= args.max_inline_bytes:
            inline = combined.decode("utf-8", "replace")
            inline_truncated = False
        else:
            # Keep the head to explain the command and the tail where failures usually are.
            head = combined[: min(1024, args.max_inline_bytes // 2)].decode("utf-8", "replace")
            tail_budget = max(0, args.max_inline_bytes - len(head.encode()))
            tail = _tail_from_bytes(combined, tail_budget, args.tail_lines)
            inline = head + ("\n...[bounded tail]...\n" if tail else "") + tail
            inline = inline[: args.max_inline_bytes]
            inline_truncated = True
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


def _tail_from_bytes(data: bytes, max_bytes: int, lines: int) -> str:
    if max_bytes <= 0:
        return ""
    tail = "\n".join(data.decode("utf-8", "replace").splitlines()[-lines:])
    raw = tail.encode("utf-8")
    return raw[-max_bytes:].decode("utf-8", "replace")


if __name__ == "__main__":
    raise SystemExit(main())
