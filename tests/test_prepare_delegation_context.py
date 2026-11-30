from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from prepare_delegation_context import prepare, measurement, validate_preflight, source_worker_bootstrap
from prepare_delegation_result import prepare as prepare_result
from source_worker_contract import load_source_worker_policy, make_builtin_packet


class WorkerContextTests(unittest.TestCase):
    def test_source_tooling_builtin_fits_with_real_host_bootstrap(self):
        packet = make_builtin_packet(self.policy, "source-tooling")
        record, _ = prepare(packet, self.policy, root=ROOT,
            prompt=b"Audit the selected source check and report actionable findings.",
            bootstrap={"AGENTS.md": (ROOT / "AGENTS.md").read_bytes(),
                       "source-worker": source_worker_bootstrap(packet, self.policy)},
            expansions=[], other_contexts=[])
        self.assertLess(record["initial_context_words"], packet["max_initial_words"])
        self.assertIn("tools/source-context/profiles/source-tooling.json", record["source_inputs"])
        self.assertNotIn("tools/tool_commands.json", record["source_inputs"])

    def admission(self, **changes):
        from tests.test_execution_admission import projection, task
        (self.root / "plan.md").write_text("accepted inspect-only work plan")
        value = projection(task("worker"), **changes)
        value["plan"]["sha256"] = hashlib.sha256((self.root / "plan.md").read_bytes()).hexdigest()
        path = self.root / "admission.json"
        path.write_text(json.dumps(value))
        return {"admission_path": "admission.json", "allocation_id": "worker", "admission_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_preparation_consumes_admission_and_expansion_retains_it(self):
        args = self.admission()
        prior = self.bundle(**args)
        self.assertEqual(prior[0]["admission"]["allocation_id"], "worker")
        self.assertFalse(prior[0]["admission"]["execution_authorized"])
        self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], **args)
        with self.assertRaisesRegex(ValueError, "drop or replace"):
            self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"])
        (self.root / "plan.md").write_text("changed plan")
        with self.assertRaisesRegex(ValueError, "stale"):
            self.bundle(**args)

    def test_planning_full_capacity_and_changed_admission_cannot_prepare_dispatch(self):
        from tests.test_execution_admission import task
        for rows in ([task("worker", state="PLANNED")], [task("peer", state="RUNNING"), task("peer2", state="RUNNING"), task("worker")]):
            args = self.admission(tasks=rows)
            with self.assertRaisesRegex(ValueError, "not currently admitted"):
                self.bundle(**args)
        args = self.admission(max_parallel=3)
        with self.assertRaisesRegex(ValueError, "parallel limit"):
            self.bundle(**args)
        args = self.admission()
        (self.root / "admission.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.bundle(**args)

    def test_running_continuation_preserves_original_allocation_without_new_slot(self):
        from tests.test_execution_admission import task
        prior = self.bundle(**self.admission(capacity=1, max_parallel=1))
        origin = copy.deepcopy(prior[0]["admission"])
        args = self.admission(tasks=[task("worker", state="RUNNING")], capacity=1, max_parallel=1)
        expanded = self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], **args)
        self.assertEqual(expanded[0]["admission"]["origin"], origin["origin"])
        self.assertEqual(expanded[0]["admission"]["state"], "RUNNING")
        self.assertNotEqual(expanded[0]["admission"]["sha256"], origin["sha256"])
        self.assertTrue(expanded[1].startswith(prior[1]))
        with self.assertRaisesRegex(ValueError, "not currently admitted"):
            self.bundle(**args)
        for change in ({"slots": 2}, {"write_scope": ["tools"]}, {"resources": None}, {"state": "REVIEW_REQUIRED"}):
            args = self.admission(tasks=[task("worker", state="RUNNING", **change)] if "state" not in change else [task("worker", **change)])
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], **args)
        args = self.admission()
        with self.assertRaisesRegex(ValueError, "allocation binding"):
            self.bundle(previous=expanded, prompt=None, bootstrap={}, **args)

    def test_admission_binding_rejects_malformed_fields_without_crashing(self):
        record, _ = self.bundle(**self.admission())
        for field in record["admission"]:
            for value in ({}, [], None, True, 4, "unknown"):
                mutant = copy.deepcopy(record)
                mutant["admission"][field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    validate_preflight(mutant, self.packet, self.policy)

    def test_malformed_previous_bundle_returns_cli_diagnostic_without_outputs(self):
        packet = make_builtin_packet(self.policy, "framework-rules")
        packet_path = self.root / "packet.json"
        packet_path.write_text(json.dumps(packet))
        previous = self.root / "previous"
        previous.mkdir()
        (previous / "context.txt").write_text("retained context")
        for value in ([], None, True, 4, "invalid"):
            (previous / "preflight.json").write_text(json.dumps(value))
            result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/prepare_delegation_context.py"),
                "--packet", str(packet_path), "--previous", str(previous), "--write",
                "--output-dir", str(self.root / "output")], capture_output=True, text=True)
            with self.subTest(value=value):
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("invalid worker context preflight", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((self.root / "output").exists())

    def test_generated_source_view_cannot_overwrite_a_host_artifact_label(self):
        packet = self.root / "packet.json"
        packet.write_text(json.dumps(make_builtin_packet(self.policy, "framework-rules")), encoding="utf-8")
        host = self.root / "source-worker-policy-view"
        host.write_text("actual supplied host context", encoding="utf-8")
        prompt = self.root / "prompt.txt"
        prompt.write_text("Inspect the selected source without edits.", encoding="utf-8")
        command = [sys.executable, "-B", str(ROOT / "tools/prepare_delegation_context.py"),
            "--packet", str(packet), "--prompt", str(prompt), "--bootstrap", "source-worker-policy-view",
            "--output-dir", str(self.root / "bundle")]
        legacy = subprocess.run(command, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(legacy.returncode, 0, legacy.stderr)
        collision = subprocess.run(command + ["--source-worker-bootstrap"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(collision.returncode, 2)
        self.assertIn("label conflicts", collision.stderr)
        command[command.index("source-worker-policy-view")] = str(host)
        safe = subprocess.run(command + ["--source-worker-bootstrap"], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(safe.returncode, 0, safe.stderr)
        self.assertGreater(json.loads(safe.stdout)["preflight"]["context"]["word_count"],
                           json.loads(legacy.stdout)["preflight"]["context"]["word_count"])

    def test_public_source_worker_view_cannot_replace_actual_host_bootstrap(self):
        packet = self.root / "packet.json"
        packet.write_text(json.dumps(self.packet), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(ROOT / "tools/prepare_delegation_context.py"),
            "--packet", str(packet), "--source-worker-bootstrap", "--output-dir", str(self.root / "bundle")],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("actual host bootstrap", result.stderr)
        self.assertFalse((self.root / "bundle").exists())

    def test_source_worker_view_retains_policy_binding_and_budget_validation(self):
        data = source_worker_bootstrap(self.packet, self.policy, root=self.root)
        value = json.loads(data)
        self.assertEqual(value["allowed_actions"], ["inspect"])
        self.assertEqual(value["tree_policy"], self.policy["tree_policy"])
        self.assertEqual(value["result_policy"], self.policy["context_compaction"])
        record, content = self.bundle(bootstrap={"host": b"actual host", "worker": data})
        self.assertIn(b"actual host", content)
        self.assertEqual(record["context"], measurement(content))
        self.policy["tree_policy"]["max_context_words_total"] = None
        with self.assertRaises(ValueError):
            source_worker_bootstrap(self.packet, self.policy, root=self.root)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        (self.root / "core.txt").write_text("selected source")
        (self.root / "detail.txt").write_text("conditional evidence")
        self.policy = load_source_worker_policy(ROOT / "tools/source_worker_policy.json", root=ROOT)
        self.packet = make_builtin_packet(self.policy, "framework-rules")
        self.packet.update(bounded_context=["core.txt"], conditional_context=["detail.txt"], max_initial_words=1000)

    def bundle(self, **kwargs):
        args = dict(root=self.root, prompt=b"inspect selected behavior", bootstrap={"visible-host": b"inspect only"}, expansions=[], other_contexts=[], max_context_words=2000)
        args.update(kwargs)
        return prepare(self.packet, self.policy, **args)

    def test_actual_prompt_bootstrap_packet_and_file_are_measured(self):
        record, content = self.bundle()
        self.assertEqual(record["context"], measurement(content))
        for expected in (b"inspect selected behavior", b"visible-host", b"selected source", b"needs-expansion"):
            self.assertIn(expected, content)
        self.assertFalse(record["dispatch_performed"])
        self.assertFalse(record["native_limit_enforced"])

    def test_prompt_overhead_cannot_hide_behind_small_file_measurement(self):
        self.packet["max_initial_words"] = 200
        with self.assertRaisesRegex(ValueError, "initial context"):
            self.bundle(prompt=b"word " * 200)

    def test_dense_prompt_and_expansion_cannot_hide_behind_word_budget(self):
        with self.assertRaisesRegex(ValueError, "character"):
            self.bundle(prompt=b"x" * 400000)
        prior = self.bundle()
        (self.root / "detail.txt").write_text("x" * 30000)
        with self.assertRaisesRegex(ValueError, "character"):
            self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"])

    def test_dense_sibling_context_uses_the_same_aggregate_character_limit(self):
        with self.assertRaisesRegex(ValueError, "character"):
            self.bundle(other_contexts=[b"x" * 400000])

    def test_task_changes_leave_stable_bootstrap_and_source_prefix_intact(self):
        _, first = self.bundle(prompt=b"task A")
        _, second = self.bundle(prompt=b"task B")
        marker = b"--- prompt: current task ---"
        self.assertEqual(first.split(marker)[0], second.split(marker)[0])
        self.assertGreater(first.index(marker), first.index(b"selected source"))
        self.assertGreater(first.index(b"--- packet:"), first.index(b"selected source"))

    def test_dense_results_are_rejected_by_the_actual_result_preparer(self):
        packet = make_builtin_packet(self.policy, "framework-rules")
        event = {"schema_version": 1, "event_kind": "worker-result-received", "backend_kind": "native-worker", "worker_id": "worker", "packet_id": "packet", "base_revision": "a" * 40}
        for field, limit in (("context", 32000), ("raw", packet["max_result_words"]), ("summary", packet["max_summary_words"])):
            contents = {"context": b"bounded input", "raw": b"bounded observed result", "summary": b"result"}
            contents[field] = b"x" * (limit * 12 + 1)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "character"):
                prepare_result(packet, event, contents, self.policy)

    def test_worker_and_aggregate_below_at_above_boundaries(self):
        initial, _ = self.bundle()
        words = initial["context"]["word_count"]
        for delta in (-1, 0, 1):
            with self.subTest(kind="worker", delta=delta):
                if delta < 0:
                    with self.assertRaises(ValueError): self.bundle(max_context_words=words + delta)
                else:
                    self.bundle(max_context_words=words + delta)
        self.policy["tree_policy"]["max_context_words_total"] = 1000
        for delta in (-1, 0, 1):
            with self.subTest(kind="aggregate", delta=delta):
                kwargs = dict(other_contexts=[b"word " * (1000 - words + delta)], max_context_words=1000)
                if delta > 0:
                    with self.assertRaises(ValueError): self.bundle(**kwargs)
                else:
                    self.bundle(**kwargs)

    def test_expansion_retains_measured_prefix_and_cannot_drop_reservations(self):
        prior = self.bundle(other_contexts=[b"other worker"])
        expanded = self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], other_contexts=[b"other worker"])
        self.assertTrue(expanded[1].startswith(prior[1]))
        self.assertGreater(expanded[0]["context"]["word_count"], prior[0]["context"]["word_count"])
        for kwargs in (dict(other_contexts=[]), dict(max_context_words=2001), dict(expansions=["../secret"]), dict(expansions=["detail.txt", "detail.txt"])):
            args = dict(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], other_contexts=[b"other worker"])
            args.update(kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError): self.bundle(**args)
        (self.root / "core.txt").write_text("changed source")
        with self.assertRaisesRegex(ValueError, "stale"):
            self.bundle(previous=prior, prompt=None, bootstrap={}, expansions=["detail.txt"], other_contexts=[b"other worker"])

    def test_stale_tampered_and_malformed_preflight_produce_diagnostics(self):
        prior = self.bundle()
        for field in prior[0]:
            for value in ({}, [], None, True, 2.5):
                mutant = copy.deepcopy(prior[0])
                mutant[field] = value
                with self.subTest(field=field, value=value):
                    try:
                        validate_preflight(mutant, self.packet, self.policy)
                    except ValueError:
                        continue
                    self.assertIn(field, ("source_inputs", "other_contexts"))
        with self.assertRaises(ValueError):
            self.bundle(previous=(prior[0], b"different"), prompt=None, bootstrap={})

    def test_invalid_required_budgets_and_portable_ceiling_are_rejected(self):
        for value in (None, {}, [], True, "unknown", 0, 32001):
            policy = copy.deepcopy(self.policy)
            policy["tree_policy"]["max_context_words_total"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                prepare(self.packet, policy, root=self.root, prompt=b"inspect", bootstrap={"host": b"visible"}, expansions=[], other_contexts=[])

    def test_actual_result_path_enforces_dispatch_allocation(self):
        # Use real source paths for the result helper's canonical packet validation.
        packet = make_builtin_packet(self.policy, "framework-rules")
        record, content = prepare(packet, self.policy, root=ROOT, prompt=b"inspect", bootstrap={"host": b"visible bootstrap"}, expansions=[], other_contexts=[], max_context_words=10000)
        event = {"schema_version": 1, "event_kind": "worker-result-received", "backend_kind": "native-worker", "worker_id": "worker", "packet_id": "packet", "base_revision": "a" * 40}
        contents = {"context": content, "raw": b"observed result", "summary": b"result"}
        self.assertEqual(prepare_result(packet, event, contents, self.policy, preflight=record)["status"], "requires-review")
        contents["context"] += b" extra" * (10001 - record["context"]["word_count"])
        with self.assertRaisesRegex(ValueError, "frozen worker limit"):
            prepare_result(packet, event, contents, self.policy, preflight=record)
        contents["context"] = b"wrong frozen packet"
        with self.assertRaisesRegex(ValueError, "frozen dispatch"):
            prepare_result(packet, event, contents, self.policy, preflight=record)

        contents["context"] = content
        for name, value in (("packet.json", packet), ("event.json", event), ("preflight.json", record)):
            (self.root / name).write_text(json.dumps(value))
        for name, value in contents.items():
            (self.root / (name + ".txt")).write_bytes(value)
        command = [sys.executable, str(ROOT / "tools/alatyr.py"), "prepare-worker-result", "--output-dir", str(self.root / "result")]
        for name in ("packet", "event", "context", "raw", "summary"):
            command.extend(["--" + name, str(self.root / (name + (".json" if name in {"packet", "event"} else ".txt")))])
        command.extend(["--context-preflight", str(self.root / "preflight.json")])
        valid = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertFalse((self.root / "result").exists())
        (self.root / "context.txt").write_bytes(content + b" extra" * (10001 - record["context"]["word_count"]))
        invalid = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("10001", invalid.stderr)
        self.assertIn("10000", invalid.stderr)
        self.assertNotIn("Traceback", invalid.stderr)

    def test_public_cli_previews_and_freezes_without_dispatch(self):
        packet = make_builtin_packet(self.policy, "framework-rules")
        for name, data in (("packet.json", json.dumps(packet).encode()), ("prompt.txt", b"inspect only"), ("bootstrap.txt", b"visible host context")):
            (self.root / name).write_bytes(data)
        command = [sys.executable, str(ROOT / "tools/alatyr.py"), "prepare-worker-context", "--packet", str(self.root / "packet.json"), "--prompt", str(self.root / "prompt.txt"), "--bootstrap", str(self.root / "bootstrap.txt"), "--output-dir", str(self.root / "bundle")]
        preview = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertFalse((self.root / "bundle").exists())
        result = subprocess.run([*command, "--write"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = json.loads((self.root / "bundle/preflight.json").read_text())
        self.assertEqual(record["context"], measurement((self.root / "bundle/context.txt").read_bytes()))
        self.assertNotEqual(subprocess.run([*command, "--write"], capture_output=True).returncode, 0)

    def test_public_clis_reject_symlinked_output_parents(self):
        alias = self.root / "alias"
        try:
            alias.symlink_to(self.root, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"directory symlinks unavailable: {exc}")
        packet = make_builtin_packet(self.policy, "framework-rules")
        event = {"schema_version": 1, "event_kind": "worker-result-received", "backend_kind": "native-worker", "worker_id": "worker", "packet_id": "packet", "base_revision": "a" * 40}
        for name, value in (("packet", packet), ("event", event)):
            (self.root / (name + ".json")).write_text(json.dumps(value))
        for name in ("prompt", "bootstrap", "context", "raw", "summary"):
            (self.root / (name + ".txt")).write_bytes(b"bounded evidence")
        for operation, inputs in (
            ("prepare-worker-context", ("packet", "prompt", "bootstrap")),
            ("prepare-worker-result", ("packet", "event", "context", "raw", "summary")),
        ):
            with self.subTest(operation=operation):
                output = alias / operation
                command = [sys.executable, str(ROOT / "tools/alatyr.py"), operation, "--write", "--output-dir", str(output)]
                for name in inputs:
                    suffix = ".json" if name in {"packet", "event"} else ".txt"
                    command.extend(["--" + name, str(self.root / (name + suffix))])
                result = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertRegex(result.stderr, r"symlink|symbolic link")
                self.assertFalse(output.exists())
