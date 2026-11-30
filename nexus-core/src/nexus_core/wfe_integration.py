"""Read-only project review from PNE and MNE through WFE and back to CIE."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import TYPE_CHECKING, Any

from .engine import RevisionConflict, ValidationError, validate_project_map
from .mne_domain import _digest
from .mne_integration import analyze_hybrid_change_impact, build_wfe_handoff
from .mne_projection import canonical_pim_hash
from .navigation import reconcile_checkpoint

if TYPE_CHECKING:
    from whale_flight import ReasoningProvider
    from .store import ProjectStore


def review_project_routes(
    project: dict[str, Any],
    snapshot: dict[str, Any],
    provider: ReasoningProvider,
    *,
    request_id: str,
    timestamp: str,
    expected_project_revision: int,
    expected_project_hash: str,
    focus_node_ids: list[str],
    trigger: str,
    constraints: list[dict[str, Any]],
    event_log: list[dict[str, Any]] | None = None,
    checkpoint: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run proposal-only reasoning and calculate advisory regression obligations.

    The caller supplies an approved provider and coherent snapshots. The host
    owns persistence, authentication and any decision to act on a proposal.
    """
    from whale_flight import explore_with_provider

    try:
        recorded_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValidationError("request timestamp must be ISO-8601 with a timezone") from exc
    if recorded_at.utcoffset() is None:
        raise ValidationError("request timestamp must include a timezone")
    validate_project_map(project)
    if type(expected_project_revision) is not int:
        raise ValidationError("expected_project_revision must be an integer")
    if (project["revision"] != expected_project_revision
            or canonical_pim_hash(project) != expected_project_hash):
        raise RevisionConflict("project revision or hash does not match the review request")

    pim, network, history = deepcopy((project, snapshot, event_log))
    context = build_wfe_handoff(
        pim, network, request_id=request_id, focus_node_ids=focus_node_ids,
        trigger=trigger, constraints=constraints, event_log=history,
    )
    context["requested_at"] = timestamp
    resume = None if checkpoint is None else reconcile_checkpoint(pim, checkpoint)
    result = explore_with_provider(
        provider, goal_contract=context["goal_contract"],
        ocean_map=context, constraints=context["constraints"],
    )
    if canonical_pim_hash(project) != expected_project_hash or snapshot != network:
        raise RevisionConflict("project or network changed during route review")

    errors = list(result["errors"])
    routes = deepcopy(result["routes"])
    evidence_refs = {
        ref for item in pim["evidence"]
        for ref in (item["evidence_id"], f'evidence_ref:{item["evidence_id"]}')
    }
    for vertex in network["vertices"]:
        if vertex["kind"] in {"EVIDENCE_REF", "EXTERNAL_KNOWLEDGE_REF"}:
            evidence_refs.add(vertex["vertex_id"])
            if vertex.get("canonical_ref"):
                evidence_refs.add(vertex["canonical_ref"])
    known_nodes = {node["node_id"] for node in pim["nodes"]}
    affected = set()
    for route in routes:
        hints = route.get("affected_node_ids", [])
        if (not isinstance(hints, list)
                or any(not isinstance(node_id, str) or node_id not in known_nodes for node_id in hints)):
            errors.append(f"route {route['id']} has invalid affected_node_ids")
            continue
        affected.update(hints)
        for evidence in route["evidence"]:
            ref = next((evidence[field] for field in ("ref", "id", "source")
                        if isinstance(evidence.get(field), str) and evidence[field].strip()), None)
            if ref not in evidence_refs:
                errors.append(f"route {route['id']} contains unresolved evidence")
    impact = None
    status = result["status"]
    if errors and status == "PASS":
        status = "BLOCKED"
    if status == "PASS" and routes:
        impact = analyze_hybrid_change_impact(
            pim, network, sorted(set(focus_node_ids) | affected), event_log=history,
        )
    return {
        "request": context,
        "resume": resume,
        "status": status,
        "errors": errors,
        "routes": routes if status == "PASS" else [],
        "uncertainties": list(result.get("uncertainties", [])),
        "provider_id": result.get("provider_response", {}).get("provider_id"),
        "no_feasible_route_rationale": (
            result.get("provider_response", {}).get("no_feasible_route_rationale")
            if status == "PASS" and not routes else None
        ),
        "cie_review": impact,
        "approval_status": "proposal_only",
        "authorization_granted": False,
        "execution_performed": False,
    }


def review_stored_project_routes(
    store: ProjectStore,
    project_id: str,
    snapshot: dict[str, Any],
    provider: ReasoningProvider,
    *,
    request_id: str,
    timestamp: str,
    expected_project_revision: int,
    expected_project_hash: str,
    focus_node_ids: list[str],
    trigger: str,
    constraints: list[dict[str, Any]],
    event_log: list[dict[str, Any]] | None = None,
    checkpoint: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Reuse a recorded review or atomically record a fresh advisory result."""
    project = store.load(project_id)
    if type(expected_project_revision) is not int:
        raise ValidationError("expected_project_revision must be an integer")
    if (project["revision"] != expected_project_revision
            or canonical_pim_hash(project) != expected_project_hash):
        raise RevisionConflict("project revision or hash does not match the review request")
    provider_id = getattr(provider, "provider_id", None)
    if not isinstance(provider_id, str) or not provider_id.strip():
        raise ValidationError("a stable provider_id is required for stored reviews")
    if not isinstance(request_id, str) or not request_id.strip():
        raise ValidationError("request_id is required")

    network, options = deepcopy((snapshot, {
        "request_id": request_id,
        "timestamp": timestamp,
        "expected_project_revision": expected_project_revision,
        "expected_project_hash": expected_project_hash,
        "focus_node_ids": focus_node_ids,
        "trigger": trigger,
        "constraints": constraints,
        "event_log": event_log,
        "checkpoint": checkpoint,
    }))
    request_hash = _digest({"provider_id": provider_id, "network": network, "options": options})
    try:
        stored = store.load_route_review(project_id, request_id)
    except KeyError:
        pass
    else:
        if stored["request_hash"] != request_hash:
            raise RevisionConflict("request_id already belongs to a different route review")
        return store._save_route_review(stored)["result"]

    result = review_project_routes(project, network, provider, **options)
    if result["status"] == "PROVIDER_ERROR":
        return result
    record = {
        "request_hash": request_hash, "result": result,
        "network_snapshot": network, "network_event_log": options["event_log"],
    }
    return store._save_route_review(record)["result"]
