import unittest

from jsonschema import Draft202012Validator

from nexus_core.mne_contract import MNEValidationError, RELATION_REGISTRY, load_mne_schema, validate_mne_snapshot


def provenance():
    return {"source_type": "USER", "recorded_at": "2026-11-29T12:00:00Z"}


def vertex(ident, kind, ref=None):
    return {
        "vertex_id": ident, "kind": kind, "canonical_ref": ref,
        "epistemic_status": "UNKNOWN", "lifecycle": "ACTIVE",
        "provenance": provenance(), "tags": [],
    }


def edge(ident, source, target, relation, direction):
    return {
        "edge_id": ident, "source_vertex_id": source, "target_vertex_id": target,
        "relation_type": relation, "directionality": direction,
        "epistemic_status": "HYPOTHESIS", "lifecycle": "ACTIVE",
        "provenance": provenance(), "rationale": "contract test",
    }


def snapshot():
    return {
        "schema_version": "1.0.0", "project_id": "p-1", "network_id": "m-1",
        "network_revision": 0, "pim_revision": 4, "pim_content_hash": "a" * 64,
        "created_at": "2026-11-29T12:00:00Z",
        "vertices": [
            vertex("node-a", "PIM_NODE_REF", "pim-node-a"),
            vertex("node-b", "PIM_NODE_REF", "pim-node-b"),
            vertex("hyp-a", "HYPOTHESIS"), vertex("obs-a", "OBSERVATION"),
            vertex("evidence-a", "EVIDENCE_REF", "evidence-1"),
            vertex("constraint-a", "CONSTRAINT"), vertex("solution-a", "SOLUTION_CANDIDATE"),
            vertex("question-a", "QUESTION"), vertex("decision-a", "DECISION_REF", "decision-1"),
        ],
        "edges": [
            edge("assoc-1", "node-a", "node-b", "ASSOCIATED_WITH", "UNDIRECTED"),
            edge("cause-1", "hyp-a", "obs-a", "HYPOTHESIZES_CAUSE", "DIRECTED"),
            edge("supports-1", "evidence-a", "hyp-a", "SUPPORTS", "DIRECTED"),
            edge("candidate-1", "solution-a", "question-a", "CANDIDATE_SOLUTION_FOR", "DIRECTED"),
            edge("constraint-1", "node-a", "constraint-a", "SHARES_CONSTRAINT", "UNDIRECTED"),
            edge("implements-1", "node-a", "decision-a", "IMPLEMENTS", "DIRECTED"),
        ],
        "proposals": [{
            "proposal_id": "proposal-1", "target_refs": ["node-a"], "origin_refs": ["solution-a"],
            "support_refs": ["evidence-a"], "contradiction_refs": [],
            "description": "Candidate only", "lifecycle": "DRAFT",
            "decision_ref": None, "created_at": "2026-11-29T12:00:00Z",
        }],
        "conflicts": [], "quarantine": [], "event_head": None, "content_hash": "b" * 64,
    }


class MNEContractTests(unittest.TestCase):
    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(load_mne_schema())

    def test_valid_snapshot_passes_and_known_refs_resolve(self):
        validate_mne_snapshot(snapshot(), known_pim_refs={"pim-node-a", "pim-node-b", "evidence-1", "decision-1"})

    def test_unknown_pim_reference_fails_closed(self):
        with self.assertRaisesRegex(MNEValidationError, "unresolved canonical_ref"):
            validate_mne_snapshot(snapshot(), known_pim_refs={"pim-node-a"})

    def test_unknown_relation_is_rejected_by_schema(self):
        data = snapshot()
        data["edges"][0]["relation_type"] = "MAGIC_LINK"
        with self.assertRaisesRegex(MNEValidationError, "schema violation"):
            validate_mne_snapshot(data)

    def test_endpoint_kind_mismatch_is_rejected(self):
        data = snapshot()
        data["edges"].append(edge("bad-support", "hyp-a", "evidence-a", "SUPPORTS", "DIRECTED"))
        with self.assertRaisesRegex(MNEValidationError, "invalid endpoint kinds"):
            validate_mne_snapshot(data)

    def test_relation_directionality_is_enforced(self):
        data = snapshot()
        data["edges"][0]["directionality"] = "DIRECTED"
        with self.assertRaisesRegex(MNEValidationError, "invalid directionality"):
            validate_mne_snapshot(data)

    def test_confidence_requires_method_and_assessor(self):
        data = snapshot()
        data["vertices"][0]["confidence"] = 0.8
        with self.assertRaisesRegex(MNEValidationError, "schema violation"):
            validate_mne_snapshot(data)

    def test_edge_confidence_requires_method_and_assessor(self):
        data = snapshot()
        data["edges"][0]["confidence"] = 0.7
        with self.assertRaisesRegex(MNEValidationError, "schema violation"):
            validate_mne_snapshot(data)

    def test_derived_from_cycle_is_rejected(self):
        data = snapshot()
        data["edges"].extend([
            edge("derive-a", "hyp-a", "obs-a", "DERIVED_FROM", "DIRECTED"),
            edge("derive-b", "obs-a", "hyp-a", "DERIVED_FROM", "DIRECTED"),
        ])
        with self.assertRaisesRegex(MNEValidationError, "DERIVED_FROM provenance cycle"):
            validate_mne_snapshot(data)

    def test_exploratory_causal_cycle_is_allowed(self):
        data = snapshot()
        data["edges"].extend([
            edge("cycle-a", "hyp-a", "obs-a", "HYPOTHESIZES_CAUSE", "DIRECTED"),
            edge("cycle-b", "obs-a", "hyp-a", "HYPOTHESIZES_CAUSE", "DIRECTED"),
        ])
        validate_mne_snapshot(data)

    def test_duplicate_ids_across_record_types_are_rejected(self):
        data = snapshot()
        data["proposals"][0]["proposal_id"] = "node-a"
        with self.assertRaisesRegex(MNEValidationError, "duplicate MNE record ID"):
            validate_mne_snapshot(data)

    def test_proposal_cannot_reference_missing_vertices(self):
        data = snapshot()
        data["proposals"][0]["target_refs"] = ["missing"]
        with self.assertRaisesRegex(MNEValidationError, "unresolved refs"):
            validate_mne_snapshot(data)

    def test_dependency_edges_are_only_pim_node_to_pim_node(self):
        data = snapshot()
        data["edges"].append(edge("dep-bad", "hyp-a", "node-a", "DEPENDS_ON", "DIRECTED"))
        with self.assertRaisesRegex(MNEValidationError, "invalid endpoint kinds"):
            validate_mne_snapshot(data)

    def test_relation_registry_is_explicit(self):
        self.assertEqual(len(RELATION_REGISTRY), 10)
        self.assertEqual(RELATION_REGISTRY["DEPENDS_ON"]["directionality"], "DIRECTED")


if __name__ == "__main__":
    unittest.main()
