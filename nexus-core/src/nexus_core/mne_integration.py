"""Read-only integration adapters for the hybrid Tree + Mycelial architecture.

The canonical PIM owns project truth. The Tree owns hierarchy; MNE owns
exploratory typed relationships. CIE's canonical impact set remains separate
from exploratory candidate paths. WFE receives a revision-bound context packet
and remains a proposal-only specialist.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from copy import deepcopy
from typing import Any

from .engine import ValidationError, analyze_change_impact, next_action, validate_project_map
from .mne_contract import REFERENCE_KINDS, validate_mne_snapshot
from .mne_domain import _snapshot_hash, _validate_event_log, traverse_mne
from .mne_projection import canonical_pim_hash
from .tree import build_project_tree, get_node_path

_EXPLORATORY_IMPACT_RELATIONS = (
    "AFFECTS", "ASSOCIATED_WITH", "CANDIDATE_SOLUTION_FOR",
    "CONTRADICTS", "HYPOTHESIZES_CAUSE", "SHARES_CONSTRAINT", "SUPPORTS",
)
_WFE_STRATEGY_CLASSES = {f"C{i}" for i in range(1, 8)}


def _reference_vertex_id(kind: str, canonical_id: str) -> str:
    return f"pim:{kind.lower()}:{canonical_id}"


def _expected_reference_kinds(project: Mapping[str, Any]) -> dict[str, str]:
    expected: dict[str, str] = {}
    for item in project["nodes"]:
        expected[f"pim_node_ref:{item['node_id']}"] = "PIM_NODE_REF"
    for item in project["evidence"]:
        expected[f"evidence_ref:{item['evidence_id']}"] = "EVIDENCE_REF"
    for item in project["decisions"]:
        expected[f"decision_ref:{item['decision_id']}"] = "DECISION_REF"
    for item in project.get("interface_contracts", []):
        expected[f"interface_ref:{item['interface_id']}"] = "INTERFACE_REF"
    return expected


def _expected_dependency_edges(project: Mapping[str, Any]) -> dict[str, tuple[str, str, str]]:
    expected: dict[str, tuple[str, str, str]] = {}
    nodes = {item["node_id"] for item in project["nodes"]}
    for edge in project["dependencies"]:
        if edge["type"] not in {"BLOCKS", "REQUIRES"}:
            continue
        if edge["from_node"] not in nodes or edge["to_node"] not in nodes:
            raise ValidationError(f"canonical dependency {edge['edge_id']} has unresolved node")
        expected[f"pim:dependency:{edge['edge_id']}"] = (
            _reference_vertex_id("PIM_NODE_REF", edge["from_node"]),
            _reference_vertex_id("PIM_NODE_REF", edge["to_node"]),
            f"READ_ONLY_CANONICAL_DEPENDENCY_PROJECTION:{edge['type']}",
        )
    return expected


def _verify_event_log(snapshot: Mapping[str, Any], event_log: Iterable[dict[str, Any]] | None) -> None:
    revision = snapshot["network_revision"]
    if revision and event_log is None:
        raise ValidationError("non-zero MNE network_revision requires its complete event_log")
    log = [] if event_log is None else list(event_log)
    _validate_event_log(log, dict(snapshot))


def verify_hybrid_alignment(
    project: dict[str, Any],
    snapshot: dict[str, Any],
    *,
    event_log: Iterable[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify same-revision PIM binding, reference coverage and dependency parity.

    Parentage is read exclusively from PIM nodes.parent_id. It is never inferred
    from MNE edges. Only canonical BLOCKS/REQUIRES dependencies may appear as
    DEPENDS_ON edges in the MNE projection.
    """
    validate_project_map(project)
    try:
        validate_mne_snapshot(snapshot)
        _verify_event_log(snapshot, event_log)
    except (ValueError, TypeError, KeyError) as exc:
        return {
            "alignment_state": "INVALID", "binding_match": False,
            "reason": str(exc), "pim_revision": project["revision"],
            "network_revision": snapshot.get("network_revision") if isinstance(snapshot, dict) else None,
        }

    # Verify the snapshot hash and PIM binding locally. External knowledge
    # vertices are valid MNE records, but are not canonical PIM references.
    if snapshot.get("content_hash") != _snapshot_hash(snapshot):
        return {
            "alignment_state": "INVALID", "binding_match": False,
            "reason": "SNAPSHOT_CONTENT_HASH_MISMATCH",
            "pim_revision": project["revision"],
            "network_revision": snapshot.get("network_revision"),
        }
    current_hash = canonical_pim_hash(project)
    if (snapshot.get("project_id") != project["project_id"]
            or snapshot.get("pim_revision") != project["revision"]
            or snapshot.get("pim_content_hash") != current_hash):
        return {
            "alignment_state": "STALE", "binding_match": False,
            "reason": "PIM_REVISION_OR_CONTENT_HASH_MISMATCH",
            "pim_revision": project["revision"],
            "network_revision": snapshot.get("network_revision"),
        }

    expected_refs = _expected_reference_kinds(project)
    canonical_vertices = [
        vertex for vertex in snapshot["vertices"]
        if vertex["kind"] in REFERENCE_KINDS
        and vertex["kind"] != "EXTERNAL_KNOWLEDGE_REF"
    ]
    actual_counts = Counter(vertex["canonical_ref"] for vertex in canonical_vertices)
    actual_refs = {vertex["canonical_ref"]: vertex["kind"] for vertex in canonical_vertices}
    missing_refs = sorted(set(expected_refs) - set(actual_refs))
    extra_refs = sorted(set(actual_refs) - set(expected_refs))
    duplicate_refs = sorted(ref for ref, count in actual_counts.items() if count != 1)
    wrong_kinds = sorted(
        ref for ref in set(expected_refs) & set(actual_refs)
        if expected_refs[ref] != actual_refs[ref]
    )
    wrong_vertex_ids = sorted(
        vertex["canonical_ref"] for vertex in canonical_vertices
        if vertex["canonical_ref"] in expected_refs
        and vertex["vertex_id"] != f'pim:{vertex["canonical_ref"]}'
    )
    if missing_refs or extra_refs or duplicate_refs or wrong_kinds or wrong_vertex_ids:
        return {
            "alignment_state": "CONFLICTED", "binding_match": True,
            "reason": "CANONICAL_REFERENCE_COVERAGE_MISMATCH",
            "missing_refs": missing_refs, "extra_refs": extra_refs,
            "wrong_kinds": wrong_kinds, "duplicate_refs": duplicate_refs,
            "wrong_vertex_ids": wrong_vertex_ids,
            "pim_revision": project["revision"],
            "network_revision": snapshot["network_revision"],
        }

    expected_edges = _expected_dependency_edges(project)
    actual_edges = {
        edge["edge_id"]: (
            edge["source_vertex_id"], edge["target_vertex_id"],
            edge["provenance"].get("method"),
        )
        for edge in snapshot["edges"]
        if edge["relation_type"] == "DEPENDS_ON"
    }
    missing_edges = sorted(set(expected_edges) - set(actual_edges))
    extra_edges = sorted(set(actual_edges) - set(expected_edges))
    changed_edges = sorted(
        edge_id for edge_id in set(expected_edges) & set(actual_edges)
        if expected_edges[edge_id] != actual_edges[edge_id]
    )
    if missing_edges or extra_edges or changed_edges:
        return {
            "alignment_state": "CONFLICTED", "binding_match": True,
            "reason": "CANONICAL_DEPENDENCY_PARITY_MISMATCH",
            "missing_dependency_edges": missing_edges,
            "extra_dependency_edges": extra_edges,
            "changed_dependency_edges": changed_edges,
            "pim_revision": project["revision"],
            "network_revision": snapshot["network_revision"],
        }

    # Parentage is verified against the canonical tree, never projected into MNE.
    tree = build_project_tree(project)
    parentage = {
        node["node_id"]: node.get("parent_id")
        for node in project["nodes"]
    }
    return {
        "alignment_state": "ALIGNED", "binding_match": True,
        "reason": "PIM_TREE_AND_CANONICAL_DEPENDENCIES_RECONCILED",
        "project_id": project["project_id"],
        "pim_revision": project["revision"],
        "pim_content_hash": canonical_pim_hash(project),
        "network_id": snapshot["network_id"],
        "network_revision": snapshot["network_revision"],
        "tree_node_count": tree["summary"]["node_count"],
        "tree_root_count": tree["summary"]["root_count"],
        "parentage_source": "CANONICAL_PIM_NODE_PARENT_ID",
        "parentage_projected_as_mne_edges": False,
        "canonical_dependency_edge_count": len(expected_edges),
        "mne_dependency_edge_count": len(actual_edges),
        "authority": {
            "read_only": True, "pim_mutation_permitted": False,
            "dependency_promotion_permitted": False,
            "proposal_approval_permitted": False,
            "dispatch_permitted": False, "execution_permitted": False,
        },
    }


