from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import context_slice  # noqa: E402
import read_ledger  # noqa: E402


GUIDE = """# Guide

Intro text.

## Alpha

Alpha text.

### Alpha detail

Detail text.

```sh
# not a heading
```

## Beta

Beta text.

## Gamma

Gamma text.
"""

SAMPLE = '''def top(value):
    return value


@decorator
def decorated(value):
    return value


class Widget:
    def render(self):
        return "ok"

    class Inner:
        def nested(self):
            return "nested"
'''

DUPLICATE = """def same():
    return 1


def same():
    return 2
"""


class ContextSliceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.target = Path(self.temporary.name).resolve() / "target"
        (self.target / "docs").mkdir(parents=True)
        (self.target / "src").mkdir()
        (self.target / "docs/guide.md").write_bytes(GUIDE.encode("utf-8"))
        (self.target / "src/sample.py").write_bytes(SAMPLE.encode("utf-8"))
        (self.target / "src/duplicate.py").write_bytes(DUPLICATE.encode("utf-8"))

    def cli(self, *arguments: str):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "tools/context_slice.py"),
                "--target",
                str(self.target),
                *arguments,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def reuse_slice(self, lines, session="snapshot"):
        argv = ["context_slice", "--target", str(self.target), "read", "--path", "docs/guide.md",
                "--lines", lines, "--session", session, "--task", "fixture", "--reuse", "--json"]
        output, error = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            self.assertEqual(context_slice.main(), 0, error.getvalue())
        return json.loads(output.getvalue()), error.getvalue()

    def test_receipt_uses_one_exact_snapshot_on_delivery_and_reuse(self):
        raw = b"# Guide\r\n\r\nFirst line\r\n"
        (self.target / "docs/guide.md").write_bytes(raw)
        with patch.object(context_slice, "read_delivery_source", wraps=read_ledger.read_delivery_source) as read, \
                patch.object(read_ledger, "read_delivery_source", side_effect=AssertionError("unexpected body reread")):
            first, _ = self.reuse_slice("3:3")
            repeat, _ = self.reuse_slice("3:3")
        self.assertEqual(read.call_count, 2)
        self.assertEqual(first["content"], "First line\r\n")
        self.assertEqual(repeat["decision"]["file_sha256"], "sha256:" + hashlib.sha256(raw).hexdigest())
        self.assertIsNone(repeat["content"])

    def test_change_between_output_and_record_cannot_mark_new_text_delivered(self):
        path = self.target / "docs/guide.md"
        original = context_slice._record_delivery
        for detectable in (True, False):
            with self.subTest(detectable=detectable):
                path.write_bytes(b"# Guide\nold instruction\n")
                session = f"concurrent-save-{detectable}"

                def concurrent_save(*args, **kwargs):
                    before = path.stat()
                    path.write_bytes(b"# Guide\nnew instruction\n")
                    if detectable:
                        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 2_000_000_000))
                        original(*args, **kwargs)
                    else:
                        with patch.object(read_ledger.DeliverySource, "confirm", autospec=True):
                            original(*args, **kwargs)

                with patch.object(context_slice, "_record_delivery", side_effect=concurrent_save):
                    first, warning = self.reuse_slice("2:2", session)
                self.assertEqual(first["content"], "old instruction\n")
                self.assertEqual("delivery source changed" in warning, detectable)
                fresh, _ = self.reuse_slice("2:2", session)
                self.assertEqual(fresh["content"], "new instruction\n")

    def test_partial_delivery_cannot_revive_compacted_ranges(self):
        self.reuse_slice("1:2")
        original = context_slice._record_delivery
        def compact_between_output_and_record(*args, **kwargs):
            read_ledger.compact_session(self.target, session_id="snapshot")
            original(*args, **kwargs)
        with patch.object(context_slice, "_record_delivery", side_effect=compact_between_output_and_record):
            partial, warning = self.reuse_slice("1:3")
        self.assertEqual(partial["decision"]["state"], "partial")
        self.assertIn("generation advanced", warning)
        narrow, _ = self.reuse_slice("3:3")
        self.assertIn("Intro text.", narrow["content"])
        wider, _ = self.reuse_slice("1:3")
        self.assertEqual(wider["decision"]["missing_ranges"], [[1, 2]])

    def test_legacy_receipts_are_redelivered_without_losing_unrelated_epoch(self):
        self.reuse_slice("1:3")
        _, index, _ = read_ledger._store_paths(self.target, "snapshot", create=False)
        saved = json.loads(index.read_bytes())
        del saved["delivery_binding"]
        index.write_text(json.dumps(saved), encoding="utf-8")
        result, _ = self.reuse_slice("2:3")
        self.assertIn("Intro text.", result["content"])
        wider, _ = self.reuse_slice("1:3")
        self.assertEqual(wider["decision"]["missing_ranges"], [[1, 1]])

    def test_list_ignores_fenced_headings(self) -> None:
        result = self.cli("list", "--path", "docs/guide.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("alpha", result.stdout)
        self.assertIn("alpha-detail", result.stdout)
        self.assertIn("beta", result.stdout)
        self.assertNotIn("not a heading", result.stdout)
        self.assertIn("total_words:", result.stdout)

    def test_heading_slice_includes_subheadings_and_stops_at_siblings(self) -> None:
        result = self.cli("read", "--path", "docs/guide.md", "--heading", "alpha", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["selection"], "heading alpha")
        self.assertIn("## Alpha", payload["content"])
        self.assertIn("### Alpha detail", payload["content"])
        self.assertIn("Detail text.", payload["content"])
        self.assertNotIn("## Beta", payload["content"])
        self.assertLess(payload["words"], payload["total_words"])
        self.assertTrue(payload["sha256"].startswith("sha256:"))

    def test_heading_matches_title_case_insensitively(self) -> None:
        result = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "Alpha Detail", "--json"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["selection"], "heading alpha-detail")

    def test_symbol_slice_includes_decorator(self) -> None:
        result = self.cli(
            "read", "--path", "src/sample.py", "--symbol", "decorated", "--json"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["content"].startswith("@decorator"))
        self.assertIn("def decorated", payload["content"])
        self.assertNotIn("def top", payload["content"])

    def test_nested_symbol_is_bounded(self) -> None:
        result = self.cli("read", "--path", "src/sample.py", "--symbol", "nested", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertIn("def nested", payload["content"])
        self.assertNotIn("class Widget", payload["content"])
        self.assertLess(payload["words"], payload["total_words"])

    def test_line_range_is_inclusive(self) -> None:
        result = self.cli("read", "--path", "docs/guide.md", "--lines", "3:5", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["start_line"], 3)
        self.assertEqual(payload["end_line"], 5)
        self.assertEqual(payload["content"], "Intro text.\n\n## Alpha\n")

    def test_over_budget_slice_fails_without_emitting_content(self) -> None:
        result = self.cli(
            "read",
            "--path",
            "docs/guide.md",
            "--heading",
            "alpha",
            "--max-words",
            "1",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("limit 1", result.stderr)
        self.assertNotIn("Alpha text.", result.stdout)

    def test_ambiguous_symbol_fails(self) -> None:
        result = self.cli(
            "read", "--path", "src/duplicate.py", "--symbol", "same", "--json"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ambiguous", result.stderr)

    def test_unknown_heading_and_symbol_fail(self) -> None:
        heading = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "missing"
        )
        self.assertNotEqual(heading.returncode, 0)
        self.assertIn("unknown heading", heading.stderr)
        symbol = self.cli("read", "--path", "src/sample.py", "--symbol", "missing")
        self.assertNotEqual(symbol.returncode, 0)
        self.assertIn("unknown Python symbol", symbol.stderr)

    def test_path_escape_and_symlink_are_refused(self) -> None:
        outside = Path(self.temporary.name) / "outside.txt"
        outside.write_text("outside\n", encoding="utf-8")
        escaped = self.cli("read", "--path", "../outside.txt", "--lines", "1:1")
        self.assertNotEqual(escaped.returncode, 0)
        self.assertIn("target-relative", escaped.stderr)

        linked = self.target / "linked.md"
        linked.symlink_to(outside)
        symlinked = self.cli("read", "--path", "linked.md", "--lines", "1:1")
        self.assertNotEqual(symlinked.returncode, 0)
        self.assertIn("symlink", symlinked.stderr)

    def test_invalid_lines_and_max_words_are_bounded(self) -> None:
        bad_range = self.cli("read", "--path", "docs/guide.md", "--lines", "3:2")
        self.assertNotEqual(bad_range.returncode, 0)
        self.assertIn("1 <= START <= END", bad_range.stderr)

        bad_limit = self.cli(
            "read", "--path", "docs/guide.md", "--lines", "1:1", "--max-words", "0"
        )
        self.assertNotEqual(bad_limit.returncode, 0)
        self.assertIn("--max-words", bad_limit.stderr)

    def test_library_helpers_are_deterministic(self) -> None:
        sections = context_slice.markdown_sections(GUIDE)
        self.assertEqual(
            [section["id"] for section in sections],
            ["guide", "alpha", "alpha-detail", "beta", "gamma"],
        )
        symbols = context_slice.python_symbols(SAMPLE)
        self.assertEqual(
            [symbol["name"] for symbol in symbols],
            ["top", "decorated", "Widget", "render", "Inner", "nested"],
        )
        self.assertEqual(context_slice.words("one two  three\n"), 3)

    def test_reuse_returns_receipt_then_content_after_compaction(self) -> None:
        first = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("Alpha text.", first.stdout)

        second = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("already-delivered", second.stdout)
        self.assertNotIn("Alpha text.", second.stdout)

        read_ledger.compact_session(self.target, session_id="s1")
        third = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(third.returncode, 0, third.stderr)
        self.assertIn("Alpha text.", third.stdout)

    def test_reuse_json_reports_no_content_when_reused(self) -> None:
        arguments = (
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse", "--json",
        )
        self.assertEqual(self.cli(*arguments).returncode, 0)
        reused = self.cli(*arguments)
        self.assertEqual(reused.returncode, 0, reused.stderr)
        payload = json.loads(reused.stdout)
        self.assertEqual(payload["kind"], "context-slice-reuse")
        self.assertIsNone(payload["content"])

    def test_reuse_partial_returns_only_missing_lines(self) -> None:
        first = self.cli(
            "read", "--path", "docs/guide.md", "--lines", "1:3",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("Intro text.", first.stdout)

        partial = self.cli(
            "read", "--path", "docs/guide.md", "--lines", "1:6",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(partial.returncode, 0, partial.stderr)
        self.assertIn("missing: 4-6", partial.stdout)
        self.assertIn("## Alpha", partial.stdout)
        self.assertNotIn("Intro text.", partial.stdout)

        reused = self.cli(
            "read", "--path", "docs/guide.md", "--lines", "1:6",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(reused.returncode, 0, reused.stderr)
        self.assertIn("already-delivered", reused.stdout)

    def test_reuse_changed_file_redelivers_content(self) -> None:
        first = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        (self.target / "docs/guide.md").write_text(
            GUIDE.replace("Alpha text.", "Alpha changed."), encoding="utf-8"
        )
        second = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("Alpha changed.", second.stdout)

    def test_reuse_requires_session_and_task(self) -> None:
        result = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha", "--reuse"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--session and --task", result.stderr)

    def test_reuse_epoch_advance_redelivers(self) -> None:
        first = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        read_ledger.epoch_session(
            self.target, session_id="s1", epoch=1,
            source="host-hook", event="compaction",
        )
        second = self.cli(
            "read", "--path", "docs/guide.md", "--heading", "alpha",
            "--session", "s1", "--task", "t1", "--reuse",
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("Alpha text.", second.stdout)


if __name__ == "__main__":
    unittest.main()
