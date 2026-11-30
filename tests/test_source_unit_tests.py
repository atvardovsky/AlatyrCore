from __future__ import annotations

import json
import io
import os
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from check_source_unit_tests import (  # noqa: E402
    _environment_changed_paths,
    focused_test_paths,
    load_duration_hints,
    test_shards,
    load_suite,
    execution_shards,
    explicit_test_modules,
    checked_shard_results,
)


def _flatten_suite(suite: unittest.TestSuite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten_suite(item)
        else:
            yield item


class SourceUnitTestSelectionTests(unittest.TestCase):
    def test_only_scheduled_shards_publish_unit_timings(self):
        from source_test_timing import TIMING_ROOT_ENV, collect
        with tempfile.TemporaryDirectory() as directory:
            conformance_root = Path(directory).resolve()
            timing_root = conformance_root / "source-unit-timing"
            environment = dict(os.environ, ALATYR_CONFORMANCE_ARTIFACT_ROOT=str(conformance_root),
                               ALATYR_CHILD_CAPACITY="2")
            environment.pop(TIMING_ROOT_ENV, None)
            command = [sys.executable, "-B", str(ROOT / "tools/check_source_unit_tests.py"),
                       "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]
            for expected_destination in (True, False):
                with self.subTest(scheduled=expected_destination):
                    env = dict(environment, **({TIMING_ROOT_ENV: str(timing_root)} if expected_destination else {}))
                    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertFalse(list(conformance_root.glob("unit-timing-*.json")))
                    records = {path.name: path.read_bytes() for path in timing_root.glob("unit-timing-*.json")}
                    if expected_destination:
                        scheduled = records
                        self.assertEqual(set(scheduled), {"unit-timing-shard-1.json", "unit-timing-shard-2.json"})
                    self.assertEqual(records, scheduled)
                    self.assertEqual(set(collect(timing_root, ROOT)["files"]),
                                     {"tests/test_yaml_support.py", "tests/test_parallel_execution.py"})

    def test_full_fallback_never_constructs_import_graph(self):
        cases = [
            ["tools/check_all.py", "tools/local_python_import_graph.py"],
            ["tools/unknown-policy.json", "tools/local_python_import_graph.py"],
            ["tests/missing.py", "tools/local_python_import_graph.py"],
        ]
        for paths in cases:
            for order in permutations(paths):
                with self.subTest(paths=order), patch(
                    "check_source_unit_tests.LocalPythonImportGraph",
                    side_effect=AssertionError("predetermined full fallback must not scan"),
                ):
                    self.assertIsNone(focused_test_paths(list(order)))

    def test_explicit_modules_reject_invalid_missing_and_duplicate_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            path = root / "tests/test_one.py"
            path.write_text("import unittest\n", encoding="utf-8")
            self.assertEqual(explicit_test_modules(["tests.test_one"], root=root), [path])
            for values in (["tests.test_one"] * 2, ["tests.test_missing"],
                           ["tests.test_one.Case"], ["../tests.test_one"], ["tests/test_one.py"]):
                with self.subTest(values=values), self.assertRaises(ValueError):
                    explicit_test_modules(values, root=root)

    def test_explicit_subset_uses_existing_shards_and_ignores_focused_environment(self):
        import check_source_unit_tests as runner
        from parallel_execution import CommandResult
        modules = ["tests.test_source_unit_tests", "tests.test_yaml_support"]
        commands_seen = []
        def execute(commands, **kwargs):
            commands_seen.extend(commands)
            self.assertEqual(kwargs["capacity"], 2)
            return [CommandResult(key, 0, "", "", 0.01) for key, _ in commands]
        with patch.object(sys, "argv", ["runner", "--test-module", *modules]), \
                patch.dict(os.environ, {"ALATYR_SOURCE_CHECK_PROFILE": "fast", "ALATYR_CHANGED_PATHS_JSON": '["README.md"]'}), \
                patch.object(runner, "child_capacity", return_value=2), \
                patch.object(runner, "_all_test_paths", side_effect=AssertionError("must not discover")), \
                patch.object(runner, "run_commands", side_effect=execute), redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        files = [command[i + 1] for _, command in commands_seen
                 for i, argument in enumerate(command) if argument == "--test-file"]
        self.assertCountEqual(files, [name.replace(".", "/") + ".py" for name in modules])
        self.assertEqual(len(files), len(set(files)))

    def test_explicit_subset_cli_runs_with_bounded_workers_and_propagates_errors(self):
        env = dict(os.environ, ALATYR_CHILD_CAPACITY="2", ALATYR_SOURCE_CHECK_PROFILE="fast",
                   ALATYR_CHANGED_PATHS_JSON='["README.md"]')
        command = [sys.executable, "-B", str(ROOT / "tools/check_source_unit_tests.py"), "--test-module"]
        completed = subprocess.run([*command, "tests.test_yaml_support", "tests.test_parallel_execution"],
                                   env=env, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("2 files", completed.stdout)
        repeated = subprocess.run([*command, "tests.test_yaml_support", "--test-module", "tests.test_parallel_execution"],
                                  env=env, capture_output=True, text=True)
        self.assertEqual(repeated.returncode, 0, repeated.stdout + repeated.stderr)
        self.assertIn("2 files", repeated.stdout)
        for arguments in (["tests.test_missing"], ["tests.test_yaml_support"] * 2):
            invalid = subprocess.run([*command, *arguments], env=env, capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2, invalid.stdout + invalid.stderr)
        for first in ("tests.test_missing", "tests.test_yaml_support"):
            invalid = subprocess.run([*command, first, "--test-module", "tests.test_yaml_support"],
                                     env=env, capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2, invalid.stdout + invalid.stderr)

    def test_explicit_subset_reports_child_failure(self):
        import check_source_unit_tests as runner
        from parallel_execution import CommandResult
        error = io.StringIO()
        with patch.object(sys, "argv", ["runner", "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]), \
                patch.object(runner, "child_capacity", return_value=2), \
                patch.object(runner, "run_commands", return_value=[CommandResult("shard-1", 7, "", "fixture failure", 0.1), CommandResult("shard-2", 0, "", "", 0.1)]), \
                redirect_stdout(io.StringIO()), redirect_stderr(error):
            self.assertEqual(runner.main(), 1)
        self.assertIn("fixture failure", error.getvalue())

    def test_shard_convergence_rejects_missing_duplicate_and_malformed_results(self):
        import check_source_unit_tests as runner
        from parallel_execution import CommandResult
        one = CommandResult("shard-1", 0, "", "", 0.01)
        two = CommandResult("shard-2", 0, "", "", 0.01)
        cases = [[], [one], [one, one], [one, two, one],
                 [one, CommandResult("other-1", 0, "", "")],
                 [one, CommandResult("shard-99", 0, "", "")], [one, {}]]
        cases.extend([one, CommandResult(value, 0, "", "")] for value in ({}, [], None, True))
        cases.extend([one, CommandResult("shard-2", 0, "", "", value)]
                     for value in (None, {}, [], True, False, -1, "0", float("nan"), float("inf"), 10**400))
        cases.extend(([one, CommandResult("shard-2", True, "", "")],
                      [one, CommandResult("shard-2", 0, {}, "")],
                      [one, CommandResult("shard-2", 0, "", [])]))
        for verbose in (False, True):
            arguments = ["runner", "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]
            if verbose:
                arguments.append("--verbose")
            for results in cases:
                output, error = io.StringIO(), io.StringIO()
                with self.subTest(verbose=verbose, results=results), \
                        patch.object(sys, "argv", arguments), \
                        patch.object(runner, "child_capacity", return_value=2), \
                        patch.object(runner, "run_commands", return_value=results), \
                        redirect_stdout(output), redirect_stderr(error):
                    self.assertEqual(runner.main(), 1)
                self.assertIn("did not converge", error.getvalue())
                self.assertNotIn("OK:", output.getvalue())

    def test_complete_out_of_order_results_are_reconciled_not_dropped(self):
        from parallel_execution import CommandResult
        results = [CommandResult("two", 0, "", ""), CommandResult("one", 0, "", "")]
        self.assertEqual([result.item_id for result in checked_shard_results(results, ["one", "two"])],
                         ["one", "two"])

    def test_plan_is_flushed_before_dispatch_and_notifications_are_not_success(self):
        import check_source_unit_tests as runner
        from parallel_execution import CommandResult
        class Output(io.StringIO):
            flush_count = 0
            def flush(self):
                self.flush_count += 1
        output = Output()
        def execute(commands, **kwargs):
            self.assertEqual(output.getvalue().count("PLAN:"), 2)
            self.assertGreaterEqual(output.flush_count, 2)
            result = CommandResult("shard-1", 0, "", "", 0.01)
            kwargs["on_complete"](result)
            return [result]
        with patch.object(sys, "argv", ["runner", "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]), \
                patch.object(runner, "child_capacity", return_value=2), \
                patch.object(runner, "run_commands", side_effect=execute), \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            self.assertEqual(runner.main(), 1)
        self.assertIn("PASS: shard-1", output.getvalue())
        self.assertNotIn("OK:", output.getvalue())

    def test_interruptions_and_observer_failures_cannot_report_success(self):
        import check_source_unit_tests as runner
        from parallel_execution import CommandResult
        for value, expected in ((KeyboardInterrupt(), 130), (OSError("observer failure"), 1),
                                (RuntimeError("worker failure"), 1)):
            output = io.StringIO()
            with self.subTest(value=value), \
                    patch.object(sys, "argv", ["runner", "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]), \
                    patch.object(runner, "child_capacity", return_value=2), \
                    patch.object(runner, "run_commands", side_effect=value), \
                    redirect_stdout(output), redirect_stderr(io.StringIO()):
                self.assertEqual(runner.main(), expected)
            self.assertNotIn("OK:", output.getvalue())
        for code in (-9, 1, 127):
            results = [CommandResult("shard-1", code, "", "fixture failure", 0.01),
                       CommandResult("shard-2", 0, "", "", 0.01)]
            with self.subTest(code=code), \
                    patch.object(sys, "argv", ["runner", "--test-module", "tests.test_yaml_support", "tests.test_parallel_execution"]), \
                    patch.object(runner, "child_capacity", return_value=2), \
                    patch.object(runner, "run_commands", return_value=results), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(runner.main(), 1)

    def test_direct_runner_prevents_nested_bytecode_writes(self):
        import check_source_unit_tests as runner
        def check_environment():
            self.assertTrue(sys.dont_write_bytecode)
            self.assertEqual(os.environ["PYTHONDONTWRITEBYTECODE"], "1")
            child = subprocess.run([sys.executable, "-c", "import sys; print(sys.dont_write_bytecode)"], capture_output=True, text=True)
            self.assertEqual(child.returncode, 0, child.stderr)
            self.assertEqual(child.stdout.strip(), "True")
        suite = unittest.TestSuite([unittest.FunctionTestCase(check_environment)])
        with patch.dict(os.environ, {}, clear=True), patch.object(sys, "dont_write_bytecode", False), patch.object(sys, "argv", ["source-unit-tests"]), patch.object(runner, "_all_test_paths", return_value=[]), patch.object(runner, "load_suite", return_value=suite), patch.object(runner, "child_capacity", return_value=1), redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)

    def test_complete_suite_uses_package_qualified_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_alpha.py").write_text(
                "import unittest\n"
                "class Alpha(unittest.TestCase):\n"
                " def test_ok(self): pass\n",
                encoding="utf-8",
            )
            (tests / "test_beta.py").write_text(
                "import unittest\n"
                "class Beta(unittest.TestCase):\n"
                " def test_ok(self): pass\n",
                encoding="utf-8",
            )
            try:
                suite = load_suite(None, root=root)
                self.assertIn(str(root), sys.path)
            finally:
                if str(root) in sys.path:
                    sys.path.remove(str(root))
        ids = [test.id() for test in _flatten_suite(suite)]
        self.assertEqual(len(ids), 2)
        self.assertTrue(all(identifier.startswith("tests.test_") for identifier in ids))
        self.assertCountEqual(
            ids,
            ["tests.test_alpha.Alpha.test_ok", "tests.test_beta.Beta.test_ok"],
        )

    def test_package_qualified_loading_avoids_tools_test_name_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            (root / "tools").mkdir()
            (root / "tools/test_collision.py").write_text(
                "raise AssertionError('tools helper must not be imported as a test')\n",
                encoding="utf-8",
            )
            (root / "tests/test_collision.py").write_text(
                "import unittest\n"
                "class Collision(unittest.TestCase):\n"
                " def test_ok(self): pass\n",
                encoding="utf-8",
            )
            tools_path = str(root / "tools")
            sys.path.insert(0, tools_path)
            try:
                suite = load_suite(None, root=root)
            finally:
                if tools_path in sys.path:
                    sys.path.remove(tools_path)
                if str(root) in sys.path:
                    sys.path.remove(str(root))
        self.assertEqual(
            [test.id() for test in _flatten_suite(suite)],
            ["tests.test_collision.Collision.test_ok"],
        )

    def test_serial_execution_isolates_each_file_and_preserves_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()
            paths = [root / "tests/test_one.py", root / "tests/test_two.py"]
            for path in paths:
                path.write_text("import unittest\n", encoding="utf-8")
            serial = execution_shards(paths, 1, {})
            self.assertEqual(serial, [[paths[0]], [paths[1]]])
            parallel = execution_shards(paths, 2, {})
            self.assertCountEqual([path for shard in parallel for path in shard], paths)
            self.assertEqual(len({path for shard in parallel for path in shard}), len(paths))

    def test_complete_run_uses_subprocess_scheduler_at_capacity_one(self):
        import check_source_unit_tests as runner
        with patch.object(sys, "argv", ["source-unit-tests"]), \
                patch.dict(os.environ, {}, clear=True), \
                patch.object(runner, "_all_test_paths", return_value=[ROOT / "tests/test_yaml_support.py", ROOT / "tests/test_parallel_execution.py"]), \
                patch.object(runner, "child_capacity", return_value=1), \
                patch.object(runner, "run_shards", return_value=0) as shards, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        shards.assert_called_once()
        self.assertEqual(shards.call_args.args[1], 1)

    def test_docs_only_change_selects_no_unit_tests(self) -> None:
        self.assertEqual(focused_test_paths(["README.md"], root=ROOT), [])

    def test_changed_test_file_selects_itself(self) -> None:
        selected = focused_test_paths(["tests/test_check_all.py"], root=ROOT)

        self.assertEqual(selected, [ROOT / "tests" / "test_check_all.py"])

    def test_deleted_test_file_falls_back_to_full_suite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tests").mkdir()

            self.assertIsNone(
                focused_test_paths(["tests/test_removed.py"], root=root)
            )

    def test_unmapped_tool_change_falls_back_to_full_suite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools" / "new_tool.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tests" / "test_other.py").write_text(
                "import unittest\n\nclass Other(unittest.TestCase):\n    pass\n",
                encoding="utf-8",
            )

            self.assertIsNone(
                focused_test_paths(["tools/new_tool.py"], root=root)
            )

    def test_unrelated_changes_cannot_suppress_an_unmapped_tool_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools/uncovered.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tools/covered.py").write_text("VALUE = 2\n", encoding="utf-8")
            (root / "tests/test_other.py").write_text("import unittest\n", encoding="utf-8")
            (root / "tests/test_covered.py").write_text("from covered import VALUE\n", encoding="utf-8")
            for added in [(), ("tests/test_other.py",), ("tools/covered.py",),
                          ("tools/covered.py", "tests/test_other.py")]:
                for changes in permutations(("tools/uncovered.py", *added)):
                    with self.subTest(changes=changes):
                        self.assertIsNone(focused_test_paths(list(changes), root=root))

    def test_multiple_covered_tools_retain_focused_transitive_selection(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools/core.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tools/wrapper.py").write_text("from core import VALUE\n", encoding="utf-8")
            selected = root / "tests/test_wrapper.py"
            selected.write_text("from wrapper import VALUE\n", encoding="utf-8")
            unrelated = root / "tests/test_other.py"
            unrelated.write_text("import unittest\n", encoding="utf-8")
            for changes in permutations(("tools/core.py", "tools/wrapper.py", "tests/test_other.py")):
                with self.subTest(changes=changes):
                    self.assertEqual(focused_test_paths(list(changes), root=root),
                                     [unrelated, selected])

    def test_central_json_contract_selects_its_mapped_tests(self) -> None:
        selected = focused_test_paths(
            ["tools/source_context_router.json"], root=ROOT
        )

        self.assertEqual(
            selected,
            [
                ROOT / "tests/test_plan_minimum_work.py",
                ROOT / "tests/test_task_classification_contract.py",
            ],
        )

    def test_equivalent_changed_path_spellings_preserve_selection(self) -> None:
        for canonical in ("tools/source_context_router.json", "tools/unknown-policy.json",
                          "tools/check_source_unit_tests.py", "tests/test_check_all.py"):
            for spelling in (canonical, "./" + canonical, ".//" + canonical,
                             canonical.replace("/", "\\")):
                for extra in ([], ["tests/test_source_unit_tests.py"]):
                    with self.subTest(spelling=spelling, extra=extra):
                        with patch.dict("os.environ", {"ALATYR_CHANGED_PATHS_JSON": json.dumps([spelling, *extra])}):
                            changes = _environment_changed_paths()
                        self.assertEqual(focused_test_paths(changes),
                                         focused_test_paths([canonical, *extra]))

    def test_escaping_changed_paths_fail_closed(self) -> None:
        for path in ("../tools/policy.json", "tools/../policy.json", "/tmp/policy.json",
                     "C:/tools/policy.json", "C:tools/policy.json", r"\\server\share\policy.json"):
            with self.subTest(path=path):
                self.assertIsNone(focused_test_paths([path, "tests/test_check_all.py"]))

    def test_invalid_environment_paths_cannot_leave_a_docs_only_selection(self) -> None:
        for value in (None, 1, {}, [], ""):
            with self.subTest(value=value):
                with patch.dict("os.environ", {"ALATYR_CHANGED_PATHS_JSON": json.dumps(["README.md", value])}):
                    self.assertEqual(_environment_changed_paths(), [])
        with patch.dict("os.environ", {"ALATYR_CHANGED_PATHS_JSON": json.dumps(["README.md", "/tmp/policy.json"])}):
            self.assertIsNone(focused_test_paths(_environment_changed_paths()))

    def test_unknown_tool_json_falls_back_to_full_suite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools/new_contract.json").write_text("{}\n", encoding="utf-8")

            self.assertIsNone(
                focused_test_paths(["tools/new_contract.json"], root=root)
            )

    def test_tool_change_selects_importing_tests(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools" / "demo_tool.py").write_text("VALUE = 1\n", encoding="utf-8")
            expected = root / "tests" / "test_selected.py"
            expected.write_text(
                "import unittest\nfrom demo_tool import VALUE\n\n"
                "class Selected(unittest.TestCase):\n"
                "    def test_value(self):\n"
                "        self.assertEqual(VALUE, 1)\n",
                encoding="utf-8",
            )
            (root / "tests" / "test_other.py").write_text(
                "import unittest\n\nclass Other(unittest.TestCase):\n    pass\n",
                encoding="utf-8",
            )

            self.assertEqual(
                focused_test_paths(["tools/demo_tool.py"], root=root),
                [expected],
            )

    def test_tool_change_selects_tests_through_reverse_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools/core.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tools/wrapper.py").write_text(
                "from core import VALUE\n", encoding="utf-8"
            )
            expected = root / "tests/test_wrapper.py"
            expected.write_text(
                "from wrapper import VALUE\n", encoding="utf-8"
            )

            self.assertEqual(
                focused_test_paths(["tools/core.py"], root=root),
                [expected],
            )

    def test_relative_import_selects_tests_through_package_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools/pkg").mkdir(parents=True)
            (root / "tests").mkdir()
            (root / "tools/pkg/__init__.py").write_text("", encoding="utf-8")
            (root / "tools/pkg/core.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tools/pkg/wrapper.py").write_text(
                "from .core import VALUE\n", encoding="utf-8"
            )
            expected = root / "tests/test_wrapper.py"
            expected.write_text("from pkg.wrapper import VALUE\n", encoding="utf-8")

            self.assertEqual(
                focused_test_paths(["tools/pkg/core.py"], root=root),
                [expected],
            )

    def test_non_literal_dynamic_import_falls_back_to_full_suite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            (root / "tools/core.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "tools/wrapper.py").write_text(
                "import importlib\nname = 'core'\nmodule = importlib.import_module(name)\n",
                encoding="utf-8",
            )
            (root / "tests/test_wrapper.py").write_text(
                "import wrapper\n", encoding="utf-8"
            )

            self.assertIsNone(focused_test_paths(["tools/core.py"], root=root))

    def test_test_shards_cover_every_file_once(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = []
            for index, size in enumerate([10, 50, 20, 40, 30]):
                path = root / f"test_{index}.py"
                path.write_text("x" * size, encoding="utf-8")
                paths.append(path)

            shards = test_shards(paths, 3)
            flattened = [path for shard in shards for path in shard]

            self.assertEqual(sorted(flattened), sorted(paths))
            self.assertEqual(len(flattened), len(set(flattened)))

    def test_test_shards_overdecompose_for_dynamic_queueing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = []
            for index in range(12):
                path = root / f"test_{index}.py"
                path.write_text("x", encoding="utf-8")
                paths.append(path)

            shards = test_shards(paths, 2)

            self.assertEqual(len(shards), 8)
            self.assertEqual(
                sorted(path for shard in shards for path in shard), sorted(paths)
            )

    def test_test_shards_cap_overdecomposition_at_four_per_worker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index in range(20):
                path = Path(directory) / f"test_{index}.py"
                path.write_text("x", encoding="utf-8")
                paths.append(path)

            self.assertEqual(len(test_shards(paths, 2, shard_multiplier=10)), 8)

    def test_test_shards_prefer_duration_hints_over_file_size(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            slow = root / "test_slow.py"
            large = root / "test_large.py"
            small = root / "test_small.py"
            slow.write_text("x", encoding="utf-8")
            large.write_text("x" * 100, encoding="utf-8")
            small.write_text("x", encoding="utf-8")

            shards = test_shards(
                [large, small, slow],
                2,
                duration_hints={slow.as_posix(): 1000.0},
                shard_multiplier=1,
            )

            self.assertIn(slow, shards[0])
            self.assertIn(large, shards[1])

    def test_duration_hints_ignore_invalid_or_non_positive_values(self) -> None:
        self.assertEqual(
            load_duration_hints(
                '{"tests/slow.py": 2.5, "zero": 0, "bool": true, '
                '"nan": "NaN", "negative": -1}'
            ),
            {"tests/slow.py": 2.5},
        )

    def test_invalid_duration_hint_payload_falls_back_safely(self) -> None:
        self.assertEqual(load_duration_hints("not-json"), {})


if __name__ == "__main__":
    unittest.main()
