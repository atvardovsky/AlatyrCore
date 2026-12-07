from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/target"
sys.path.insert(0, str(ROOT / "tools"))

from assistant_capability_projection import build_surface_record
from runtime_work_review import INDEX, POLICY, ContextInputSnapshot, review, sha


class RuntimeWorkReviewTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.target = Path(scratch.name).resolve()
        self.now = int(time.time())
        self.record = build_surface_record("opencode")
        self.record["surface_state"].update(overall="supported", selected_for_target="yes",
                                           verified_for_target="yes", evidence_state="current")
        evidence = dict(runtime_variant="desktop-v2", client_version="2.1.3", verified_at="2025-01-01",
                        expires_at="2099-01-01", evidence="fixture client startup trace")
        self.record["instruction_loading"].update(evidence, route="supported", selected_entry_path="AGENTS.md")
        self.record["subagent_delegation"].update(evidence, route="supported", dispatch_backend="native",
            native_subagents="supported", explicit_delegation="supported", tool_restrictions="supported",
            worker_context_mode="isolated-explicit")
        self.entry = b"Fixture project instructions with canonical evidence.\n"
        self.write("AGENTS.md", self.entry)
        self.record_path = ".ai/assistant/assistant-capabilities/opencode.json"
        self.write(self.record_path, self.record)
        self.index = json.loads((TEMPLATE / INDEX).read_bytes())
        self.index["state_evidence"]["selected_surface"] = "opencode"
        self.index["surfaces"]["opencode"] = self.record_path
        self.write(INDEX, self.index)
        self.manifest("opencode")
        self.policy = json.loads((TEMPLATE / POLICY).read_bytes())
        self.policy.update(state="enabled", max_parallel_delegates=2, dispatch_verification="required")
        self.policy["tree_policy"].update(worker_child_behavior="propose-only", hard_max_depth=1,
            max_total_delegates=2, max_children_per_parent=2, max_context_words_total=1024, max_retries_total=0)
        self.policy["context_compaction"].update(max_result_words_total=512, max_primary_summary_words_total=128)
        self.write(POLICY, self.policy)
        self.runtime = dict(surface="opencode", runtime_variant="desktop-v2", client_version="2.1.3",
            provider="fixture-provider", model="fixture-model", session_id="primary", cwd=str(self.target),
            entry_sha256=sha(self.entry), observed_at=self.now)
        question = "Which owner defines this invariant?"
        obligations = ["owner", "negative-control"]
        self.context = (json.dumps(dict(mode="inspect-only", question=question, obligation_ids=obligations)).encode()
                        + b"\nOnly inspect the scoped source and return evidence.\n")
        context_path = ".ai/.runtime/worker-context.txt"
        self.write(context_path, self.context)
        telemetry = b"Fixture checkpoint proves normalized counter delivery.\n"
        self.write(".ai/.runtime/telemetry.txt", telemetry)
        self.plan = dict(attempt_id="attempt-1", issued_at=self.now, question=question, obligation_ids=obligations,
            observation_ref={"path": ".ai/.runtime/telemetry.txt", "sha256": sha(telemetry)},
            context_path=context_path, context_sha256=sha(self.context),
            max_context_words=32, limits=dict(tool_calls=8, elapsed_seconds=120, no_progress_seconds=30, input_tokens=1000))

    def write(self, name, data):
        path = self.target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
        return path

    def manifest(self, surface):
        self.write(".ai/alatyr.yaml", f"supported_assistants: [{surface}]\n".encode())

    def call(self, phase, *, delta=0, **extra):
        runtime = {**self.runtime, "observed_at": self.now + delta}
        payload = {"runtime": runtime, **extra}
        if phase in ("dispatch", "progress"):
            payload.setdefault("plan", self.plan)
        if phase == "progress":
            payload.setdefault("previous_checkpoint", None)
        return review(self.target, phase, payload, now=self.now + delta)

    def observation(self, delta, **extra):
        return {"worker_id": "worker-1", "parent_session_id": "primary", "attempt_id": "attempt-1",
                "observed_at": self.now + delta, "tool_calls": 1, "uncached_input_tokens": 30,
                "cache_read_tokens": 0, "progress": [], **extra}

    def test_codex_only_does_not_authorize_opencode_even_with_current_entry(self):
        self.manifest("codex")
        self.assertEqual(self.call("inspect")["status"], "inspect-only")
        for phase in ("modify", "dispatch"):
            result = self.call(phase)
            self.assertTrue(result["checkpoint_required"], result)
            self.assertIn("not specifically adopted", result["reason"])

    def test_runtime_requires_exact_selection_entry_root_and_freshness(self):
        self.assertEqual(self.call("modify")["status"], "runtime-matched")
        for key, value in (("client_version", "2.3.0"), ("runtime_variant", "terminal-v1"),
                           ("entry_sha256", "0" * 64), ("cwd", str(self.target.parent))):
            with self.subTest(key=key):
                runtime = {**self.runtime, key: value}
                self.assertTrue(self.call("modify", runtime=runtime)["checkpoint_required"])
        self.record["instruction_loading"]["expires_at"] = "2025-01-02"
        self.write(self.record_path, self.record)
        self.assertIn("not current", self.call("modify")["reason"])

    def test_inspection_reads_only_the_selected_evidence(self):
        original = ContextInputSnapshot._physical
        reads = []

        def capture(snapshot, path, **kwargs):
            reads.append(path.relative_to(self.target).as_posix())
            return original(snapshot, path, **kwargs)

        with patch.object(ContextInputSnapshot, "_physical", capture):
            result = self.call("modify")
        self.assertEqual(result["status"], "runtime-matched", result)
        self.assertEqual(reads, [".ai/alatyr.yaml", INDEX, self.record_path, "AGENTS.md"] * 2)

    def test_adoption_status_separates_stored_capability_from_live_proof(self):
        from runtime_work_review import adoption_readiness

        current = adoption_readiness(self.target, now=self.now)
        self.assertEqual(current["instruction_review"]["state"], "awaiting-live-observation")
        self.assertEqual(current["worker_review"]["state"], "awaiting-live-observation")
        self.assertFalse(current["authorization_granted"])
        self.assertFalse(current["native_interception_verified"])
        self.record["instruction_loading"]["expires_at"] = "review-trigger: client or bridge changes"
        self.write(self.record_path, self.record)
        legacy = adoption_readiness(self.target, now=self.now)
        self.assertEqual(legacy["instruction_review"]["state"], "capability-review-required")
        self.assertEqual(legacy["worker_review"]["state"], "instruction-review-required")
        self.assertIn("expires_at", legacy["instruction_review"]["reason"])

    def test_read_only_adoption_command_can_report_a_missing_worker_route(self):
        self.record["subagent_delegation"]["worker_context_mode"] = "inherited-unmeasured"
        self.write(self.record_path, self.record)
        argv = [sys.executable, str(ROOT / "tools/alatyr.py"), "lifecycle-checkpoint", "--target", str(self.target),
                "runtime-adoption"]
        result = subprocess.run(argv, input="", capture_output=True, text=True, timeout=15, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        status = json.loads(result.stdout)
        self.assertEqual(status["instruction_review"]["state"], "awaiting-live-observation")
        self.assertEqual(status["worker_review"]["state"], "capability-review-required")

    def test_dispatch_checks_exact_payload_and_canonical_budget(self):
        words = len(self.context.decode().split())
        self.plan["max_context_words"] = words
        result = self.call("dispatch")
        self.assertEqual(result["status"], "dispatch-reviewed", result)
        self.assertEqual(words, result["context"]["words"])
        self.assertFalse(result["native_interception_verified"])
        self.assertFalse(result["authorization_granted"])
        self.plan["max_context_words"] -= 1
        self.assertIn("allocation", self.call("dispatch")["reason"])
        self.plan["max_context_words"] = 1025
        self.assertIn("max_context_words", self.call("dispatch")["reason"])
        self.plan["max_context_words"] = 64
        altered = self.context.replace(b'"owner"', b'"owner-other"')
        self.write(self.plan["context_path"], altered)
        self.assertIn("changed", self.call("dispatch")["reason"])
        self.plan["context_sha256"] = sha(altered)
        self.assertIn("exact inspect-only", self.call("dispatch")["reason"])

    def test_progress_checks_all_limits_and_retains_open_obligations(self):
        admission = self.call("dispatch")["admission_sha256"]
        for delta, measured, status, stop in (
            (29, {"tool_calls": 7, "cache_read_tokens": 969}, "continue-reviewed", None),
            (29, {"tool_calls": 8}, "return-partial", "tool_calls"),
            (29, {"cache_read_tokens": 970}, "return-partial", "input_tokens"),
            (30, {}, "return-partial", "no_progress_seconds"),
            (120, {}, "return-partial", "elapsed_seconds"),
        ):
            with self.subTest(delta=delta, measured=measured):
                result = self.call("progress", delta=delta, admission_sha256=admission,
                                   observation=self.observation(delta, **measured))
                self.assertEqual(result["status"], status, result)
                self.assertEqual(result["unreported_obligation_ids"], self.plan["obligation_ids"])
                if stop:
                    self.assertIn(stop, result["stop_reasons"])
                    self.assertTrue(result["checkpoint_required"])

    def test_progress_requires_new_bound_evidence_not_activity(self):
        admission = self.call("dispatch")["admission_sha256"]
        path = "owner.txt"
        raw = b"Canonical owner observed at the scoped source location.\n"
        self.write(path, raw)
        owner = dict(obligation_id="owner", first_observed_at=self.now + 20, path=path, sha256=sha(raw))
        result = self.call("progress", delta=45, admission_sha256=admission, observation=self.observation(45, progress=[owner]))
        self.assertEqual(result["status"], "continue-reviewed", result)
        self.assertEqual(result["unreported_obligation_ids"], ["negative-control"])
        prior = result["checkpoint"]
        refreshed = {**owner, "first_observed_at": self.now + 44}
        result = self.call("progress", delta=45, admission_sha256=admission, previous_checkpoint=prior,
                           observation=self.observation(45, progress=[refreshed]))
        self.assertIn("retain earlier progress", result["reason"])
        result = self.call("progress", delta=45, admission_sha256=admission, previous_checkpoint=prior,
                           observation=self.observation(45, tool_calls=0, progress=[owner]))
        self.assertIn("previous tool_calls", result["reason"])
        repeated = {**owner, "obligation_id": "negative-control", "first_observed_at": self.now + 44}
        result = self.call("progress", delta=45, admission_sha256=admission, previous_checkpoint=prior,
                           observation=self.observation(45, progress=[owner, repeated]))
        self.assertTrue(result["checkpoint_required"], result)
        self.assertIn("distinct", result["reason"])
        second = b"The negative control contradicted the fallback hypothesis.\n"
        self.write("negative.txt", second)
        repeated.update(path="negative.txt", sha256=sha(second))
        result = self.call("progress", delta=45, admission_sha256=admission, observation=self.observation(45, progress=[owner, repeated]))
        self.assertEqual(result["status"], "return-for-primary-review", result)
        self.assertFalse(result["acceptance_granted"])
        result = self.call("progress", delta=46, admission_sha256=admission, previous_checkpoint=result["checkpoint"],
                           observation=self.observation(46, progress=[owner, repeated]))
        self.assertIn("stopped worker", result["reason"])

    def test_no_rebinding_or_missing_usage_on_continuation(self):
        admission = self.call("dispatch")["admission_sha256"]
        for key, bad in (("uncached_input_tokens", None), ("cache_read_tokens", True), ("tool_calls", []),
                         ("observed_at", self.now - 1), ("parent_session_id", "wrong"), ("attempt_id", "other")):
            with self.subTest(key=key):
                result = self.call("progress", admission_sha256=admission, observation=self.observation(0, **{key: bad}))
                self.assertTrue(result["checkpoint_required"], result)
        raised = copy.deepcopy(self.plan)
        raised["limits"]["tool_calls"] += 1
        result = self.call("progress", plan=raised, admission_sha256=admission, observation=self.observation(0))
        self.assertIn("changed since dispatch", result["reason"])
        self.write(POLICY, {**self.policy, "unrelated_revision": "new bytes"})
        result = self.call("progress", admission_sha256=admission, observation=self.observation(0))
        self.assertIn("changed since dispatch", result["reason"])

    def test_public_installed_delegate_matches_source_cli_and_preserves_no_writes(self):
        delegate = ".ai/assistant/tools/alatyr_delegate.py"
        path = self.write(delegate, (TEMPLATE / delegate).read_bytes())
        argv = [sys.executable, str(path), "lifecycle-checkpoint", "--target", str(self.target),
                "--framework-source", str(ROOT), "runtime-review", "--phase"]

        def execute(phase, **data):
            process = subprocess.run([*argv, phase], input=json.dumps({"runtime": self.runtime, **data}),
                                     capture_output=True, text=True, timeout=15, check=False)
            self.assertEqual(process.stderr, "", process)
            return process.returncode, json.loads(process.stdout)

        before = {item: item.read_bytes() for item in self.target.rglob("*") if item.is_file()}
        code, result = execute("dispatch", plan=self.plan)
        self.assertEqual(code, 0, result)
        code, result = execute("progress", plan=self.plan, admission_sha256=result["admission_sha256"], previous_checkpoint=None,
                               observation=self.observation(0, tool_calls=120, cache_read_tokens=7443200))
        self.assertEqual(code, 1, result)
        self.assertEqual(set(result["stop_reasons"]), {"tool_calls", "input_tokens"})
        self.assertEqual(before, {item: item.read_bytes() for item in self.target.rglob("*") if item.is_file()})
        self.manifest("codex")
        self.assertEqual(execute("inspect")[0], 0)
        code, result = execute("modify")
        self.assertEqual(code, 1, result)
        self.assertIn("not specifically adopted", result["reason"])
