"""Read-only, revision-bound projection from canonical PIM into MNE."""
from __future__ import annotations
from datetime import datetime
import hashlib
import json
from typing import Any, Mapping

from .engine import RevisionConflict, ValidationError, validate_project_map
from .mne_contract import MNEValidationError, validate_mne_snapshot


def _canonical_bytes(document: Mapping[str, Any]) -> bytes:
    try:
        return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"document is not canonical-JSON serializable: {exc}") from exc


def canonical_pim_hash(project: dict[str, Any]) -> str:
    """SHA-256 over the complete validated canonical PIM document."""
    validate_project_map(project)
    return hashlib.sha256(_canonical_bytes(project)).hexdigest()


def _check_timestamp(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("created_at must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("created_at must be timezone-aware ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError("created_at must include a timezone")


def _lifecycle(status: str) -> str:
    return {"ACCEPTED": "ACCEPTED", "CANCELLED": "REJECTED", "DEFERRED": "EXPIRED", "BLOCKED": "UNDER_REVIEW"}.get(status, "ACTIVE")


def _epistemic(status: str) -> str:
    return "VERIFIED" if status in {"VERIFIED", "ACCEPTED"} else "ASSERTED"


def _display_title(record: dict[str, Any], fallback: str) -> str:
    for key in ("title", "name", "label", "summary", "decision", "source"):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return fallback


def build_mne_pim_projection(project: dict[str, Any], *, created_at: str,
        network_id: str | None = None, network_revision: int = 0,
        expected_pim_revision: int | None = None) -> dict[str, Any]:
    """Build a deterministic snapshot; never mutate the source PIM."""
    validate_project_map(project)
    _check_timestamp(created_at)
    if expected_pim_revision is not None and (isinstance(expected_pim_revision, bool) or not isinstance(expected_pim_revision, int) or expected_pim_revision != project["revision"]):
        raise RevisionConflict(f"expected PIM revision {expected_pim_revision}, found {project['revision']}")
    if isinstance(network_revision, bool) or not isinstance(network_revision, int) or network_revision < 0:
        raise ValidationError("network_revision must be a non-negative integer")
    network_id = f"{project['project_id']}:mne" if network_id is None else network_id
    if not isinstance(network_id, str) or not network_id.strip():
        raise ValidationError("network_id must be a non-empty string")

    vertices: list[dict[str, Any]] = []
    node_ids: dict[str, str] = {}
    known_refs: set[str] = set()

    def add_ref(kind: str, ident: str, record: dict[str, Any], status: str) -> None:
        ref = f"{kind.lower()}:{ident}"
        vertex_id = f"pim:{ref}"
        known_refs.add(ref)
        vertices.append({
            "vertex_id": vertex_id, "kind": kind, "canonical_ref": ref,
            "title": _display_title(record, ident),
            "description": str(record.get("description", "")) if record.get("description") is not None else "",
            "epistemic_status": _epistemic(status), "lifecycle": _lifecycle(status),
            "provenance": {
                "source_type": "PIM", "source_ref": ref, "actor_ref": None,
                "observed_at": None, "recorded_at": created_at,
                "method": "READ_ONLY_CANONICAL_PIM_PROJECTION", "source_hash": None,
            },
            "tags": [],
        })
        if kind == "PIM_NODE_REF":
            node_ids[ident] = vertex_id

    for item in sorted(project["nodes"], key=lambda x: x["node_id"]):
        add_ref("PIM_NODE_REF", item["node_id"], item, item["status"])
    for item in sorted(project["evidence"], key=lambda x: x["evidence_id"]):
        add_ref("EVIDENCE_REF", item["evidence_id"], item, item.get("status", "ASSERTED"))
    for item in sorted(project["decisions"], key=lambda x: x["decision_id"]):
        add_ref("DECISION_REF", item["decision_id"], item, item.get("status", "ASSERTED"))

    interfaces = project.get("interface_contracts", [])
    if not isinstance(interfaces, list):
        raise ValidationError("interface_contracts must be a list")
    seen_interfaces: set[str] = set()
    for item in sorted(interfaces, key=lambda x: x.get("interface_id", "") if isinstance(x, dict) else ""):
        if not isinstance(item, dict) or not isinstance(item.get("interface_id"), str) or not item["interface_id"].strip():
            raise ValidationError("each interface contract requires interface_id")
        ident = item["interface_id"]
        if ident in seen_interfaces:
            raise ValidationError(f"duplicate interface_id: {ident}")
        seen_interfaces.add(ident)
        if item.get("provider_node_id") not in node_ids:
            raise ValidationError(f"interface {ident} has unresolved provider_node_id")
        consumers = item.get("consumer_node_ids", [])
        if not isinstance(consumers, list) or any(x not in node_ids for x in consumers) or len(consumers) != len(set(consumers)):
            raise ValidationError(f"interface {ident} has invalid consumer_node_ids")
        add_ref("INTERFACE_REF", ident, item, "ACTIVE")

    edges: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    for dep in sorted(project["dependencies"], key=lambda x: x["edge_id"]):
        if dep["type"] not in {"BLOCKS", "REQUIRES"}:
            excluded.append({"edge_id": dep["edge_id"], "type": dep["type"]})
            continue
        edges.append({
            "edge_id": f"pim:dependency:{dep['edge_id']}",
            "source_vertex_id": node_ids[dep["from_node"]],
            "target_vertex_id": node_ids[dep["to_node"]],
            "relation_type": "DEPENDS_ON", "directionality": "DIRECTED",
            "epistemic_status": "VERIFIED", "lifecycle": "ACTIVE",
            "provenance": {
                "source_type": "PIM", "source_ref": f"dependency:{dep['edge_id']}",
                "actor_ref": None, "observed_at": None, "recorded_at": created_at,
                "method": f"READ_ONLY_CANONICAL_DEPENDENCY_PROJECTION:{dep['type']}",
                "source_hash": None,
            },
            "rationale": f"Read-only projection of canonical PIM dependency type {dep['type']}.",
            "confidence": None, "confidence_method": None, "assessor_ref": None,
        })

    snapshot: dict[str, Any] = {
        "schema_version": "1.0.0", "project_id": project["project_id"],
        "network_id": network_id, "network_revision": network_revision,
        "pim_revision": project["revision"], "pim_content_hash": canonical_pim_hash(project),
        "created_at": created_at,
        "vertices": sorted(vertices, key=lambda x: x["vertex_id"]),
        "edges": sorted(edges, key=lambda x: x["edge_id"]),
        "proposals": [], "conflicts": [], "quarantine": [], "event_head": None,
        "content_hash": "",
    }
    snapshot["content_hash"] = hashlib.sha256(_canonical_bytes(snapshot)).hexdigest()
    try:
        validate_mne_snapshot(snapshot, known_pim_refs=known_refs)
    except MNEValidationError as exc:
        raise ValidationError(f"projected snapshot failed MNE contract: {exc}") from exc

    return {
        "snapshot": snapshot, "alignment_state": "NOT_VERIFIED", "binding_verified": True,
        "coverage": {
            "source_counts": {"nodes": len(project["nodes"]), "evidence": len(project["evidence"]),
                "decisions": len(project["decisions"]), "interfaces": len(interfaces),
                "dependencies": len(project["dependencies"])},
            "projected_vertices": len(vertices), "projected_dependency_edges": len(edges),
            "excluded_dependency_edges": excluded, "unprojected_dependency_count": len(excluded),
        },
        "authority": {"source_of_truth": "PIM", "read_only": True,
            "pim_mutation_permitted": False, "proposal_approval_permitted": False,
            "dependency_promotion_permitted": False, "dispatch_permitted": False,
            "execution_permitted": False},
    }


def verify_mne_pim_projection(snapshot: dict[str, Any], project: dict[str, Any], *,
        expected_pim_revision: int | None = None) -> dict[str, Any]:
    """Verify snapshot integrity and binding; do not overclaim global alignment."""
    try:
        validate_project_map(project)
        if expected_pim_revision is not None and expected_pim_revision != project["revision"]:
            return {"alignment_state": "STALE", "binding_match": False, "reason": "EXPECTED_PIM_REVISION_MISMATCH"}
        refs = {
            *(f"pim_node_ref:{x['node_id']}" for x in project["nodes"]),
            *(f"evidence_ref:{x['evidence_id']}" for x in project["evidence"]),
            *(f"decision_ref:{x['decision_id']}" for x in project["decisions"]),
            *(f"interface_ref:{x['interface_id']}" for x in project.get("interface_contracts", [])),
        }
        validate_mne_snapshot(snapshot, known_pim_refs=refs)
        content = dict(snapshot)
        supplied_hash = content.get("content_hash")
        content["content_hash"] = ""
        if supplied_hash != hashlib.sha256(_canonical_bytes(content)).hexdigest():
            return {"alignment_state": "INVALID", "binding_match": False, "reason": "SNAPSHOT_CONTENT_HASH_MISMATCH"}
        current_hash = canonical_pim_hash(project)
        if snapshot.get("project_id") != project["project_id"] or snapshot.get("pim_revision") != project["revision"] or snapshot.get("pim_content_hash") != current_hash:
            return {"alignment_state": "STALE", "binding_match": False, "reason": "PIM_REVISION_OR_CONTENT_HASH_MISMATCH"}
        return {"alignment_state": "NOT_VERIFIED", "binding_match": True,
            "reason": "EXACT_PIM_BINDING_VERIFIED; GLOBAL_ALIGNMENT_MONITOR_DEFERRED",
            "pim_revision": project["revision"], "pim_content_hash": current_hash}
    except (ValidationError, MNEValidationError, KeyError, TypeError, AttributeError) as exc:
        return {"alignment_state": "INVALID", "binding_match": False, "reason": str(exc)}
