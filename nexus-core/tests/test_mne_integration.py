import copy
import unittest

from nexus_core.engine import ValidationError
from nexus_core.mne_domain import _snapshot_hash
from nexus_core.mne_integration import (
    analyze_hybrid_change_impact, build_wfe_handoff, verify_hybrid_alignment,
)
from nexus_core.mne_projection import build_mne_pim_projection
from test_engine import sample

STAMP = "2026-11-29T14:00:00Z"


def make_snapshot(project):
    return build_mne_pim_projection(project, created_at=STAMP)["snapshot"]


def add_exploratory(snapshot, *, vertex_id="hyp-1", target="pim:pim_node_ref:api"):
    result = copy.deepcopy(snapshot)
    result["vertices"].append({
        "vertex_id": vertex_id, "kind": "HYPOTHESIS", "canonical_ref": None,
        "title": "Possible shared failure mode", "description": "Exploratory only",
        "epistemic_status": "HYPOTHESIS", "lifecycle": "ACTIVE",
        "provenance": {
            "source_type": "USER", "source_ref": "note:1", "actor_ref": "tester",
            "observed_at": None, "recorded_at": STAMP, "method": "TEST_FIXTURE",
            "source_hash": None,
        }, "tags": [],
    })
    result["edges"].extend([
        {
            "edge_id": "explore-associated-root", "source_vertex_id": "pim:pim_node_ref:root",
            "target_vertex_id": vertex_id, "relation_type": "ASSOCIATED_WITH",
            "directionality": "UNDIRECTED", "epistemic_status": "HYPOTHESIS",
            "lifecycle": "ACTIVE", "provenance": {
                "source_type": "USER", "source_ref": "note:1", "actor_ref": "tester",
                "observed_at": None, "recorded_at": STAMP, "method": "EXPLORATORY_ASSOCIATION",
                "source_hash": None,
            }, "rationale": "Exploratory association only",
            "confidence": None, "confidence_method": None, "assessor_ref": None,
        },
        {
            "edge_id": "explore-affects-ui", "source_vertex_id": vertex_id,
            "target_vertex_id": target, "relation_type": "AFFECTS",
            "directionality": "DIRECTED", "epistemic_status": "HYPOTHESIS",
            "lifecycle": "ACTIVE", "provenance": {
                "source_type": "USER", "source_ref": "note:1", "actor_ref": "tester",
                "observed_at": None, "recorded_at": STAMP, "method": "EXPLORATORY_HYPOTHESIS",
                "source_hash": None,
            }, "rationale": "Candidate relationship, not proven impact",
            "confidence": None, "confidence_method": None, "assessor_ref": None,
        },
    ])
    result["content_hash"] = _snapshot_hash(result)
    return result


