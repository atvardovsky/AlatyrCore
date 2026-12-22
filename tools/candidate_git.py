"""Bounded local Git observations for an immutable candidate checkout."""

from __future__ import annotations

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from pathlib import Path

MAX_OUTPUT = 128 * 1024
COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")


def local_git_environment() -> dict[str, str]:
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
                       GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    return environment


def _git(target: Path, *arguments: str, allowed_codes: tuple[int, ...] = (0,),
         max_output: int = MAX_OUTPUT) -> bytes:
    # Bound stdout during collection; diagnostics are discarded, never buffered.
    with subprocess.Popen(["git", "-c", "core.fsmonitor=false", "--literal-pathspecs", *arguments], cwd=target,
                          env=local_git_environment(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        with ThreadPoolExecutor(max_workers=1) as reader:
            try:
                output = reader.submit(process.stdout.read, max_output + 1).result(timeout=30)
                if len(output) > max_output:
                    raise ValueError("publication Git output exceeds its byte limit")
                if process.wait(timeout=30) not in allowed_codes:
                    raise ValueError("publication comparison requires available bounded local Git objects")
                return output
            except FutureTimeoutError as exc:
                raise ValueError("publication Git observation timed out") from exc
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()


def _clean_candidate(target: Path, revision: str) -> None:
    root = _git(target, "rev-parse", "--show-toplevel").decode("utf-8").rstrip("\r\n")
    if Path(root).resolve() != target.resolve() or _git(target, "rev-parse", "HEAD").strip().decode("ascii") != revision:
        raise ValueError("selected evidence requires a checkout of the exact candidate at the Git worktree root")
    inventory = _git(target, "ls-files", "-v", "-z", max_output=8 * 1024 * 1024)
    if any(row[:2] != b"H " for row in inventory.split(b"\0") if row):
        raise ValueError("selected evidence requires a normal index without skip-worktree or assume-unchanged paths")
    if _git(target, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("selected evidence requires a clean candidate checkout; keep generated evidence ignored")


def require_local_objects(target: Path) -> None:
    config = _git(target, "config", "--bool", "--get-regexp", r"remote\..*\.promisor", allowed_codes=(0, 1))
    if any(line.split()[-1:] == [b"true"] for line in config.splitlines()):
        raise ValueError("comparison requires a non-promisor local object store; no automatic fetch")
