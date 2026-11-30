"""Strict schema and semantic validation for MNE snapshot contracts.

This module validates data only. It never mutates the canonical PIM, authorizes
proposals, changes dependencies, or dispatches work.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


class MNEValidationError(ValueError):
    """Raised when an MNE snapshot violates its versioned contract."""


REFERENCE_KINDS = frozenset({
    "PIM_NODE_REF", "EVIDENCE_REF", "DECISION_REF", "INTERFACE_REF",
    "EXTERNAL_KNOWLEDGE_REF",
})

RELATION_REGISTRY: dict[str, dict[str, Any]] = {
    "ASSOCIATED_WITH": {
        "directionality": "UNDIRECTED",
        "source": frozenset({"PIM_NODE_REF", "EVIDENCE_REF", "DECISION_REF", "INTERFACE_REF", "HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "CONSTRAINT", "QUESTION", "EXTERNAL_KNOWLEDGE_REF", "SOLUTION_CANDIDATE"}),
        "target": frozenset({"PIM_NODE_REF", "EVIDENCE_REF", "DECISION_REF", "INTERFACE_REF", "HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "CONSTRAINT", "QUESTION", "EXTERNAL_KNOWLEDGE_REF", "SOLUTION_CANDIDATE"}),
    },
    "SHARES_CONSTRAINT": {
        "directionality": "UNDIRECTED",
        "source": frozenset({"PIM_NODE_REF", "INTERFACE_REF", "HYPOTHESIS", "ASSUMPTION", "OBSERVATION", "CONSTRAINT"}),
        "target": frozenset({"PIM_NODE_REF", "INTERFACE_REF", "HYPOTHESIS", "ASSUMPTION", "OBSERVATION", "CONSTRAINT"}),
        "requires_constraint_endpoint": True,
    },
    "HYPOTHESIZES_CAUSE": {
        "directionality": "DIRECTED",
        "source": frozenset({"HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "CONSTRAINT"}),
        "target": frozenset({"PIM_NODE_REF", "HYPOTHESIS", "OBSERVATION"}),
    },
    "SUPPORTS": {
        "directionality": "DIRECTED",
        "source": frozenset({"EVIDENCE_REF", "OBSERVATION", "EXTERNAL_KNOWLEDGE_REF"}),
        "target": frozenset({"HYPOTHESIS", "ASSUMPTION", "QUESTION", "SOLUTION_CANDIDATE", "PIM_NODE_REF"}),
    },
    "CONTRADICTS": {
        "directionality": "DIRECTED",
        "source": frozenset({"EVIDENCE_REF", "OBSERVATION", "EXTERNAL_KNOWLEDGE_REF"}),
        "target": frozenset({"HYPOTHESIS", "ASSUMPTION", "QUESTION", "SOLUTION_CANDIDATE", "PIM_NODE_REF"}),
    },
    "DERIVED_FROM": {
        "directionality": "DIRECTED",
        "source": frozenset({"HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "QUESTION", "SOLUTION_CANDIDATE", "EXTERNAL_KNOWLEDGE_REF", "EVIDENCE_REF", "DECISION_REF", "INTERFACE_REF", "PIM_NODE_REF", "CONSTRAINT"}),
        "target": frozenset({"HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "QUESTION", "SOLUTION_CANDIDATE", "EXTERNAL_KNOWLEDGE_REF", "EVIDENCE_REF", "DECISION_REF", "INTERFACE_REF", "PIM_NODE_REF", "CONSTRAINT"}),
    },
    "CANDIDATE_SOLUTION_FOR": {
        "directionality": "DIRECTED",
        "source": frozenset({"SOLUTION_CANDIDATE"}),
        "target": frozenset({"QUESTION", "PIM_NODE_REF", "CONSTRAINT"}),
    },
    "AFFECTS": {
        "directionality": "DIRECTED",
        "source": frozenset({"SOLUTION_CANDIDATE", "HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "PIM_NODE_REF", "DECISION_REF"}),
        "target": frozenset({"PIM_NODE_REF", "INTERFACE_REF", "CONSTRAINT"}),
    },
    "IMPLEMENTS": {
        "directionality": "DIRECTED",
        "source": frozenset({"PIM_NODE_REF"}),
        "target": frozenset({"DECISION_REF"}),
    },
    "DEPENDS_ON": {
        "directionality": "DIRECTED",
        "source": frozenset({"PIM_NODE_REF"}),
        "target": frozenset({"PIM_NODE_REF"}),
    },
}


def load_mne_schema() -> dict[str, Any]:
    """Load the repository's checked-in MNE v1.0.0 JSON Schema."""
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / "mne-snapshot.schema.json"
    try:
        return json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MNEValidationError(f"cannot load MNE schema: {exc}") from exc


