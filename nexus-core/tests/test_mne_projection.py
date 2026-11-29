import copy
import unittest
from nexus_core.engine import RevisionConflict
from nexus_core.mne_projection import build_mne_pim_projection, canonical_pim_hash, verify_mne_pim_projection
from test_engine import sample

STAMP = "2026-11-29T12:00:00Z"

class MNEProjectionTests(unittest.TestCase):
    def test_deterministic_output(self):
        p = sample()
        self.assertEqual(build_mne_pim_projection(p, created_at=STAMP), build_mne_pim_projection(p, created_at=STAMP))

    def test_projects_nodes_evidence_and_prerequisites(self):
        result = build_mne_pim_projection(sample(), created_at=STAMP)
        self.assertEqual({v["kind"] for v in result["snapshot"]["vertices"]}, {"PIM_NODE_REF", "EVIDENCE_REF"})
        self.assertEqual(len(result["snapshot"]["edges"]), 2)
        self.assertTrue(all(e["relation_type"] == "DEPENDS_ON" for e in result["snapshot"]["edges"]))
        self.assertEqual(result["alignment_state"], "NOT_VERIFIED")
        self.assertFalse(result["authority"]["dispatch_permitted"])

    def test_empty_project_collections(self):
        p = sample()
        p.update(nodes=[], dependencies=[], evidence=[], decisions=[])
        result = build_mne_pim_projection(p, created_at=STAMP)
        self.assertEqual(result["snapshot"]["vertices"], [])
        self.assertEqual(result["snapshot"]["edges"], [])

    def test_multiple_roots_do_not_create_parent_edges(self):
        p = sample()
        for node in p["nodes"]:
            node["parent_id"] = None
        snapshot = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        self.assertEqual(len(snapshot["vertices"]), 4)
        self.assertEqual(len(snapshot["edges"]), 2)

    def test_move_preserves_vertex_identity_and_changes_binding(self):
        from nexus_core.tree import move_node
        p = sample()
        before = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        moved = move_node(p, "ui", "root", expected_revision=0, event_id="move-ui",
            actor="owner", reason="test move", timestamp=STAMP)
        after = build_mne_pim_projection(moved, created_at=STAMP)["snapshot"]
        self.assertEqual({v["vertex_id"] for v in before["vertices"]}, {v["vertex_id"] for v in after["vertices"]})
        self.assertNotEqual(before["pim_content_hash"], after["pim_content_hash"])

    def test_reorder_preserves_vertex_identity(self):
        from nexus_core.tree import reorder_node
        p = sample()
        before = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        reordered = reorder_node(p, "ui", 7, expected_revision=0, event_id="reorder-ui",
            actor="owner", reason="test reorder", timestamp=STAMP)
        after = build_mne_pim_projection(reordered, created_at=STAMP)["snapshot"]
        self.assertEqual({v["vertex_id"] for v in before["vertices"]}, {v["vertex_id"] for v in after["vertices"]})

    def test_expected_revision_mismatch_rejected(self):
        with self.assertRaises(RevisionConflict):
            build_mne_pim_projection(sample(), created_at=STAMP, expected_pim_revision=9)

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            build_mne_pim_projection(sample(), created_at="2026-11-29T12:00:00")

    def test_input_is_not_mutated(self):
        p = sample()
        original = copy.deepcopy(p)
        build_mne_pim_projection(p, created_at=STAMP)
        self.assertEqual(p, original)

    def test_verification_and_stale_detection(self):
        p = sample()
        snapshot = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        self.assertTrue(verify_mne_pim_projection(snapshot, p)["binding_match"])
        changed = copy.deepcopy(p)
        changed["revision"] += 1
        self.assertEqual(verify_mne_pim_projection(snapshot, changed)["alignment_state"], "STALE")

    def test_snapshot_tampering_is_invalid(self):
        p = sample()
        snapshot = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        snapshot["vertices"][0]["title"] = "tampered"
        self.assertEqual(verify_mne_pim_projection(snapshot, p)["alignment_state"], "INVALID")

    def test_canonical_hash_ignores_object_key_order(self):
        p = sample()
        self.assertEqual(canonical_pim_hash(p), canonical_pim_hash(dict(reversed(list(p.items())))))

    def test_interface_reference_projection(self):
        p = sample()
        p["interface_contracts"] = [{"interface_id": "orders.v1", "provider_node_id": "root",
            "consumer_node_ids": ["api"], "contract_version": "1.0", "status": "ACTIVE"}]
        snapshot = build_mne_pim_projection(p, created_at=STAMP)["snapshot"]
        item = next(v for v in snapshot["vertices"] if v["kind"] == "INTERFACE_REF")
        self.assertEqual(item["canonical_ref"], "interface_ref:orders.v1")

    def test_invalid_interface_reference_rejected(self):
        p = sample()
        p["interface_contracts"] = [{"interface_id": "bad", "provider_node_id": "missing"}]
        with self.assertRaises(ValueError):
            build_mne_pim_projection(p, created_at=STAMP)

if __name__ == "__main__":
    unittest.main()