def analyze_hybrid_change_impact(
    project: dict[str, Any],
    snapshot: dict[str, Any],
    changed_node_ids: list[str],
    *,
    changed_interface_ids: list[str] | None = None,
    event_log: Iterable[dict[str, Any]] | None = None,
    max_depth: int = 4,
    max_expansions: int = 250,
    max_results: int = 100,
) -> dict[str, Any]:
    """Combine CIE's proven canonical impact with separate MNE candidate paths.

    Exploratory MNE relationships never enlarge CIE.affected_nodes or become
    canonical dependencies. They are returned in a separately labelled list.
    """
    alignment = verify_hybrid_alignment(project, snapshot, event_log=event_log)
    if alignment["alignment_state"] != "ALIGNED":
        raise ValidationError(
            f"hybrid impact analysis requires ALIGNED inputs; got {alignment['alignment_state']}: "
            f"{alignment['reason']}"
        )
    canonical = analyze_change_impact(
        project, changed_node_ids, changed_interface_ids=changed_interface_ids,
    )
    node_ids = {item["node_id"] for item in project["nodes"]}
    seeds = set(changed_node_ids)
    contracts = {
        item["interface_id"]: item
        for item in project.get("interface_contracts", [])
    }
    for interface_id in changed_interface_ids or []:
        contract = contracts[interface_id]
        if contract.get("status", "ACTIVE") == "ACTIVE":
            seeds.add(contract["provider_node_id"])
    paths: dict[tuple[str, ...], dict[str, Any]] = {}
    candidate_nodes: set[str] = set()
    total_expansions = 0
    total_results = 0
    vertex_map = {vertex["vertex_id"]: vertex for vertex in snapshot["vertices"]}
    for node_id in sorted(seeds):
        remaining_expansions = max_expansions - total_expansions
        remaining_results = max_results - total_results
        if remaining_expansions <= 0 or remaining_results <= 0:
            break
        start_vertex = _reference_vertex_id("PIM_NODE_REF", node_id)
        result = traverse_mne(
            snapshot, start_vertex_id=start_vertex,
            relation_types=_EXPLORATORY_IMPACT_RELATIONS, direction="BOTH",
            max_depth=max_depth, max_expansions=remaining_expansions,
            max_results=remaining_results,
            include_lifecycles=("ACTIVE", "UNDER_REVIEW", "ACCEPTED"),
        )
        total_expansions += result["expansions"]
        total_results += len(result["results"])
        for item in result["results"]:
            if item["kind"] == "PIM_NODE_REF":
                vertex = vertex_map[item["vertex_id"]]
                canonical_ref = vertex.get("canonical_ref", "")
                prefix = "pim_node_ref:"
                if canonical_ref.startswith(prefix):
                    candidate_id = canonical_ref[len(prefix):]
                    if candidate_id in node_ids and candidate_id not in seeds:
                        candidate_nodes.add(candidate_id)
            key = (node_id, *item["edge_path"])
            paths[key] = {
                "start_node_id": node_id, **item,
                "classification": "EXPLORATORY_CANDIDATE_NOT_PROVEN_IMPACT",
            }
    return {
        "alignment": alignment,
        "canonical_cie": canonical,
        "exploratory_candidate_node_ids": sorted(candidate_nodes),
        "exploratory_paths": [paths[key] for key in sorted(paths)],
        "exploration_budget": {"max_expansions": max_expansions, "used_expansions": total_expansions, "max_results": max_results, "returned_results": total_results},
        "reconciliation": {
            "canonical_affected_nodes": canonical["affected_nodes"],
            "exploratory_candidates_promoted": False,
            "exploratory_paths_change_dependency_graph": False,
        },
        "authority": {
            "read_only": True, "pim_mutation_permitted": False,
            "dependency_promotion_permitted": False,
            "dispatch_permitted": False, "execution_permitted": False,
        },
    }