def _fail(message: str) -> None:
    raise MNEValidationError(message)


def _check_unique_ids(records: Iterable[dict[str, Any]], field: str, seen: set[str]) -> None:
    for record in records:
        ident = record[field]
        if ident in seen:
            _fail(f"duplicate MNE record ID: {ident}")
        seen.add(ident)


def _check_derived_from_cycles(edges: list[dict[str, Any]]) -> None:
    graph: dict[str, list[str]] = defaultdict(list)
    for edge in edges:
        if edge["relation_type"] == "DERIVED_FROM" and edge["lifecycle"] not in {"REJECTED", "SUPERSEDED", "EXPIRED", "QUARANTINED"}:
            graph[edge["source_vertex_id"]].append(edge["target_vertex_id"])
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(vertex_id: str) -> None:
        if vertex_id in visiting:
            _fail("DERIVED_FROM provenance cycle detected")
        if vertex_id in visited:
            return
        visiting.add(vertex_id)
        for target in sorted(graph.get(vertex_id, [])):
            visit(target)
        visiting.remove(vertex_id)
        visited.add(vertex_id)

    for vertex_id in sorted(graph):
        visit(vertex_id)


def validate_mne_snapshot(snapshot: dict[str, Any], *, known_pim_refs: set[str] | None = None) -> None:
    """Validate schema and semantic invariants without mutating project state.

    If known_pim_refs is supplied, canonical references must resolve in the
    exact PIM revision represented by the snapshot.
    """
    if not isinstance(snapshot, dict):
        _fail("snapshot must be an object")
    schema = load_mne_schema()
    try:
        Draft202012Validator.check_schema(schema)
        errors = sorted(
            Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(snapshot),
            key=lambda error: (list(map(str, error.absolute_path)), error.message),
        )
    except Exception as exc:
        raise MNEValidationError(f"schema validation could not run: {exc}") from exc
    if errors:
        first = errors[0]
        location = ".".join(map(str, first.absolute_path)) or "$"
        _fail(f"schema violation at {location}: {first.message}")

    vertex_by_id: dict[str, dict[str, Any]] = {}
    all_ids: set[str] = set()
    _check_unique_ids(snapshot["vertices"], "vertex_id", all_ids)
    for vertex in snapshot["vertices"]:
        vertex_id, kind = vertex["vertex_id"], vertex["kind"]
        vertex_by_id[vertex_id] = vertex
        canonical_ref = vertex.get("canonical_ref")
        if kind in REFERENCE_KINDS:
            if not isinstance(canonical_ref, str) or not canonical_ref.strip():
                _fail(f"{kind} vertex {vertex_id} requires canonical_ref")
            if known_pim_refs is not None and canonical_ref not in known_pim_refs:
                _fail(f"unresolved canonical_ref on vertex {vertex_id}: {canonical_ref}")
        elif canonical_ref is not None:
            _fail(f"non-reference vertex {vertex_id} must not carry canonical_ref")
        if vertex.get("confidence") is not None and not all(
            isinstance(vertex.get(field), str) and vertex[field].strip()
            for field in ("confidence_method", "assessor_ref")
        ):
            _fail(f"confidence on vertex {vertex_id} requires method and assessor_ref")

    _check_unique_ids(snapshot["edges"], "edge_id", all_ids)
    for edge in snapshot["edges"]:
        edge_id = edge["edge_id"]
        source_id, target_id = edge["source_vertex_id"], edge["target_vertex_id"]
        if source_id not in vertex_by_id or target_id not in vertex_by_id:
            _fail(f"edge {edge_id} has an unresolved vertex endpoint")
        if source_id == target_id:
            _fail(f"self-referential edge is not permitted: {edge_id}")
        relation = edge["relation_type"]
        rule = RELATION_REGISTRY[relation]
        if edge["directionality"] != rule["directionality"]:
            _fail(f"invalid directionality for {relation} edge {edge_id}")
        source_kind = vertex_by_id[source_id]["kind"]
        target_kind = vertex_by_id[target_id]["kind"]
        if source_kind not in rule["source"] or target_kind not in rule["target"]:
            _fail(f"invalid endpoint kinds for {relation} edge {edge_id}: {source_kind} -> {target_kind}")
        if rule.get("requires_constraint_endpoint") and source_kind != "CONSTRAINT" and target_kind != "CONSTRAINT":
            _fail(f"SHARES_CONSTRAINT edge {edge_id} must include a CONSTRAINT endpoint")
        if edge.get("confidence") is not None and not all(
            isinstance(edge.get(field), str) and edge[field].strip()
            for field in ("confidence_method", "assessor_ref")
        ):
            _fail(f"confidence on edge {edge_id} requires method and assessor_ref")

    _check_unique_ids(snapshot["proposals"], "proposal_id", all_ids)
    for proposal in snapshot["proposals"]:
        refs = (proposal["target_refs"] + proposal["origin_refs"]
                + proposal.get("support_refs", []) + proposal.get("contradiction_refs", [])
                + proposal.get("goal_refs", []) + proposal.get("constraint_refs", []))
        for field in ("target_refs", "origin_refs", "support_refs", "contradiction_refs", "goal_refs", "constraint_refs"):
            values = proposal.get(field, [])
            if len(values) != len(set(values)):
                _fail(f"proposal {proposal['proposal_id']} contains duplicate {field}")
        unknown = sorted(set(refs) - set(vertex_by_id))
        if unknown:
            _fail(f"proposal {proposal['proposal_id']} has unresolved refs: {', '.join(unknown)}")
        for field in ("goal_refs",):
            for ref in proposal.get(field, []):
                if vertex_by_id[ref]["kind"] != "PIM_NODE_REF":
                    _fail(f"proposal {proposal['proposal_id']} {field} must reference PIM_NODE_REF")
        for ref in proposal.get("constraint_refs", []):
            if vertex_by_id[ref]["kind"] not in {"CONSTRAINT", "PIM_NODE_REF"}:
                _fail(f"proposal {proposal['proposal_id']} constraint_refs must reference CONSTRAINT or PIM_NODE_REF")
        for field in ("support_refs", "contradiction_refs"):
            for ref in proposal.get(field, []):
                if vertex_by_id[ref]["kind"] not in {"EVIDENCE_REF", "OBSERVATION", "EXTERNAL_KNOWLEDGE_REF"}:
                    _fail(f"proposal {proposal['proposal_id']} {field} must reference evidence/observation/knowledge vertices")
        assessment_ref = proposal.get("boundary_assessment_ref")
        if assessment_ref is not None:
            if assessment_ref not in vertex_by_id or vertex_by_id[assessment_ref]["kind"] != "DECISION_REF":
                _fail(f"proposal {proposal['proposal_id']} boundary_assessment_ref must reference DECISION_REF")
        decision_ref = proposal.get("decision_ref")
        if decision_ref is not None:
            if decision_ref not in vertex_by_id or vertex_by_id[decision_ref]["kind"] != "DECISION_REF":
                _fail(f"proposal {proposal['proposal_id']} decision_ref must reference DECISION_REF")

    for conflict in snapshot["conflicts"]:
        unknown = sorted(set(conflict["record_refs"]) - all_ids)
        if unknown:
            _fail(f"conflict {conflict['conflict_id']} has unresolved refs: {', '.join(unknown)}")
    _check_derived_from_cycles(snapshot["edges"])
