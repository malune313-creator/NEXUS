import copy
import unittest

from nexus_core.engine import RevisionConflict
from nexus_core.mne_domain import apply_mne_event, traverse_mne
from nexus_core.mne_projection import build_mne_pim_projection
from test_engine import sample

STAMP = "2026-11-29T12:00:00Z"


def vertex(ident, kind, status="HYPOTHESIS"):
    return {
        "vertex_id": ident, "kind": kind, "title": ident, "description": "",
        "epistemic_status": status, "lifecycle": "ACTIVE",
        "provenance": {"source_type": "USER", "recorded_at": STAMP,
            "actor_ref": "owner", "method": "test"},
        "tags": [],
    }


def edge(ident, source, target, relation="ASSOCIATED_WITH", direction="UNDIRECTED"):
    return {
        "edge_id": ident, "source_vertex_id": source, "target_vertex_id": target,
        "relation_type": relation, "directionality": direction,
        "epistemic_status": "HYPOTHESIS", "lifecycle": "ACTIVE",
        "provenance": {"source_type": "USER", "recorded_at": STAMP,
            "actor_ref": "owner", "method": "test"},
        "rationale": "bounded traversal test",
    }


def event(ident, event_type, payload, revision=0):
    return {
        "event_id": ident, "event_type": event_type,
        "expected_pim_revision": 0, "expected_network_revision": revision,
        "actor_ref": "owner", "reason": "unit test",
        "occurred_at": STAMP, "payload": payload,
    }


