"""Bounded local observations, never a command runner or validation receipt."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path


ADVICE = {
    "usage": "Check the installed command's help and shell quoting; put -- before a leading-dash pattern.",
    "missing-tool": "Check the registered executable and project environment; do not install or switch tools blindly.",
    "wrong-directory": "Verify the worktree root and the command's required working directory.",
    "scope": "Compare native discovery with the approved selection; repair filters before setup.",
    "cleanup": "Verify this attempt's owned processes and resources have stopped before retry.",
    "timeout": "Locate the last completed phase and verify cleanup; do not just extend the timeout.",
    "stalled": "Inspect the existing process for a wait or lock; continue independent work, not a second launch.",
    "duplicate": "Reuse current equivalent evidence or name the missing fact before repeating.",
    "output": "Limit the next read to the relevant files, lines or structured fields.",
    "failed": "Inspect the first actionable diagnostic and verify a changed condition before retry.",
    "slow": "Identify the dominant phase; compare a narrower equivalent route without dropping required proof.",
    "ok": "Retain the result; compare only equivalent work.",
}
TOOLS = ("rg", "git", "python", "node", "shell", "build", "test", "validation", "other")
LIMIT = 48


def diagnose(tool, code, diagnostic):
    """Classify a bounded, local excerpt. Never store or echo the excerpt."""
    if code == 0 or (tool == "rg" and code == 1):
        return "ok"
    message = diagnostic[:4096].decode("utf-8", "replace").lower()
    if code == 124 or "timed out" in message:
        return "timeout"
    if code == 127 or "command not found" in message:
        return "missing-tool"
    if "not a git repository" in message or "no such file or directory" in message:
        return "wrong-directory"
    if any(flag in message for flag in ("unknown option", "unrecognized arguments", "unexpected argument",
                                        "unrecognized flag", "invalid option", "usage:")):
        return "usage"
    return "failed"


def observation(tool, issue, seconds, budget, *, now=None):
    if tool not in TOOLS or issue not in ADVICE:
        raise ValueError("use a known tool class and signal")
    if not (0 <= seconds <= 604800 and 0 < budget <= 604800):
        raise ValueError("invalid measured time or review threshold")
    if issue == "ok" and seconds >= budget:
        issue = "slow"
    return {"at": int(time.time() if now is None else now), "tool": tool, "signal": issue,
            "elapsed_ms": math.ceil(seconds * 1000), "review_ms": math.ceil(budget * 1000)}


PHASES = ("discovery", "preflight", "child", "evidence", "cleanup")


def record(hub, event):
    """Keep only closed categories and timings. Never accept arbitrary log text."""
    from local_file_lock import file_lock
    from support_write_transaction import read_output, replace_output, safe_output

    path = safe_output(hub, hub / "command-health.events.json")
    with file_lock(safe_output(hub, hub / "command-health.lock"), timeout=0.05):
        raw = read_output(hub, path, max_bytes=16384)
        history = [] if raw is None else json.loads(raw)
        if not isinstance(history, list) or len(history) > LIMIT:
            raise ValueError("invalid command health history")
        for item in [*history, event]:
            if (not isinstance(item, dict) or set(item) - {"phase_ms"} != {"at", "tool", "signal", "elapsed_ms", "review_ms"}
                    or item["tool"] not in TOOLS or not isinstance(item["signal"], str) or item["signal"] not in ADVICE
                    or any(type(item[k]) is not int or not 0 <= item[k] <= 10**12
                           for k in ("at", "elapsed_ms", "review_ms"))):
                raise ValueError("invalid command health observation")
            timings = item.get("phase_ms", {})
            if (not isinstance(timings, dict) or any(key not in PHASES or type(value) is not int
                    or not 0 <= value <= 604800000 for key, value in timings.items())):
                raise ValueError("invalid phase observation")
        matching = [row for row in history if row["tool"] == event["tool"]
                    and 0 <= event["at"] - row["at"] <= 900]
        repeat = bool(matching and event["signal"] != "ok" and matching[-1]["signal"] == event["signal"])
        desired = json.dumps([*history[1-LIMIT:], event], separators=(",", ":")).encode()
        replace_output(hub, path, raw, desired)
    return {**event, "recurring_signal": repeat, "next_action": ADVICE[event["signal"]]}


def validation_observation(hub, outcome, elapsed, estimate, timings):
    issue = {"finished": "ok", "discovery-failed": "scope", "cleanup-failed": "cleanup",
             "unverified": "cleanup"}.get(outcome, "failed")
    if elapsed >= estimate and issue != "ok":
        issue = "timeout"
    event = {**observation("validation", issue, elapsed, min(30, estimate)), "phase_ms": timings}
    try:
        result = record(hub, event)
    except (OSError, ValueError, RuntimeError, RecursionError):
        # Advisory telemetry must never overwrite the authoritative attempt result.
        result = {**event, "history_unavailable": True, "next_action": ADVICE[issue]}
    primary = max(timings, key=timings.get, default="unknown")
    if event["signal"] == "slow":
        result["next_action"] = {
            "discovery": "Inspect native selection and the project configuration that expands it.",
            "preflight": "Check for repeated prerequisite reads and waits on shared resources.",
            "child": "Compare setup, worker waits and execution against the same required cases.",
            "evidence": "Check result size and redundant reads; retain exact case accounting.",
            "cleanup": "Inspect owned descendants or resources delaying teardown before any retry.",
        }.get(primary, ADVICE[issue])
    return {**result, "phase_ms": timings, "largest_phase": primary}


def review_timer(phase):
    """Warn about one still-active phase; never start, stop or retry work."""
    import threading

    def warn():
        current = phase()
        if current in PHASES:
            print(f"Alatyr: validation still in {current} after 30s. Check progress and resource ownership; "
                  "do not duplicate the run.", file=sys.stderr, flush=True)

    try:
        timer = threading.Timer(30, warn)
        timer.daemon = True
        timer.start()
    except (RuntimeError, OSError):
        return None
    return timer


def diagnostic_input(stream):
    """Do not wait for an operator or for an open diagnostic pipe to close."""
    if stream is None or stream.isatty():
        return b""
    # A host may keep a pipe open without writing any bytes. read1 alone
    # still waits for the first byte even though it does not wait for EOF.
    import os
    try:
        fd = stream.fileno()
    except (AttributeError, OSError, ValueError):
        return b""
    if type(fd) is int:
        try:
            if os.name == "posix":
                import select
                if not select.select([fd], [], [], 0)[0]:
                    return b""
            elif os.name == "nt":
                import stat
                if stat.S_ISFIFO(os.fstat(fd).st_mode):
                    import ctypes
                    import msvcrt
                    size = ctypes.c_ulong()
                    handle = ctypes.c_void_p(msvcrt.get_osfhandle(fd))
                    if not ctypes.windll.kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(size), None) or not size.value:
                        return b""
        except (ValueError, OSError):
            return b""
    return stream.buffer.read1(4096)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--tool", choices=TOOLS, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--signal", choices=ADVICE)
    source.add_argument("--exit-code", type=int, help="classify up to 4096 bytes of diagnostic on stdin")
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--review-seconds", type=float, default=10)
    args = parser.parse_args()
    from session_presence_store import git_identity, safe_hub
    try:
        issue = args.signal or diagnose(args.tool, args.exit_code, diagnostic_input(sys.stdin))
        event = observation(args.tool, issue, args.seconds, args.review_seconds)
        _, presence, _ = git_identity(args.target.resolve())
        hub = presence.with_name("alatyr-validation-lanes")
        safe_hub(hub, create=True)
        print(json.dumps(record(hub, event)))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
