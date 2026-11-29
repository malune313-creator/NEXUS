import copy
import unittest

from nexus_core.engine import RevisionConflict
from nexus_core.mne_domain import _snapshot_hash
from nexus_core.mne_projection import build_mne_pim_projection
from nexus_core.mne_proposals import apply_mne_proposal_event
from test_engine import sample

STAMP = "2026-11-29T13:00:00Z"


def ref_vertex(ident, kind):
    return {
        "vertex_id": ident, "kind": kind, "canonical_ref": ident.split(":", 1)[-1],
        "title": ident, "description": "",
        "epistemic_status": "OBSERVED", "lifecycle": "ACTIVE",
        "provenance": {"source_type": "PIM", "recorded_at": STAMP,
                       "actor_ref": "host", "method": "projection"},
        "tags": [],
    }


def event(ident, kind, payload, revision=0):
    return {"event_id": ident, "event_type": kind,
            "expected_pim_revision": 0, "expected_network_revision": revision,
            "actor_ref": "reviewer", "reason": "proposal lifecycle test",
            "occurred_at": STAMP, "payload": payload}


class MNEProposalTests(unittest.TestCase):
    def base(self):
        snap = build_mne_pim_projection(sample(), created_at=STAMP)["snapshot"]
        snap["vertices"].extend([
            ref_vertex("goal-ref", "PIM_NODE_REF"),
            ref_vertex("evidence-ref", "EVIDENCE_REF"),
            ref_vertex("decision-boundary", "DECISION_REF"),
            ref_vertex("decision-final", "DECISION_REF"),
        ])
        snap["content_hash"] = _snapshot_hash(snap)
        return snap

    def proposal(self):
        return {
            "proposal_id": "proposal-1",
            "target_refs": ["goal-ref"],
            "origin_refs": ["evidence-ref"],
            "support_refs": ["evidence-ref"],
            "contradiction_refs": [],
            "goal_refs": ["goal-ref"],
            "constraint_refs": [],
            "boundary_assessment": "PASS",
            "boundary_assessment_ref": "decision-boundary",
            "description": "Candidate change for the project goal",
            "lifecycle": "DRAFT",
            "decision_ref": None,
            "created_at": STAMP,
        }

    def apply(self, snap, log, ev, revision):
        return apply_mne_proposal_event(
            snap, ev, event_log=log, expected_pim_revision=0,
            expected_network_revision=revision,
            authorized_decision_refs={"decision-final"},
        )

    def test_add_proposal_is_draft_and_immutable_copy(self):
        snap = self.base()
        before = copy.deepcopy(snap)
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED",
            {"proposal": self.proposal()}), 0)
        self.assertEqual(snap, before)
        self.assertEqual(out["snapshot"]["proposals"][0]["lifecycle"], "DRAFT")
        self.assertEqual(out["snapshot"]["network_revision"], 1)

    def test_ready_for_review_requires_complete_review_packet(self):
        snap = self.base()
        p = self.proposal()
        p["support_refs"] = []
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": p}), 0)
        with self.assertRaisesRegex(ValueError, "supporting evidence"):
            self.apply(out["snapshot"], out["event_log"],
                event("e2", "PROPOSAL_TRANSITIONED",
                    {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)

    def test_ready_for_review_requires_pass_boundary_assessment(self):
        snap = self.base()
        p = self.proposal()
        p["boundary_assessment"] = "UNKNOWN"
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": p}), 0)
        with self.assertRaisesRegex(ValueError, "must be PASS"):
            self.apply(out["snapshot"], out["event_log"],
                event("e2", "PROPOSAL_TRANSITIONED",
                    {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)

    def test_ready_for_review_requires_decision_reference_for_boundary_check(self):
        snap = self.base()
        p = self.proposal()
        p["boundary_assessment_ref"] = "evidence-ref"
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": p}), 0)
        with self.assertRaisesRegex(ValueError, "DECISION_REF"):
            self.apply(out["snapshot"], out["event_log"],
                event("e2", "PROPOSAL_TRANSITIONED",
                    {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)

    def test_acceptance_requires_host_authorized_decision_ref(self):
        snap = self.base()
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED",
            {"proposal": self.proposal()}), 0)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e2", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)
        with self.assertRaisesRegex(ValueError, "host-verified"):
            apply_mne_proposal_event(out["snapshot"],
                event("e3", "PROPOSAL_TRANSITIONED",
                    {"proposal_id": "proposal-1", "to_lifecycle": "ACCEPTED", "decision_ref": "decision-final"}, 2),
                event_log=out["event_log"], expected_pim_revision=0,
                expected_network_revision=2, authorized_decision_refs=set())
        accepted = self.apply(out["snapshot"], out["event_log"],
            event("e3", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "ACCEPTED", "decision_ref": "decision-final"}, 2), 2)
        self.assertEqual(accepted["snapshot"]["proposals"][0]["lifecycle"], "ACCEPTED")
        self.assertEqual(accepted["snapshot"]["proposals"][0]["decision_ref"], "decision-final")

    def test_rejected_decision_is_also_audited_and_terminal(self):
        snap = self.base()
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": self.proposal()}), 0)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e2", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e3", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "REJECTED", "decision_ref": "decision-final"}, 2), 2)
        with self.assertRaisesRegex(ValueError, "invalid proposal lifecycle"):
            self.apply(out["snapshot"], out["event_log"],
                event("e4", "PROPOSAL_TRANSITIONED",
                    {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 3), 3)

    def test_deferred_can_return_to_review_after_revisioned_followup(self):
        snap = self.base()
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": self.proposal()}), 0)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e2", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 1), 1)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e3", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "DEFERRED", "decision_ref": "decision-final"}, 2), 2)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e4", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "READY_FOR_REVIEW", "decision_ref": None}, 3), 3)
        self.assertEqual(out["snapshot"]["proposals"][0]["lifecycle"], "READY_FOR_REVIEW")

    def test_event_replay_is_idempotent(self):
        snap = self.base()
        ev = event("e1", "PROPOSAL_ADDED", {"proposal": self.proposal()})
        first = self.apply(snap, [], ev, 0)
        replay = self.apply(first["snapshot"], first["event_log"], ev, 0)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["snapshot"], first["snapshot"])

    def test_stale_revision_rejected(self):
        with self.assertRaises(RevisionConflict):
            apply_mne_proposal_event(self.base(),
                event("e1", "PROPOSAL_ADDED", {"proposal": self.proposal()}),
                expected_pim_revision=1, expected_network_revision=0)

    def test_known_contradictions_are_preserved(self):
        snap = self.base()
        p = self.proposal()
        p["contradiction_refs"] = ["evidence-ref"]
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": p}), 0)
        self.assertEqual(out["snapshot"]["proposals"][0]["contradiction_refs"], ["evidence-ref"])

    def test_withdrawal_does_not_forge_approval(self):
        snap = self.base()
        out = self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": self.proposal()}), 0)
        out = self.apply(out["snapshot"], out["event_log"],
            event("e2", "PROPOSAL_TRANSITIONED",
                {"proposal_id": "proposal-1", "to_lifecycle": "WITHDRAWN", "decision_ref": None}, 1), 1)
        self.assertIsNone(out["snapshot"]["proposals"][0]["decision_ref"])

    def test_duplicate_or_dangling_refs_fail_contract(self):
        snap = self.base()
        p = self.proposal()
        p["goal_refs"] = ["missing"]
        with self.assertRaises(ValueError):
            self.apply(snap, [], event("e1", "PROPOSAL_ADDED", {"proposal": p}), 0)


if __name__ == "__main__":
    unittest.main()
