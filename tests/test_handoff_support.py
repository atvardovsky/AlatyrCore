"""Cross-owner regressions: keep routing advisory and enforcement separate."""
from __future__ import annotations

import hashlib
import json
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from support_triage import review_claims_for, triage
from tests import test_historical_snapshot_binding as snapshots
from tests import test_publication_preflight as publication


class HandoffTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.target = Path(directory.name).resolve()

    def write(self, name, data):
        path = self.target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps(data).encode()
        path.write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

    def test_historical_drift_never_waives_live_snapshot(self):
        fixture = snapshots.HistoricalSnapshotTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        del fixture.package["provenance"]["selected_file_snapshot"]["source_commit"]
        fixture.package["status"] = "implementing"
        result = fixture.check(selected=True)
        finding = next(f for f in result.findings if f.code == "PACKAGE_SNAPSHOT_HASH")
        self.assertEqual(finding.level, "error")
        self.assertIn("implementing", finding.message)
        self.assertIn("source_commit", finding.message)
        self.assertIn("owning task", finding.message)
        automatic = fixture.check()
        self.assertIn("PACKAGE_SNAPSHOT_HASH", fixture.snapshot_errors(automatic))
        self.assertFalse(any(f.code == "PACKAGE_SNAPSHOT_HISTORICAL_BOUND" for f in result.findings))

    def test_product_promotion_compares_exact_destination_delta_and_source_scope(self):
        fixture = publication.PublicationPreflightTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        from inspect_branch_parity import promotion
        target = fixture.target
        manifest = target / ".ai/alatyr.yaml"
        manifest.parent.mkdir()
        manifest.write_text("schema_version: 1\n")
        product = target / "src/app.py"
        product.write_text("reviewed\n")
        (target / "outside.txt").write_text("independent supporting change\n")
        reviewed = fixture.commit("governed source")
        fixture.git("checkout", "--detach", fixture.source)
        product.write_text("reviewed\n")
        candidate = fixture.commit("select product changes")
        def inspect(base=fixture.source, include=("src",)):
            return promotion(target, reviewed, candidate, base, list(include), [])
        verified = inspect()
        self.assertFalse(verified["merge_ready"])
        self.assertFalse(verified["support_validated"])
        self.assertEqual(verified["product_changes"], ["src/app.py"])
        self.assertEqual(verified["difference_count"], 0)
        self.assertEqual(inspect(include=())["difference_count"], 1)
        with self.assertRaises(ValueError):
            inspect(reviewed)
        with self.assertRaises(ValueError):
            inspect("HEAD")
        product.write_text("drift\n")
        with self.assertRaises(ValueError):
            inspect()
        candidate = fixture.commit("modified after review")
        self.assertEqual(inspect()["difference_count"], 1)
        (target / "extra").write_text("unreviewed")
        candidate = fixture.commit("unreviewed additional file")
        with self.assertRaisesRegex(ValueError, "outside"):
            inspect()
        manifest.parent.mkdir(exist_ok=True)
        manifest.write_text("unexpected\n")
        candidate = fixture.commit("support leak")
        with self.assertRaisesRegex(ValueError, "protected"):
            inspect(include=())

    def test_triage_binds_only_selected_checkout_and_never_claims_interception(self):
        from lifecycle_policy import POLICY
        policy = json.loads((ROOT / "templates/target" / POLICY).read_bytes())
        self.write(POLICY, {**policy, "enabled": False})
        observed = triage(self.target, ROOT)["observations"]
        self.assertEqual(observed["checkout"], str(self.target))
        self.assertEqual(observed["producer"], (ROOT / "VERSION").read_text().strip())
        self.assertIsNone(observed["installed"])
        self.assertEqual(observed["guard"], "disabled")
        self.assertFalse(observed["command_interception_verified"])
        self.write(POLICY, {"enabled": True})
        report = triage(self.target, ROOT)
        self.assertEqual(report["state"], "partial")
        self.assertEqual(report["observations"]["guard"], "invalid")
        self.assertFalse(report["observations"]["command_interception_verified"])

    def test_triage_is_bounded_and_never_uses_the_full_health_route(self):
        self.write(".ai/assistant/active-tasks.json",
                   {"schema_version": 1, "index_kind": "target-active-task-index", "tasks": []})
        self.write(".ai/assistant/team/active-work-index.json", {"entries":[]})
        report = triage(self.target, ROOT)
        self.assertFalse(report["validation_performed"])
        self.assertFalse(report["acceptance_granted"])
        self.assertNotIn("installation_state", report)
        self.assertEqual(report["observations"]["active_headers"], 0)
        self.assertLess(len(json.dumps(report)), 1200)
        self.write(".ai/assistant/active-tasks.json", {"tasks":[{}] * 129})
        self.assertIn("analysis_tasks", triage(self.target, ROOT)["observations"]["unknown_indexes"])
        with patch("support_triage.TargetRepositoryView.finalize", return_value=["changed"]):
            report = triage(self.target, ROOT)
            self.assertEqual(report["state"], "unavailable")
            self.assertEqual(report["observations"], {})
        self.write(".ai/assistant/active-tasks.json", {"tasks": [None]})
        report = triage(self.target, ROOT)
        self.assertIsNone(report["observations"]["active_headers"])
        self.assertEqual(report["state"], "partial")

    def test_default_status_stays_full_and_triage_cannot_shadow_acceptance(self):
        from report_adapter_health import main
        for flag in ("--initialization", "--strict-warnings", "--current-task=x", "--mode=doctor"):
            with self.subTest(flag=flag), patch.object(sys, "argv", ["status","--target",str(self.target),
                                                                  "--mode=status","--triage",flag]):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as failure:
                    main()
                self.assertEqual(failure.exception.code, 2)

    def test_claim_bytes_vs_live_sessions_and_owner_index(self):
        from team_task_control import REGISTRY, TASKS
        directory = TASKS + "/"
        index = ".ai/assistant/team/active-work-index.json"
        records, entries = [], []
        for name, surface in [("A", "src/a"), ("B", "src/b")]:
            path = directory + name + ".json"
            row = {"status": "active", "record_revision": 5, "expected_surfaces": [surface]}
            records.append(self.write(path, {**row, "id": name, "claim": {"state":"active"},
                                             "overlap": {"state":"none"}}))
            entries.append({**row, "task_id": name, "task_record": path})
        header = {"schema_version": 1, "index_kind": "target-team-active-work-index"}
        records.append(self.write(index, {**header, "entries": entries}))
        self.write(REGISTRY, {"schema_version": 2, "module_state": "enabled", "active_work_index": index,
                             "evidence_binding":{"schema_version":1,"inputs":records}})
        def review():
            return review_claims_for(self.target, ["path:src/a/file"],
                                     [{"task":"A","freshness":"recent","same_worktree": True}], None)
        observed = review()
        self.assertEqual(observed["state"], "compared", observed)
        self.assertEqual(observed["overlaps"], 1)
        self.assertTrue(observed["selected"][0]["recent_session_label"])
        self.assertEqual(observed["counts"], {"overlaps":1, "matches-recorded-bytes":1})
        from cooperation_preflight import preflight
        presence = {"coordination": {"reported_overlaps": 0, "unknown_scope_peers":0, "same_worktree_uncertain":0},
                    "sessions": [], "enabled": True, "omitted_sessions": 0}
        with patch("cooperation_preflight.operate", return_value=presence):
            ordinary = preflight(self.target, ["path:src/a/file"])
            self.assertNotIn("claim_review", ordinary)
            self.assertEqual(ordinary["decision"], "no-reported-conflict")
            scoped = preflight(self.target, ["path:src/a/file"], review_claims=True)
            self.assertEqual(scoped["decision"], "coordinate-before-work", scoped)
            self.assertEqual(scoped["claim_review"]["overlaps"], 1)
            unrelated = preflight(self.target, ["path:unrelated"], review_claims=True)
            self.assertEqual(unrelated["decision"], "no-reported-conflict", unrelated)
            self.assertFalse(unrelated["claim_review"]["selected"])
            same = preflight(self.target, ["path:src/a/file"], task_id="A", review_claims=True)
            self.assertEqual(same["claim_review"]["overlaps"], 0)
            self.assertEqual(same["claim_review"]["selected"][0]["task"], "A")
            independent = review_claims_for(self.target, ["path:src/a"],
                                             [{"task":"A","freshness":"recent","same_worktree":False}], None)
            self.assertFalse(independent["selected"][0]["recent_session_label"])
            for size in (31, 32, 33):
                refs = ["path:src/a"] + ["path:elsewhere/" + str(i) for i in range(size-1)]
                bounded = review_claims_for(self.target, refs, [], None)
                self.assertEqual(bounded["state"], "unavailable" if size > 32 else "compared", bounded)
        self.write(directory+"A.json", {"id":"A", "status":"stale", "record_revision":6,
                                        "expected_surfaces":["src/a"], "claim":{"state":"expired"}})
        changed = review()
        self.assertEqual(changed["state"], "unverified")
        self.assertFalse(changed["selected"][0]["index_agrees"])
        self.assertEqual(changed["selected"][0]["input"], "stale")
        self.assertEqual(changed["overlaps"], 1)
        with patch("cooperation_preflight.operate", return_value=presence):
            stale = preflight(self.target, ["path:unrelated"], review_claims=True)
            self.assertEqual(stale["decision"], "unknown", stale)
            self.assertEqual(stale["claim_review"]["selected"][0]["input"], "stale")
        self.write(index, {**header, "entries":[entries[1], entries[1]]})
        self.assertEqual(review()["state"], "unavailable")

    def test_unavailable_team_does_not_create_clearance(self):
        result = review_claims_for(self.target, ["path:src"], [], None)
        self.assertEqual(result["state"], "unavailable")
        self.assertEqual(result["authority"], "none")
