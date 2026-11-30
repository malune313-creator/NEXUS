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