class MNEDomainTests(unittest.TestCase):
    def base(self):
        return build_mne_pim_projection(sample(), created_at=STAMP)["snapshot"]

    def test_add_vertex_is_revisioned_and_does_not_mutate_input(self):
        before = self.base()
        original = copy.deepcopy(before)
        result = apply_mne_event(before, event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        self.assertEqual(before, original)
        self.assertEqual(result["snapshot"]["network_revision"], 1)
        self.assertEqual(result["snapshot"]["vertices"][-1]["vertex_id"], "hyp-new")
        self.assertEqual(len(result["event_log"]), 1)

    def test_add_edge_requires_existing_typed_endpoints(self):
        result = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        added = apply_mne_event(result["snapshot"], event("ev-2", "EDGE_ADDED",
            {"edge": edge("edge-new", "hyp-new", "pim:pim_node_ref:root")}, revision=1),
            event_log=result["event_log"], expected_pim_revision=0, expected_network_revision=1)
        self.assertEqual(added["snapshot"]["network_revision"], 2)

    def test_invalid_endpoint_kind_rejected_atomically(self):
        with self.assertRaises(ValueError):
            apply_mne_event(self.base(), event("ev-1", "EDGE_ADDED",
                {"edge": edge("bad", "pim:pim_node_ref:root", "pim:evidence_ref:e1", "SUPPORTS", "DIRECTED")}),
                expected_pim_revision=0, expected_network_revision=0)

    def test_revision_conflict_rejected(self):
        with self.assertRaises(RevisionConflict):
            apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
                {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
                expected_pim_revision=0, expected_network_revision=4)

    def test_idempotent_replay_returns_same_snapshot(self):
        first = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        replay = apply_mne_event(first["snapshot"], event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            event_log=first["event_log"], expected_pim_revision=0, expected_network_revision=0)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["snapshot"], first["snapshot"])

    def test_event_id_reuse_with_different_payload_rejected(self):
        first = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        with self.assertRaisesRegex(ValueError, "different content"):
            apply_mne_event(first["snapshot"], event("ev-1", "VERTEX_ADDED",
                {"vertex": vertex("hyp-other", "HYPOTHESIS")}),
                event_log=first["event_log"], expected_pim_revision=0, expected_network_revision=0)

    def test_tampered_event_log_rejected(self):
        first = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-new", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        log = copy.deepcopy(first["event_log"])
        log[0]["reason"] = "tampered"
        with self.assertRaisesRegex(ValueError, "event hash mismatch"):
            apply_mne_event(first["snapshot"], event("ev-2", "VERTEX_ADDED",
                {"vertex": vertex("hyp-next", "HYPOTHESIS")}, revision=1),
                event_log=log, expected_pim_revision=0, expected_network_revision=1)

    def test_verified_or_canonical_vertex_creation_forbidden(self):
        with self.assertRaisesRegex(ValueError, "only exploratory"):
            apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
                {"vertex": vertex("fake-ref", "PIM_NODE_REF")}),
                expected_pim_revision=0, expected_network_revision=0)

    def test_mne_cannot_mark_vertex_verified(self):
        with self.assertRaisesRegex(ValueError, "cannot assert VERIFIED"):
            apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
                {"vertex": vertex("hyp-new", "HYPOTHESIS", "VERIFIED")}),
                expected_pim_revision=0, expected_network_revision=0)

    def test_traversal_is_deterministic_and_typed(self):
        snap = self.base()
        snap["vertices"].extend([vertex("hyp-a", "HYPOTHESIS"), vertex("hyp-b", "HYPOTHESIS")])
        snap["edges"].extend([
            edge("z-edge", "pim:pim_node_ref:root", "hyp-b"),
            edge("a-edge", "pim:pim_node_ref:root", "hyp-a"),
            edge("b-edge", "hyp-a", "hyp-b"),
        ])
        # This fixture mutation is validated as a read-only query input.
        from nexus_core.mne_domain import _snapshot_hash
        snap["content_hash"] = _snapshot_hash(snap)
        first = traverse_mne(snap, start_vertex_id="pim:pim_node_ref:root",
            relation_types=["ASSOCIATED_WITH"], direction="OUTGOING",
            max_depth=2, max_expansions=20, max_results=20)
        second = traverse_mne(snap, start_vertex_id="pim:pim_node_ref:root",
            relation_types=["ASSOCIATED_WITH"], direction="OUTGOING",
            max_depth=2, max_expansions=20, max_results=20)
        self.assertEqual(first, second)
        self.assertEqual([x["vertex_id"] for x in first["results"]], ["hyp-a", "hyp-b"])
        self.assertEqual(first["alignment_state"], "NOT_VERIFIED")

    def test_traversal_requires_explicit_relation_and_budgets(self):
        with self.assertRaises(ValueError):
            traverse_mne(self.base(), start_vertex_id="pim:pim_node_ref:root",
                relation_types=[], direction="BOTH", max_depth=2,
                max_expansions=10, max_results=10)

    def test_traversal_is_bounded(self):
        snap = self.base()
        snap["vertices"].extend([vertex("hyp-a", "HYPOTHESIS"), vertex("hyp-b", "HYPOTHESIS")])
        snap["edges"].extend([
            edge("a-edge", "pim:pim_node_ref:root", "hyp-a"),
            edge("b-edge", "pim:pim_node_ref:root", "hyp-b"),
        ])
        from nexus_core.mne_domain import _snapshot_hash
        snap["content_hash"] = _snapshot_hash(snap)
        result = traverse_mne(snap, start_vertex_id="pim:pim_node_ref:root",
            relation_types=["ASSOCIATED_WITH"], direction="OUTGOING",
            max_depth=3, max_expansions=1, max_results=10)
        self.assertTrue(result["truncated"])
        self.assertLessEqual(result["expansions"], 1)

    def test_traversal_rejects_unknown_start(self):
        with self.assertRaisesRegex(ValueError, "unknown start"):
            traverse_mne(self.base(), start_vertex_id="missing",
                relation_types=["ASSOCIATED_WITH"], direction="BOTH",
                max_depth=2, max_expansions=10, max_results=10)

    def test_provenance_cycle_policy_remains_enforced(self):
        snap = self.base()
        snap["vertices"].extend([vertex("hyp-a", "HYPOTHESIS"), vertex("obs-a", "OBSERVATION")])
        snap["edges"].extend([
            edge("derive-a", "hyp-a", "obs-a", "DERIVED_FROM", "DIRECTED"),
            edge("derive-b", "obs-a", "hyp-a", "DERIVED_FROM", "DIRECTED"),
        ])
        from nexus_core.mne_domain import _snapshot_hash
        snap["content_hash"] = _snapshot_hash(snap)
        with self.assertRaises(ValueError):
            traverse_mne(snap, start_vertex_id="hyp-a",
                relation_types=["DERIVED_FROM"], direction="BOTH",
                max_depth=2, max_expansions=10, max_results=10)


    def test_truncated_event_log_is_rejected(self):
        first = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-a", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        second = apply_mne_event(first["snapshot"], event("ev-2", "VERTEX_ADDED",
            {"vertex": vertex("hyp-b", "HYPOTHESIS")}, revision=1),
            event_log=first["event_log"], expected_pim_revision=0, expected_network_revision=1)
        with self.assertRaisesRegex(ValueError, "event log head"):
            apply_mne_event(second["snapshot"], event("ev-3", "VERTEX_ADDED",
                {"vertex": vertex("hyp-c", "HYPOTHESIS")}, revision=2),
                event_log=first["event_log"], expected_pim_revision=0, expected_network_revision=2)

    def test_reordered_event_log_is_rejected(self):
        first = apply_mne_event(self.base(), event("ev-1", "VERTEX_ADDED",
            {"vertex": vertex("hyp-a", "HYPOTHESIS")}),
            expected_pim_revision=0, expected_network_revision=0)
        second = apply_mne_event(first["snapshot"], event("ev-2", "VERTEX_ADDED",
            {"vertex": vertex("hyp-b", "HYPOTHESIS")}, revision=1),
            event_log=first["event_log"], expected_pim_revision=0, expected_network_revision=1)
        reordered = list(reversed(second["event_log"]))
        with self.assertRaisesRegex(ValueError, "predecessor mismatch"):
            apply_mne_event(second["snapshot"], event("ev-3", "VERTEX_ADDED",
                {"vertex": vertex("hyp-c", "HYPOTHESIS")}, revision=2),
                event_log=reordered, expected_pim_revision=0, expected_network_revision=2)


if __name__ == "__main__":
    unittest.main()
