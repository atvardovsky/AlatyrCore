"""Covers the production timeout route, without launching a project suite."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import owned_process
import bounded_run


class OwnedProcessTests(unittest.TestCase):
    def test_pipe_rejected_before_launch(self):
        with patch("owned_process.subprocess.Popen") as launch:
            with self.assertRaises(ValueError):
                owned_process.run_owned(["check"], timeout=1, stdout=subprocess.PIPE)
            launch.assert_not_called()

    def test_interrupt_stops_only_registered_group(self):
        with patch("owned_process.subprocess.Popen") as launch, patch("owned_process.terminate_tree") as stop:
            launch.return_value.wait.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                owned_process.run_owned(["check"], timeout=1)
            self.assertTrue(owned_process.group_options().items() <= launch.call_args.kwargs.items())
            stop.assert_called_once_with(launch.return_value)

    def test_windows_taskkill_failure_falls_back_to_owned_handle(self):
        child = Mock(pid=7788)
        child.poll.return_value = None
        with patch.object(owned_process.os, "name", "nt"), patch("owned_process.subprocess.run",
                side_effect=subprocess.TimeoutExpired("taskkill", 5)) as kill:
            owned_process.terminate_tree(child)
            self.assertIn("7788", kill.call_args.args[0])
            child.kill.assert_called_once()
            child.wait.assert_called_once_with(timeout=1)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups")
    def test_bounded_run_timeout_stops_a_child_ignoring_term(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            child = ("import signal,time,pathlib;signal.signal(signal.SIGTERM,signal.SIG_IGN);"
                     "pathlib.Path('ready').touch();time.sleep(1.6);pathlib.Path('late').touch()")
            parent = (f"import subprocess,sys,time;subprocess.Popen([sys.executable,'-IS','-c',{child!r}]);"
                      "time.sleep(5)")
            code, expired, *_ = bounded_run._run(root, [sys.executable, "-IS", "-c", parent],
                                                 shell=False, timeout=1)
            self.assertEqual((code, expired), (124, True))
            self.assertTrue((root / "ready").exists(), "fixture did not start")
            import time
            time.sleep(0.85)
            self.assertFalse((root / "late").exists())
