import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import command_health as health


class CommandHealthTests(unittest.TestCase):
    def test_terminal_never_waits_for_diagnostic_and_pipe_does_not_need_eof(self):
        from unittest.mock import Mock
        stream = Mock()
        stream.isatty.return_value = True
        self.assertEqual(health.diagnostic_input(stream), b"")
        stream.buffer.read1.assert_not_called()
        stream.isatty.return_value = False
        stream.buffer.read1.return_value = b"invalid option"
        self.assertEqual(health.diagnostic_input(stream), b"invalid option")
        stream.buffer.read1.assert_called_once_with(4096)
        stream.buffer.read.assert_not_called()
        self.assertEqual(health.diagnostic_input(None), b"")

    def test_open_silent_pipe_does_not_wait_for_first_byte(self):
        import os
        import threading
        reader, writer = os.pipe()
        with os.fdopen(reader, "r") as stream, os.fdopen(writer, "wb") as source:
            # Release even a broken implementation so this test itself cannot hang.
            release = threading.Timer(2, source.close)
            release.start()
            try:
                self.assertEqual(health.diagnostic_input(stream), b"")
                self.assertFalse(source.closed)
                source.write(b"usage:")
                source.flush()
                self.assertEqual(health.diagnostic_input(stream), b"usage:")
            finally:
                release.cancel()
                release.join()

    def test_long_command_reminder_observes_live_phase_without_relaunch(self):
        from unittest.mock import patch
        phase = "discovery"
        with patch("threading.Timer") as timer, patch("sys.stderr") as stream:
            watch = health.review_timer(lambda: phase)
            timer.return_value.start.assert_called_once()
            self.assertIs(watch, timer.return_value)
            phase = "cleanup"
            timer.call_args.args[1]()
            self.assertIn("cleanup", str(stream.write.call_args_list))
            timer.return_value.start.side_effect = RuntimeError("no threads")
            self.assertIsNone(health.review_timer(lambda: phase))

    def test_usage_error_and_search_no_matches(self):
        for code, diagnostic, expected in (
            (2, b"unrecognized flag --bad", "usage"), (127, b"", "missing-tool"),
            (124, b"", "timeout"), (1, b"", "ok"), (2, b"not a git repository", "wrong-directory"),
            (2, b"\xff", "failed"),
        ):
            self.assertEqual(health.diagnose("rg", code, diagnostic), expected)
        self.assertEqual(health.diagnose("test", 1, b""), "failed")

    def test_threshold_recurrence_and_resolution(self):
        with tempfile.TemporaryDirectory() as root:
            hub = Path(root)
            for index, seconds in enumerate([9.999, 10, 10.001, 1, 10]):
                result = health.record(hub, health.observation("git", "ok", seconds, 10, now=index))
                self.assertEqual(result["signal"], "slow" if seconds >= 10 else "ok")
                self.assertEqual(result["recurring_signal"], index == 2)
            for bad in (float("inf"), float("nan"), -1):
                with self.assertRaises(ValueError):
                    health.observation("git", "ok", bad, 10)
            with self.assertRaises(ValueError):
                health.record(hub, {"tool": "secret", "signal": "ok"})
            self.assertNotIn("secret", (hub / "command-health.events.json").read_text())

    def test_lane_timings_and_private_cli_record(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root)
            subprocess.run(["git", "init", "-q", root], check=True)
            run = subprocess.run([sys.executable, str(ROOT / "tools/command_health.py"),
                                  "--target", root, "--tool", "rg", "--exit-code", "2", "--seconds", "0.12"],
                                 input=b"unrecognized flag: confidential", capture_output=True, check=True)
            self.assertEqual(json.loads(run.stdout)["signal"], "usage")
            hub = target / ".git/alatyr-validation-lanes"
            events = hub / "command-health.events.json"
            previous = json.loads(events.read_bytes())
            events.write_text(json.dumps(previous * health.LIMIT))
            result = health.validation_observation(hub, "finished", 32, 90, {"discovery": 300, "child": 31700})
            self.assertEqual(result["largest_phase"], "child")
            self.assertIn("worker", result["next_action"])
            self.assertEqual(result["signal"], "slow")
            raw = (hub / "command-health.events.json").read_bytes()
            self.assertNotIn(b"confidential", raw + run.stdout)
            self.assertEqual(len(json.loads(raw)), health.LIMIT)
            self.assertEqual(json.loads(raw)[-1]["phase_ms"]["child"], 31700)
            self.assertEqual(health.validation_observation(hub, "finished", 0.1, 5,
                                                         {"child": 100})["signal"], "ok")
            with self.assertRaises(ValueError):
                health.record(hub, {**health.observation("validation", "ok", 1, 5),
                                    "phase_ms": {"raw-secret": 1}})
            self.assertEqual(health.validation_observation(hub, "discovery-failed", 1, 60,
                                                          {"discovery": 1000})["signal"], "scope")
