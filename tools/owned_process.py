"""Bounded cancellation for processes launched in their own group."""

import os
import signal
import subprocess
import time


def group_options():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def terminate_tree(child):
    """Only for groups created by group_options. Never search by executable name."""
    if os.name == "nt":
        if child.poll() is not None:
            return
        try:
            subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"],
                           capture_output=True, check=False, timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if child.poll() is None:
            child.kill()
    else:
        # A reaped leader does not imply the group is gone. A worker can
        # still hold the output pipe, or ignore the original TERM.
        try:
            os.killpg(child.pid, signal.SIGTERM)
            time.sleep(0.1)
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError:
            # Darwin can deny escalation against an exited, unreaped leader.
            # Only a reaped leader AND a vanished group prove this race benign.
            if child.poll() is None:
                raise
            try:
                os.killpg(child.pid, 0)
            except ProcessLookupError:
                pass
            else:
                raise
    try:
        child.wait(timeout=1)
    except subprocess.TimeoutExpired:
        child.kill()


def run_owned(argv, *, timeout, check=False, **kwargs):
    """Run with file/inherited streams; keep the caller's timeout semantics."""
    if subprocess.PIPE in (kwargs.get("stdout"), kwargs.get("stderr"), kwargs.get("stdin")):
        raise ValueError("owned wait requires file or inherited streams")
    child = subprocess.Popen(argv, **kwargs, **group_options())
    try:
        code = child.wait(timeout=timeout)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        terminate_tree(child)
        raise
    result = subprocess.CompletedProcess(argv, code)
    if check:
        result.check_returncode()
    return result
