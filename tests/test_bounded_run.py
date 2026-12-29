from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import runtime_store  # noqa: E402


class BoundedRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.target = (Path(self.temporary.name) / "target").resolve()
        self.target.mkdir()

    def cli(self, *arguments: str, write: bool = True):
        prefix = [
            sys.executable,
            "-B",
            str(ROOT / "tools/bounded_run.py"),
            "--target",
            str(self.target),
            "--json",
        ]
        if write:
            prefix.append("--write")
        return subprocess.run(
            [*prefix, *arguments],
            capture_output=True,
            text=True,
            check=False,
        )

    def run_python(self, code: str, *extra: str, write: bool = True):
        return self.cli(*extra, "--", sys.executable, "-c", code, write=write)

    def test_small_output_is_inline_and_stored(self) -> None:
        result = self.run_python("print('hello bounded')")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["exit_code"], 0)
        self.assertIn("hello bounded", payload["inline"])
        self.assertGreater(payload["total_bytes"], payload["stdout_bytes"])
        self.assertEqual(payload["total_bytes"], len(payload["inline"].encode()))
        self.assertTrue(payload["digest"].startswith("sha256:"))
        blob = self.target / payload["path"]
        self.assertTrue(blob.is_file())
        raw, _ = runtime_store.get_bytes(self.target, payload["digest"], max_bytes=1024)
        self.assertIn(b"hello bounded", raw)

    def test_large_output_is_bounded_and_tail_is_kept(self) -> None:
        code = "\n".join(f"print('line-{i:03d}')" for i in range(1, 101))
        result = self.run_python(code, "--max-inline-bytes", "200", "--tail-lines", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["inline_truncated"])
        self.assertLessEqual(len(payload["inline"]), 200)
        self.assertIn("line-100", payload["inline"])
        self.assertGreater(payload["total_bytes"], 200)
        raw, size = runtime_store.get_bytes(self.target, payload["digest"], max_bytes=4096)
        self.assertGreater(size, 200)
        self.assertIn(b"line-001", raw)

    def test_nonzero_exit_is_preserved_and_output_stored(self) -> None:
        result = self.run_python("import sys; print('before'); sys.exit(7)")
        self.assertEqual(result.returncode, 7, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["exit_code"], 7)
        self.assertIn("before", payload["inline"])
        self.assertTrue((self.target / payload["path"]).is_file())

    def test_stderr_is_captured(self) -> None:
        result = self.run_python("import sys; print('problem', file=sys.stderr)")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("=== stderr ===", payload["inline"])
        self.assertIn("problem", payload["inline"])

    def test_inline_uses_utf8_bytes_and_keeps_final_failure(self):
        for limit in (0, 7, 23, 65, 256):
            result = self.run_python("import sys; sys.stdout.buffer.write(bytes([255])+('\u6f22'*100+'END!').encode())",
                                     "--max-inline-bytes", str(limit))
            self.assertEqual(result.returncode, 0, result.stderr)
            row = json.loads(result.stdout)
            self.assertLessEqual(len(row["inline"].encode()), limit)
            self.assertTrue(row["inline_truncated"])
            if limit:
                self.assertTrue(row["inline"].endswith("END!"), row["inline"])

    def test_actual_tail_is_not_the_end_of_the_retained_prefix(self):
        from unittest.mock import patch
        import bounded_run
        with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
            output.write(b"start" + b"x" * 5000)
            error.write(b"final failure")
            with patch.object(bounded_run, "MAX_BLOB_BYTES", 128):
                saved, tail, total, out_size, err_size = bounded_run._capture(output, error, 64)
            self.assertEqual(len(saved), 128)
            self.assertNotIn(b"final failure", saved)
            self.assertEqual(tail, b"final failure")
            self.assertEqual(total, out_size + err_size + len(b"=== stdout ===\n\n=== stderr ===\n"))

    def test_timeout_returns_124_and_stores_partial_output(self) -> None:
        result = self.run_python(
            "import time; print('started', flush=True); time.sleep(2)",
            "--timeout",
            "1",
        )
        self.assertEqual(result.returncode, 124, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["timed_out"])
        self.assertEqual(payload["exit_code"], 124)
        self.assertIn("started", payload["inline"])
        self.assertTrue((self.target / payload["path"]).is_file())

    def test_missing_command_is_127(self) -> None:
        result = self.cli("--", "definitely-not-a-real-command-8472")
        self.assertEqual(result.returncode, 127, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["exit_code"], 127)
        self.assertIn("command not found", payload["inline"])

    def test_write_flag_is_required(self) -> None:
        result = self.run_python("print('x')", write=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires --write", result.stderr)

    def test_shell_mode_is_explicit(self) -> None:
        result = self.cli("--shell", "--", "echo shell-hop")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("shell-hop", json.loads(result.stdout)["inline"])

    def test_identical_output_deduplicates(self) -> None:
        first = self.run_python("print('same artifact')")
        second = self.run_python("print('same artifact')")
        one = json.loads(first.stdout)
        two = json.loads(second.stdout)
        self.assertEqual(one["digest"], two["digest"])
        self.assertEqual(one["path"], two["path"])
        status = runtime_store.index_entries(self.target, task=None, kind="command", limit=100)
        self.assertEqual(status["selected"], 1)

    def test_invalid_bounds_are_rejected(self) -> None:
        result = self.run_python("print('x')", "--max-inline-bytes", "-1")
        self.assertEqual(result.returncode, 2)
        result = self.run_python("print('x')", "--tail-lines", "0")
        self.assertEqual(result.returncode, 2)
        result = self.run_python("print('x')", "--timeout", "0")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
