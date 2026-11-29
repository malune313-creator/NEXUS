"""Revisioned, append-only MNE proposal lifecycle.

This module records exploratory proposals and review decisions. It never
mutates the canonical PIM, changes dependencies, or dispatches work.
Authentication and authorization are host responsibilities: the
authorized_decision_refs argument must be built by a trusted host adapter
after verifying the referenced decision record and the caller's authority.
"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from typing import Any

from .engine import RevisionConflict, ValidationError
from .mne_contract import MNEValidationError, validate_mne_snapshot
from .mne_domain import _digest, _snapshot_hash, _timestamp, _validate_event_log

_REVIEW_READY = "READY_FOR_REVIEW"
_TERMINAL_DECISIONS = frozenset({"ACCEPTED", "REJECTED", "DEFERRED", "INCONCLUSIVE"})
_TRANSITIONS = {
    "DRAFT": frozenset({"READY_FOR_REVIEW", "WITHDRAWN"}),
    "READY_FOR_REVIEW": frozenset({"ACCEPTED", "REJECTED", "DEFERRED", "INCONCLUSIVE", "WITHDRAWN"}),
    "DEFERRED": frozenset({"READY_FOR_REVIEW", "WITHDRAWN"}),
    "INCONCLUSIVE": frozenset({"READY_FOR_REVIEW", "WITHDRAWN"}),
    "ACCEPTED": frozenset(),
    "REJECTED": frozenset(),
    "WITHDRAWN": frozenset(),
}


def _vertex(snapshot: dict[str, Any], vertex_id: str) -> dict[str, Any] | None:
    return next((item for item in snapshot["vertices"] if item["vertex_id"] == vertex_id), None)


def _require_review_packet(snapshot: dict[str, Any], proposal: dict[str, Any]) -> None:
    if not proposal.get("goal_refs"):
        raise ValidationError("proposal requires at least one explicit goal_ref before review")
    if not proposal.get("support_refs"):
        raise ValidationError("proposal requires at least one supporting evidence reference")
    if "contradiction_refs" not in proposal:
        raise ValidationError("proposal must explicitly include contradiction_refs (an empty list is allowed)")
    if "constraint_refs" not in proposal:
        raise ValidationError("proposal must explicitly include constraint_refs (an empty list is allowed)")
    if proposal.get("boundary_assessment") != "PASS":
        raise ValidationError("hard-boundary assessment must be PASS before review")
    assessment_ref = proposal.get("boundary_assessment_ref")
    assessment = _vertex(snapshot, assessment_ref) if isinstance(assessment_ref, str) else None
    if not assessment or assessment.get("kind") != "DECISION_REF":
        raise ValidationError("boundary_assessment_ref must resolve to a canonical DECISION_REF vertex")
    for ref in proposal["goal_refs"]:
        item = _vertex(snapshot, ref)
        if not item or item.get("kind") != "PIM_NODE_REF":
            raise ValidationError(f"goal_ref must resolve to PIM_NODE_REF: {ref}")
    for ref in proposal["constraint_refs"]:
        item = _vertex(snapshot, ref)
        if not item or item.get("kind") not in {"CONSTRAINT", "PIM_NODE_REF"}:
            raise ValidationError(f"constraint_ref must resolve to CONSTRAINT or PIM_NODE_REF: {ref}")


def apply_mne_proposal_event(
    snapshot: dict[str, Any],
    event: dict[str, Any],
    *,
    event_log: Iterable[dict[str, Any]] = (),
    expected_pim_revision: int,
    expected_network_revision: int,
    authorized_decision_refs: Iterable[str] = (),
) -> dict[str, Any]:
    """Apply PROPOSAL_ADDED or PROPOSAL_TRANSITIONED and return a new snapshot.

    The host must authenticate the actor and construct authorized_decision_refs
    from its trusted authorization/decision service. A caller-provided actor_ref
    is audit metadata only and is never treated as proof of authority.
    """
    try:
        validate_mne_snapshot(snapshot)
    except MNEValidationError as exc:
        raise ValidationError(f"invalid input snapshot: {exc}") from exc
    if snapshot.get("content_hash") != _snapshot_hash(snapshot):
        raise ValidationError("input snapshot content hash mismatch")
    log = _validate_event_log(event_log, snapshot)
    required = {
        "event_id", "event_type", "expected_pim_revision",
        "expected_network_revision", "actor_ref", "reason", "occurred_at", "payload",
    }
    if not isinstance(event, dict) or set(event) != required:
        raise ValidationError("event must contain exactly the required fields")
    if not isinstance(event["event_id"], str) or not event["event_id"].strip():
        raise ValidationError("event_id is required")
    if not isinstance(event["actor_ref"], str) or not event["actor_ref"].strip():
        raise ValidationError("actor_ref is required")
    if not isinstance(event["reason"], str) or not event["reason"].strip():
        raise ValidationError("reason is required")
    _timestamp(event["occurred_at"])
    for name, value in (("expected_pim_revision", expected_pim_revision),
                        ("expected_network_revision", expected_network_revision)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError(f"{name} must be an integer")
    if event["expected_pim_revision"] != expected_pim_revision or event["expected_network_revision"] != expected_network_revision:
        raise RevisionConflict("event preconditions do not match operation preconditions")

    prior = next((item for item in log if item["event_id"] == event["event_id"]), None)
    if prior is not None:
        comparable = {
            "event_id": event["event_id"], "event_type": event["event_type"],
            "network_id": snapshot["network_id"], "pim_revision": expected_pim_revision,
            "actor_ref": event["actor_ref"], "reason": event["reason"],
            "occurred_at": event["occurred_at"], "payload": event["payload"],
        }
        if any(prior[key] != value for key, value in comparable.items()) or prior["network_revision"] != expected_network_revision + 1:
            raise ValidationError("event_id already exists with different content")
        return {"snapshot": deepcopy(snapshot), "event_log": log, "replayed": True}

    if expected_pim_revision != snapshot["pim_revision"]:
        raise RevisionConflict("expected PIM revision does not match snapshot binding")
    if expected_network_revision != snapshot["network_revision"]:
        raise RevisionConflict("expected network revision does not match current snapshot")
    payload = event["payload"]
    if not isinstance(payload, dict):
        raise ValidationError("event payload must be an object")
    result = deepcopy(snapshot)
    event_type = event["event_type"]

    if event_type == "PROPOSAL_ADDED":
        if set(payload) != {"proposal"} or not isinstance(payload["proposal"], dict):
            raise ValidationError("PROPOSAL_ADDED requires exactly one proposal")
        proposal = deepcopy(payload["proposal"])
        if proposal.get("lifecycle") != "DRAFT":
            raise ValidationError("new proposals must start in DRAFT")
        if proposal.get("decision_ref") is not None:
            raise ValidationError("new proposals cannot carry a decision_ref")
        result["proposals"].append(proposal)
    elif event_type == "PROPOSAL_TRANSITIONED":
        if set(payload) != {"proposal_id", "to_lifecycle", "decision_ref"}:
            raise ValidationError("PROPOSAL_TRANSITIONED requires proposal_id, to_lifecycle and decision_ref")
        matches = [p for p in result["proposals"] if p["proposal_id"] == payload["proposal_id"]]
        if len(matches) != 1:
            raise ValidationError("proposal_id does not resolve uniquely")
        proposal = matches[0]
        current, target = proposal["lifecycle"], payload["to_lifecycle"]
        if target not in _TRANSITIONS.get(current, frozenset()):
            raise ValidationError(f"invalid proposal lifecycle transition: {current} -> {target}")
        decision_ref = payload["decision_ref"]
        if target == _REVIEW_READY:
            if decision_ref is not None:
                raise ValidationError("READY_FOR_REVIEW is not an approval decision")
            _require_review_packet(result, proposal)
            # A prior DEFERRED/INCONCLUSIVE decision remains in the event log;
            # it must not appear as the current decision on a renewed review.
            proposal["decision_ref"] = None
        elif target in _TERMINAL_DECISIONS:
            decision = _vertex(result, decision_ref) if isinstance(decision_ref, str) else None
            if not decision or decision.get("kind") != "DECISION_REF":
                raise ValidationError("terminal proposal decision requires a canonical DECISION_REF")
            if decision_ref not in set(authorized_decision_refs):
                raise ValidationError("decision_ref is not present in host-verified authorized_decision_refs")
            if target == "ACCEPTED" and proposal.get("boundary_assessment") != "PASS":
                raise ValidationError("proposal cannot be accepted without a PASS hard-boundary assessment")
            proposal["decision_ref"] = decision_ref
        elif target == "WITHDRAWN":
            if decision_ref is not None:
                raise ValidationError("WITHDRAWN does not accept a decision_ref")
        proposal["lifecycle"] = target
    else:
        raise ValidationError(f"unsupported MNE proposal event type: {event_type}")

    result["network_revision"] += 1
    record = {
        "event_id": event["event_id"], "event_type": event_type,
        "network_id": snapshot["network_id"],
        "network_revision": result["network_revision"],
        "pim_revision": snapshot["pim_revision"],
        "actor_ref": event["actor_ref"], "reason": event["reason"],
        "occurred_at": event["occurred_at"], "payload": deepcopy(payload),
        "previous_event_hash": snapshot.get("event_head"),
    }
    record["event_hash"] = _digest(record)
    result["event_head"] = record["event_hash"]
    result["content_hash"] = _snapshot_hash(result)
    try:
        validate_mne_snapshot(result)
    except MNEValidationError as exc:
        raise ValidationError(f"proposal event would violate MNE snapshot contract: {exc}") from exc
    return {"snapshot": result, "event_log": log + [record], "replayed": False}