def build_wfe_handoff(
    project: dict[str, Any],
    snapshot: dict[str, Any],
    *,
    request_id: str,
    focus_node_ids: list[str],
    trigger: str,
    constraints: list[dict[str, Any]],
    event_log: Iterable[dict[str, Any]] | None = None,
    max_depth: int = 3,
    max_expansions: int = 150,
    max_results: int = 60,
) -> dict[str, Any]:
    """Build a revision-bound PNE→WFE read-only context packet.

    Goal invariants and forbidden trade-offs must be explicit in the canonical
    goal contract; this adapter never invents them. Constraint classes C1-C7
    are supplied explicitly because an MNE CONSTRAINT vertex alone does not
    establish its WFE class.
    """
    validate_project_map(project)
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValidationError("request_id is required")
    if not isinstance(trigger, str) or not trigger.strip():
        raise ValidationError("trigger is required")
    if not isinstance(focus_node_ids, list) or not focus_node_ids:
        raise ValidationError("focus_node_ids must be a non-empty list")
    if len(focus_node_ids) != len(set(focus_node_ids)):
        raise ValidationError("focus_node_ids must be unique")
    node_map = {item["node_id"]: item for item in project["nodes"]}
    unknown = sorted(set(focus_node_ids) - set(node_map))
    if unknown:
        raise ValidationError(f"unknown focus_node_ids: {unknown}")
    alignment = verify_hybrid_alignment(project, snapshot, event_log=event_log)
    if alignment["alignment_state"] != "ALIGNED":
        raise ValidationError(
            f"WFE handoff requires ALIGNED inputs; got {alignment['alignment_state']}: {alignment['reason']}"
        )
    goal = project["goal_contract"]
    invariants = goal.get("goal_invariants", goal.get("invariants"))
    forbidden = goal.get("forbidden_tradeoffs")
    if not isinstance(invariants, list) or not invariants or any(not isinstance(x, str) or not x.strip() for x in invariants):
        raise ValidationError("canonical goal_contract requires explicit non-empty invariants/goal_invariants")
    if not isinstance(forbidden, list) or not forbidden or any(not isinstance(x, str) or not x.strip() for x in forbidden):
        raise ValidationError("canonical goal_contract requires explicit non-empty forbidden_tradeoffs")
    if (not isinstance(goal.get("success_criteria"), list) or not goal["success_criteria"]
            or any(not isinstance(item, str) or not item.strip() for item in goal["success_criteria"])):
        raise ValidationError("canonical goal_contract.success_criteria must be a non-empty list of strings")
    scope = project.get("scope", {})
    if not isinstance(scope, Mapping):
        raise ValidationError("canonical project scope must be an object when supplied")

    if not isinstance(constraints, list) or not constraints:
        raise ValidationError("WFE handoff requires an explicit non-empty constraint register")
    constraint_ids: set[str] = set()
    vertex_map = {item["vertex_id"]: item for item in snapshot["vertices"]}
    valid_constraint_evidence_refs: set[str] = set()
    for item in project["evidence"]:
        evidence_id = item["evidence_id"]
        valid_constraint_evidence_refs.update({evidence_id, f"evidence_ref:{evidence_id}"})
    for vertex in snapshot["vertices"]:
        if vertex["kind"] in {"EVIDENCE_REF", "EXTERNAL_KNOWLEDGE_REF"}:
            valid_constraint_evidence_refs.add(vertex["vertex_id"])
            canonical_ref = vertex.get("canonical_ref")
            if isinstance(canonical_ref, str) and canonical_ref.strip():
                valid_constraint_evidence_refs.add(canonical_ref)
    normalized_constraints = []
    for index, constraint in enumerate(constraints):
        if not isinstance(constraint, dict):
            raise ValidationError(f"constraints[{index}] must be an object")
        cid, cls, statement = constraint.get("id"), constraint.get("class"), constraint.get("statement")
        if not isinstance(cid, str) or not cid.strip() or cid in constraint_ids:
            raise ValidationError(f"constraints[{index}].id must be unique and non-empty")
        if cls not in _WFE_STRATEGY_CLASSES:
            raise ValidationError(f"constraints[{index}].class must be C1-C7")
        if not isinstance(statement, str) or not statement.strip():
            raise ValidationError(f"constraints[{index}].statement is required")
        evidence = constraint.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValidationError(f"constraints[{index}].evidence must contain stable references")
        seen_evidence_refs: set[str] = set()
        for evidence_index, evidence_item in enumerate(evidence):
            if not isinstance(evidence_item, dict):
                raise ValidationError(f"constraints[{index}].evidence[{evidence_index}] must be an object")
            evidence_ref = next((
                evidence_item[field] for field in ("ref", "id")
                if isinstance(evidence_item.get(field), str) and evidence_item[field].strip()
            ), None)
            if evidence_ref is None or evidence_ref not in valid_constraint_evidence_refs:
                raise ValidationError(
                    f"constraints[{index}].evidence[{evidence_index}] must resolve to "
                    "canonical PIM evidence or an MNE evidence/external-knowledge reference"
                )
            if evidence_ref in seen_evidence_refs:
                raise ValidationError(f"constraints[{index}].evidence contains duplicate reference: {evidence_ref}")
            seen_evidence_refs.add(evidence_ref)
        mne_vertex_id = constraint.get("mne_vertex_id")
        if mne_vertex_id is not None:
            vertex = vertex_map.get(mne_vertex_id)
            if not vertex or vertex["kind"] != "CONSTRAINT":
                raise ValidationError(f"constraints[{index}].mne_vertex_id must resolve to MNE CONSTRAINT")
        if cls == "C6" and not (
            isinstance(constraint.get("next_discriminating_test"), str)
            and constraint["next_discriminating_test"].strip()
        ):
            raise ValidationError(f"constraints[{index}] is C6 and requires next_discriminating_test")
        constraint_ids.add(cid)
        normalized_constraints.append({
            key: constraint[key] for key in (
                "id", "class", "statement", "evidence", "next_discriminating_test",
            ) if key in constraint
        })

    neighborhoods = {}
    for node_id in sorted(focus_node_ids):
        neighborhoods[node_id] = traverse_mne(
            snapshot, start_vertex_id=_reference_vertex_id("PIM_NODE_REF", node_id),
            relation_types=_EXPLORATORY_IMPACT_RELATIONS, direction="BOTH",
            max_depth=max_depth, max_expansions=max_expansions,
            max_results=max_results,
            include_lifecycles=("ACTIVE", "UNDER_REVIEW", "ACCEPTED"),
        )
    relevant_dependencies = [
        edge for edge in project["dependencies"]
        if edge["from_node"] in set(focus_node_ids) or edge["to_node"] in set(focus_node_ids)
    ]
    evidence_refs = [
        {
            "evidence_id": item["evidence_id"], "source": item["source"],
            "status": item.get("status", "UNKNOWN"),
            "subject_node_ids": list(item.get("subject_node_ids", [])),
            "interface_refs": list(item.get("interface_refs", [])),
        }
        for item in sorted(project["evidence"], key=lambda x: x["evidence_id"])
    ]
    active_nodes = [
        {"node_id": item["node_id"], "status": item["status"], "title": item.get("title", item["node_id"])}
        for item in sorted(project["nodes"], key=lambda x: x["node_id"])
        if item["status"] in {"ACTIVE", "READY", "BLOCKED"}
    ]
    return {
        "request_id": request_id,
        "protocol_version": "1.0",
        "project_id": project["project_id"],
        "project_revision": project["revision"],
        "project_hash": canonical_pim_hash(project),
        "goal_contract": {
            "approved_goal": goal["approved_goal"],
            "success_criteria": list(goal["success_criteria"]),
            "goal_invariants": list(invariants),
            "forbidden_tradeoffs": list(forbidden),
        },
        "scope": deepcopy(dict(scope)),
        "pne_navigation": next_action(project),
        "lifecycle_position": {
            "stage": project["lifecycle_position"]["stage"],
            "status": project["lifecycle_position"].get("status", "NOT_SPECIFIED"),
            "exit_criteria": list(project["lifecycle_position"].get("exit_criteria", [])),
        },
        "active_nodes": active_nodes,
        "focus_tree_paths": {
            node_id: get_node_path(project, node_id) for node_id in sorted(focus_node_ids)
        },
        "dependency_refs": deepcopy(relevant_dependencies),
        "constraints": deepcopy(normalized_constraints),
        "evidence_refs": evidence_refs,
        "mne_context": {
            "schema_version": snapshot["schema_version"],
            "network_id": snapshot["network_id"],
            "network_revision": snapshot["network_revision"],
            "pim_revision": snapshot["pim_revision"],
            "pim_content_hash": snapshot["pim_content_hash"],
            "content_hash": snapshot["content_hash"],
            "alignment_state": "ALIGNED",
            "focus_neighborhoods": neighborhoods,
        },
        "trigger": trigger,
        "authority": {
            "source_of_truth": "PIM", "mne_role": "READ_ONLY_EXPLORATORY_CONTEXT",
            "wfe_role": "PROPOSAL_ONLY_SPECIALIST",
            "authorization_verified": False, "execution_performed": False,
            "pim_mutation_permitted": False, "dispatch_permitted": False,
            "execution_permitted": False,
        },
    }
