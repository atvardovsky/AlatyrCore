import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import prepare_effectiveness_benchmark as benchmark


class BenchmarkWorkspaceTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name).resolve()
        self.plan = self.root / "plan.json"
        self.plan.write_text("{}")
        self.output = self.root / "batch"
        self.output.mkdir()
        (self.output / "benchmark.json").write_text(json.dumps({
            "schema_version": 1, "benchmark_kind": "alatyr-effectiveness-benchmark-plan"}))
        self.report = self.output / "runs" / "report.json"
        self.report.parent.mkdir()
        self.report.write_text("original")

    def test_bad_plan_cannot_delete_prior_result_or_touch_linked_workspace(self):
        with self.assertRaises(ValueError):
            benchmark.prepare_benchmark(self.plan, self.output, overwrite=True)
        self.assertEqual(self.report.read_text(), "original")
        victim = self.root / "outside"
        victim.mkdir()
        try:
            (self.output / "runs/linked").symlink_to(victim, target_is_directory=True)
        except OSError:
            self.skipTest("directory links unavailable")
        # A previous workspace may contain arbitrary user-created links.
        with patch.object(benchmark, "_prepare") as prepare:
            def populate(plan, stage, published):
                self.assertEqual(published, self.output)
                (stage / "runs/linked").mkdir(parents=True)
                (stage / "runs/linked/proof").touch()
                (stage / "benchmark.json").write_text("{}")
            prepare.side_effect = populate
            benchmark.prepare_benchmark(self.plan, self.output, overwrite=True)
        self.assertFalse((victim / "proof").exists())
        prior, = self.root.glob(".benchmark-previous-*/batch/runs/report.json")
        self.assertEqual(prior.read_text(), "original")

    def test_unknown_output_is_never_an_overwrite_candidate(self):
        other = self.output / "owner-notes"
        other.write_text("retain")
        with patch.object(benchmark, "_prepare") as prepare, self.assertRaises(ValueError):
            benchmark.prepare_benchmark(self.plan, self.output, overwrite=True)
        prepare.assert_not_called()
        self.assertEqual(other.read_text(), "retain")

    def test_hash_projection_reads_each_material_file_once(self):
        source = self.root / "source"
        (source / ".ai").mkdir(parents=True)
        (source / "app").write_bytes(b"product")
        (source / ".ai/info").write_bytes(b"support")
        patterns = [".ai/**"]
        expected = benchmark.tree_hash(source, patterns), benchmark.tree_hash(source, [])
        self.assertNotEqual(*expected)
        original = Path.open
        reads = []
        def watch(path, *args, **kwargs):
            reads.append(path)
            return original(path, *args, **kwargs)
        with patch.object(Path, "open", watch):
            self.assertEqual(benchmark.snapshot_hashes_for(source, patterns), expected)
        self.assertCountEqual(reads, [source / "app", source / ".ai/info"])
