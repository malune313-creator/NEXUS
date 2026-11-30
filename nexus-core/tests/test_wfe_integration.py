import unittest

from nexus_core import (
    RevisionConflict, ValidationError, canonical_pim_hash, create_checkpoint,
    review_project_routes,
)
from test_engine import sample
from test_mne_integration import STAMP, make_snapshot


class FixtureProvider:
    provider_id = "offline-fixture"

    def __init__(self, *, hint="api", violations=(), evidence="ev1"):
        self.hint = hint
        self.violations = violations
        self.evidence = evidence
        self.calls = 0

    def propose_routes(self, request):
        self.calls += 1
        self.seen_revision = request["ocean_map"]["project_revision"]
        request["ocean_map"]["goal_contract"]["goal_invariants"].clear()
        request["constraints"][0]["class"] = "C5"
        return {"routes": [{
            "id": "route-1", "strategy": "ADAPT_WITHIN", "description": "Review API behavior",
            "constraint_ids": ["hard"], "assumptions": [], "risks": [],
            "evidence": [{"ref": self.evidence}], "violates_constraints": list(self.violations),
            "reversibility": "reversible", "affected_node_ids": [self.hint],
        }]}


class ProjectRouteReviewTests(unittest.TestCase):
    def setUp(self):
        self.project = sample()
        self.project["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        self.snapshot = make_snapshot(self.project)
        self.options = {
            "request_id": "request-1", "timestamp": STAMP, "expected_project_revision": 0,
            "expected_project_hash": canonical_pim_hash(self.project), "focus_node_ids": ["api"],
            "trigger": "Validate API dependency", "constraints": [{
                "id": "hard", "class": "C2", "statement": "Keep mandatory checks",
                "evidence": [{"ref": "ev1"}],
            }],
        }

    def test_round_trip_links_checkpoint_route_and_downstream_impact(self):
        provider = FixtureProvider()
        checkpoint = create_checkpoint(
            self.project, checkpoint_id="cp-1", actor="owner", reason="Review", timestamp=STAMP,
        )
        result = review_project_routes(
            self.project, self.snapshot, provider, checkpoint=checkpoint, **self.options,
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["provider_id"], "offline-fixture")
        self.assertEqual(provider.seen_revision, self.project["revision"])
        self.assertEqual(result["request"]["project_hash"], canonical_pim_hash(self.project))
        self.assertTrue(result["request"]["goal_contract"]["goal_invariants"])
        self.assertEqual(result["request"]["constraints"][0]["class"], "C2")
        self.assertEqual(result["resume"]["status"], "RESUME_SAFE")
        self.assertIn("ui", result["cie_review"]["canonical_cie"]["affected_nodes"])
        self.assertFalse(result["authorization_granted"])
        self.assertFalse(result["execution_performed"])

    def test_hard_boundary_violation_blocks_even_after_provider_changes_its_copy(self):
        result = review_project_routes(
            self.project, self.snapshot, FixtureProvider(violations=["hard"]), **self.options,
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("C1/C2", " ".join(result["errors"]))
        self.assertEqual(result["routes"], [])
        self.assertIsNone(result["cie_review"])

    def test_unknown_affected_node_blocks(self):
        result = review_project_routes(
            self.project, self.snapshot, FixtureProvider(hint="unknown"), **self.options,
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("affected_node_ids", " ".join(result["errors"]))

    def test_unresolved_route_evidence_blocks(self):
        result = review_project_routes(
            self.project, self.snapshot, FixtureProvider(evidence="missing"), **self.options,
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("unresolved evidence", " ".join(result["errors"]))

    def test_stale_revision_and_missing_c6_test_stop_before_provider(self):
        provider = FixtureProvider()
        with self.assertRaises(RevisionConflict):
            review_project_routes(
                self.project, self.snapshot, provider, **(self.options | {"expected_project_revision": 1}),
            )
        self.options["constraints"][0]["class"] = "C6"
        with self.assertRaisesRegex(ValidationError, "next_discriminating_test"):
            review_project_routes(self.project, self.snapshot, provider, **self.options)
        self.assertEqual(provider.calls, 0)


class StoredRouteReviewTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        from nexus_core import ProjectStore

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "projects.sqlite"
        self.store = ProjectStore(self.path)
        self.project = sample()
        self.project["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        self.store.create(self.project)
        self.snapshot = make_snapshot(self.project)
        self.options = {
            "request_id": "stored-1", "timestamp": STAMP, "expected_project_revision": 0,
            "expected_project_hash": canonical_pim_hash(self.project), "focus_node_ids": ["api"],
            "trigger": "Validate API dependency", "constraints": [{
                "id": "hard", "class": "C2", "statement": "Keep mandatory checks",
                "evidence": [{"ref": "ev1"}],
            }],
        }

    def run_review(self, provider, **overrides):
        from nexus_core import review_stored_project_routes
        return review_stored_project_routes(
            self.store, "demo", self.snapshot, provider, **(self.options | overrides),
        )

    def test_reopen_and_replay_without_calling_provider(self):
        from nexus_core import ProjectStore
        result = self.run_review(FixtureProvider())
        self.store = ProjectStore(self.path)
        provider = FixtureProvider()
        self.assertEqual(self.run_review(provider), result)
        self.assertEqual(provider.calls, 0)
        record = self.store.load_route_review("demo", "stored-1")
        self.assertEqual(record["network_snapshot"], self.snapshot)
        self.assertEqual(self.store.load("demo"), self.project)
        with self.assertRaises(RevisionConflict):
            self.run_review(provider, trigger="Different request")
        self.assertEqual(provider.calls, 0)

    def test_stale_result_is_not_recorded(self):
        class AdvancingProvider(FixtureProvider):
            def propose_routes(inner, request):
                self.store.append_event("demo", {
                    "event_id": "advance", "type": "EVIDENCE_REGISTERED", "actor": "owner",
                    "reason": "New evidence", "timestamp": STAMP,
                    "payload": {"evidence": {"evidence_id": "new", "source": "test://new"}},
                }, expected_revision=0)
                return super().propose_routes(request)

        with self.assertRaisesRegex(RevisionConflict, "advanced"):
            self.run_review(AdvancingProvider())
        with self.assertRaises(KeyError):
            self.store.load_route_review("demo", "stored-1")

    def test_provider_error_can_be_retried(self):
        class FailingProvider(FixtureProvider):
            def propose_routes(self, request):
                raise RuntimeError("offline")

        self.assertEqual(self.run_review(FailingProvider())["status"], "PROVIDER_ERROR")
        self.assertEqual(self.run_review(FixtureProvider())["status"], "PASS")