class MNEIntegrationTests(unittest.TestCase):
    def test_projection_aligns_tree_and_dependencies_without_parent_edges(self):
        p = sample()
        p["nodes"][1]["parent_id"] = "root"
        p["nodes"][2]["parent_id"] = "api"
        snap = make_snapshot(p)
        report = verify_hybrid_alignment(p, snap)
        self.assertEqual(report["alignment_state"], "ALIGNED")
        self.assertFalse(report["parentage_projected_as_mne_edges"])
        self.assertEqual(report["canonical_dependency_edge_count"], 2)

    def test_tree_parentage_is_not_inferred_from_mne_graph(self):
        p = sample()
        snap = make_snapshot(p)
        snap["edges"].append({
            "edge_id": "fake-parentage", "source_vertex_id": "pim:pim_node_ref:ui",
            "target_vertex_id": "pim:pim_node_ref:root", "relation_type": "DEPENDS_ON",
            "directionality": "DIRECTED", "epistemic_status": "VERIFIED",
            "lifecycle": "ACTIVE", "provenance": {
                "source_type": "SYSTEM", "source_ref": None, "actor_ref": None,
                "observed_at": None, "recorded_at": STAMP,
                "method": "FAKE_PARENT_EDGE", "source_hash": None,
            }, "rationale": "Must not be accepted as hierarchy",
            "confidence": None, "confidence_method": None, "assessor_ref": None,
        })
        snap["content_hash"] = _snapshot_hash(snap)
        report = verify_hybrid_alignment(p, snap)
        self.assertEqual(report["alignment_state"], "CONFLICTED")
        self.assertEqual(report["extra_dependency_edges"], ["fake-parentage"])

    def test_external_knowledge_reference_does_not_break_pim_alignment(self):
        p = sample()
        snap = make_snapshot(p)
        snap["vertices"].append({
            "vertex_id": "external:manual-1", "kind": "EXTERNAL_KNOWLEDGE_REF",
            "canonical_ref": "external:manual-1", "title": "External note",
            "description": "Non-canonical source", "epistemic_status": "ASSERTED",
            "lifecycle": "ACTIVE", "provenance": {
                "source_type": "EXTERNAL", "source_ref": "https://example.invalid/note",
                "actor_ref": "tester", "observed_at": None, "recorded_at": STAMP,
                "method": "MANUAL_REFERENCE", "source_hash": None,
            }, "tags": [],
        })
        snap["content_hash"] = _snapshot_hash(snap)
        self.assertEqual(verify_hybrid_alignment(p, snap)["alignment_state"], "ALIGNED")

    def test_duplicate_canonical_reference_is_conflicted(self):
        p = sample()
        snap = make_snapshot(p)
        duplicate = copy.deepcopy(next(v for v in snap["vertices"] if v["canonical_ref"] == "pim_node_ref:api"))
        duplicate["vertex_id"] = "pim:duplicate-api-ref"
        snap["vertices"].append(duplicate)
        snap["content_hash"] = _snapshot_hash(snap)
        report = verify_hybrid_alignment(p, snap)
        self.assertEqual(report["alignment_state"], "CONFLICTED")
        self.assertIn("pim_node_ref:api", report["duplicate_refs"])

    def test_missing_canonical_dependency_is_conflicted(self):
        p = sample()
        snap = make_snapshot(p)
        snap["edges"].pop()
        snap["content_hash"] = _snapshot_hash(snap)
        self.assertEqual(verify_hybrid_alignment(p, snap)["alignment_state"], "CONFLICTED")

    def test_stale_pim_revision_fails_closed(self):
        p = sample()
        snap = make_snapshot(p)
        newer = copy.deepcopy(p)
        newer["revision"] += 1
        self.assertEqual(verify_hybrid_alignment(newer, snap)["alignment_state"], "STALE")

    def test_missing_canonical_reference_is_conflicted(self):
        p = sample()
        snap = make_snapshot(p)
        snap["vertices"] = [v for v in snap["vertices"] if v["canonical_ref"] != "pim_node_ref:ui"]
        snap["edges"] = [e for e in snap["edges"] if e["source_vertex_id"] != "pim:pim_node_ref:ui" and e["target_vertex_id"] != "pim:pim_node_ref:ui"]
        snap["content_hash"] = _snapshot_hash(snap)
        report = verify_hybrid_alignment(p, snap)
        self.assertEqual(report["alignment_state"], "CONFLICTED")
        self.assertIn("pim_node_ref:ui", report["missing_refs"])

    def test_hybrid_cie_keeps_exploratory_candidates_separate(self):
        p = sample()
        p["nodes"].append({"node_id": "docs", "title": "Docs", "status": "PLANNED",
                           "priority": 4, "acceptance_criteria": []})
        snap = add_exploratory(make_snapshot(p), target="pim:pim_node_ref:docs")
        report = analyze_hybrid_change_impact(p, snap, ["root"])
        self.assertEqual(report["canonical_cie"]["affected_nodes"], ["api", "root", "ui"])
        self.assertEqual(report["exploratory_candidate_node_ids"], ["docs"])
        self.assertNotIn("docs", report["canonical_cie"]["affected_nodes"])
        self.assertEqual(report["exploratory_paths"][0]["classification"], "EXPLORATORY_CANDIDATE_NOT_PROVEN_IMPACT")
        self.assertEqual(report["canonical_cie"]["execution_permitted"], False)
        self.assertFalse(report["reconciliation"]["exploratory_candidates_promoted"])

    def test_hybrid_cie_applies_global_exploration_budget(self):
        p = sample()
        p["nodes"].append({"node_id": "docs", "title": "Docs", "status": "PLANNED",
                           "priority": 4, "acceptance_criteria": []})
        snap = add_exploratory(make_snapshot(p), target="pim:pim_node_ref:docs")
        report = analyze_hybrid_change_impact(p, snap, ["root", "api"],
                                               max_expansions=1, max_results=1)
        self.assertLessEqual(report["exploration_budget"]["used_expansions"], 1)
        self.assertLessEqual(report["exploration_budget"]["returned_results"], 1)

    def test_hybrid_cie_requires_aligned_snapshot(self):
        p = sample()
        snap = make_snapshot(p)
        snap["edges"].clear()
        snap["content_hash"] = _snapshot_hash(snap)
        with self.assertRaisesRegex(ValidationError, "requires ALIGNED"):
            analyze_hybrid_change_impact(p, snap, ["root"])

    def test_nonzero_network_revision_requires_complete_event_log(self):
        p = sample()
        snap = make_snapshot(p)
        snap["network_revision"] = 1
        snap["event_head"] = "a" * 64
        snap["content_hash"] = _snapshot_hash(snap)
        with self.assertRaisesRegex(ValidationError, "complete event_log"):
            analyze_hybrid_change_impact(p, snap, ["root"])

    def test_alignment_rejects_noncanonical_vertex_id(self):
        project = sample()
        snapshot = make_snapshot(project)
        evidence = next(vertex for vertex in snapshot["vertices"] if vertex["kind"] == "EVIDENCE_REF")
        evidence["vertex_id"] = "renamed-evidence"
        snapshot["content_hash"] = _snapshot_hash(snapshot)
        result = verify_hybrid_alignment(project, snapshot)
        self.assertEqual(result["alignment_state"], "CONFLICTED")
        self.assertEqual(result["wrong_vertex_ids"], [evidence["canonical_ref"]])

    def test_alignment_returns_invalid_for_non_object_snapshot(self):
        result = verify_hybrid_alignment(sample(), None)
        self.assertEqual(result["alignment_state"], "INVALID")
        self.assertIsNone(result["network_revision"])

    def test_wfe_handoff_does_not_share_mutable_inputs(self):
        project = sample()
        project["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        project["scope"] = {"include": ["api"]}
        constraints = [{"id": "c1", "class": "C1", "statement": "Keep data",
                        "evidence": [{"ref": "ev1"}]}]
        original_project = copy.deepcopy(project)
        original_constraints = copy.deepcopy(constraints)
        packet = build_wfe_handoff(
            project, make_snapshot(project), request_id="req-1",
            focus_node_ids=["api"], trigger="review", constraints=constraints,
        )
        packet["dependency_refs"][0]["type"] = "IMPACTS"
        packet["scope"]["include"].clear()
        packet["constraints"][0]["evidence"][0]["ref"] = "modified"
        self.assertEqual(project, original_project)
        self.assertEqual(constraints, original_constraints)

    def test_wfe_handoff_is_revision_bound_and_read_only(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        snap = add_exploratory(make_snapshot(p))
        packet = build_wfe_handoff(
            p, snap, request_id="req-1", focus_node_ids=["api"],
            trigger="blocked integration test",
            constraints=[{
                "id": "constraint-1", "class": "C6",
                "statement": "API behavior assumption is uncertain",
                "evidence": [{"ref": "ev1"}],
                "next_discriminating_test": "Run the contract test",
                "mne_vertex_id": None,
            }],
        )
        self.assertEqual(packet["project_revision"], p["revision"])
        self.assertEqual(packet["mne_context"]["alignment_state"], "ALIGNED")
        self.assertEqual(packet["focus_tree_paths"]["api"], ["api"])
        self.assertFalse(packet["authority"]["authorization_verified"])
        self.assertFalse(packet["authority"]["execution_permitted"])
        self.assertEqual(packet["constraints"][0]["class"], "C6")
        self.assertEqual(packet["pne_navigation"]["status"], "RECOMMENDATION")
        self.assertEqual(packet["pne_navigation"]["action"]["node_id"], "api")

    def test_wfe_handoff_does_not_invent_missing_forbidden_tradeoffs(self):
        p = sample()
        snap = make_snapshot(p)
        with self.assertRaisesRegex(ValidationError, "forbidden_tradeoffs"):
            build_wfe_handoff(
                p, snap, request_id="req-2", focus_node_ids=["api"],
                trigger="owner request",
                constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                              "evidence": [{"ref": "ev1"}]}],
            )

    def test_wfe_handoff_rejects_non_string_success_criteria(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        p["goal_contract"]["success_criteria"] = [None]
        with self.assertRaisesRegex(ValidationError, "success_criteria"):
            build_wfe_handoff(
                p, make_snapshot(p), request_id="req-bad-goal", focus_node_ids=["api"],
                trigger="owner request",
                constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                              "evidence": [{"ref": "ev1"}]}],
            )

    def test_wfe_handoff_rejects_unknown_focus_node(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        with self.assertRaisesRegex(ValidationError, "unknown focus_node_ids"):
            build_wfe_handoff(
                p, make_snapshot(p), request_id="req-3", focus_node_ids=["missing"],
                trigger="owner request",
                constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                              "evidence": [{"ref": "ev1"}]}],
            )

    def test_wfe_handoff_rejects_constraint_vertex_kind_mismatch(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        snap = make_snapshot(p)
        with self.assertRaisesRegex(ValidationError, "MNE CONSTRAINT"):
            build_wfe_handoff(
                p, snap, request_id="req-4", focus_node_ids=["api"],
                trigger="owner request",
                constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                              "evidence": [{"ref": "ev1"}], "mne_vertex_id": "pim:pim_node_ref:api"}],
            )

    def test_wfe_handoff_rejects_c6_without_discriminating_test(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        with self.assertRaisesRegex(ValidationError, "C6"):
            build_wfe_handoff(
                p, make_snapshot(p), request_id="req-5", focus_node_ids=["api"],
                trigger="owner request",
                constraints=[{"id": "c", "class": "C6", "statement": "unknown assumption",
                              "evidence": [{"ref": "ev1"}]}],
            )

    def test_source_project_and_snapshot_are_not_mutated(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        snap = add_exploratory(make_snapshot(p))
        p_before, snap_before = copy.deepcopy(p), copy.deepcopy(snap)
        build_wfe_handoff(
            p, snap, request_id="req-6", focus_node_ids=["api"],
            trigger="owner request",
            constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                          "evidence": [{"ref": "ev1"}]}],
        )
        self.assertEqual(p, p_before)
        self.assertEqual(snap, snap_before)


    def test_cross_project_snapshot_is_stale_and_cannot_feed_cie(self):
        p = sample()
        snap = make_snapshot(p)
        foreign_project = copy.deepcopy(p)
        foreign_project["project_id"] = "another-project"
        report = verify_hybrid_alignment(foreign_project, snap)
        self.assertEqual(report["alignment_state"], "STALE")
        with self.assertRaisesRegex(ValidationError, "requires ALIGNED"):
            analyze_hybrid_change_impact(foreign_project, snap, ["root"])

    def test_snapshot_content_tampering_is_invalid(self):
        p = sample()
        snap = make_snapshot(p)
        snap["created_at"] = "2026-11-29T15:00:00Z"
        report = verify_hybrid_alignment(p, snap)
        self.assertEqual(report["alignment_state"], "INVALID")
        self.assertEqual(report["reason"], "SNAPSHOT_CONTENT_HASH_MISMATCH")


    def test_wfe_handoff_rejects_unresolved_constraint_evidence(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        with self.assertRaisesRegex(ValidationError, "must resolve"):
            build_wfe_handoff(
                p, make_snapshot(p), request_id="req-unresolved-evidence",
                focus_node_ids=["api"], trigger="owner request",
                constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                              "evidence": [{"ref": "made-up-evidence"}]}],
            )

    def test_wfe_handoff_accepts_explicit_external_knowledge_evidence(self):
        p = sample()
        p["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        snap = make_snapshot(p)
        snap["vertices"].append({
            "vertex_id": "external:policy-note-1", "kind": "EXTERNAL_KNOWLEDGE_REF",
            "canonical_ref": "external:policy-note-1", "title": "Policy note",
            "description": "External source reference", "epistemic_status": "ASSERTED",
            "lifecycle": "ACTIVE", "provenance": {
                "source_type": "EXTERNAL", "source_ref": "https://example.invalid/policy",
                "actor_ref": "tester", "observed_at": None, "recorded_at": STAMP,
                "method": "TEST_REFERENCE", "source_hash": None,
            }, "tags": [],
        })
        snap["content_hash"] = _snapshot_hash(snap)
        packet = build_wfe_handoff(
            p, snap, request_id="req-external-evidence", focus_node_ids=["api"],
            trigger="owner request",
            constraints=[{"id": "c", "class": "C1", "statement": "hard boundary",
                          "evidence": [{"ref": "external:policy-note-1"}]}],
        )
        self.assertEqual(packet["constraints"][0]["evidence"][0]["ref"], "external:policy-note-1")


if __name__ == "__main__":
    unittest.main()
