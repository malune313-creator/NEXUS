"""Deterministic, revision-checked MNE exploration operations and traversal.

This is an in-memory domain layer. Callers own durable storage and actor
authentication. It never changes PIM or grants proposal/dispatch authority.
"""
from __future__ import annotations

from copy import deepcopy
from collections.abc import Iterable, Mapping
from datetime import datetime
import hashlib
import json
from typing import Any

from .engine import RevisionConflict, ValidationError
from .mne_contract import MNEValidationError, RELATION_REGISTRY, validate_mne_snapshot

EXPLORATORY_VERTEX_KINDS = frozenset({
    "HYPOTHESIS", "OBSERVATION", "ASSUMPTION", "CONSTRAINT",
    "QUESTION", "SOLUTION_CANDIDATE",
})
EXPLORATORY_LIFECYCLES = frozenset({"DRAFT", "ACTIVE", "UNDER_REVIEW"})
EPISTEMIC_STATES = frozenset({
    "OBSERVED", "ASSERTED", "ASSUMED", "HYPOTHESIS", "INFERRED",
    "VERIFIED", "REFUTED", "UNKNOWN",
})
DIRECTIONS = frozenset({"OUTGOING", "INCOMING", "BOTH"})


def _canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"value is not canonical-JSON serializable: {exc}") from exc


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _timestamp(value: Any) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("occurred_at must be timezone-aware ISO-8601")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("occurred_at must be timezone-aware ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError("occurred_at must include a timezone")


def _snapshot_hash(snapshot: dict[str, Any]) -> str:
    body = deepcopy(snapshot)
    body["content_hash"] = ""
    return _digest(body)


def _validate_event_log(events: Iterable[dict[str, Any]], snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    log = [deepcopy(event) for event in events]
    previous = None
    seen: set[str] = set()
    for index, event in enumerate(log):
        if not isinstance(event, dict):
            raise ValidationError("event log entries must be objects")
        required = {
            "event_id", "event_type", "network_id", "network_revision",
            "pim_revision", "actor_ref", "reason", "occurred_at",
            "payload", "previous_event_hash", "event_hash",
        }
        if set(event) != required:
            raise ValidationError(f"event {index} has invalid fields")
        if not isinstance(event["event_id"], str) or not event["event_id"].strip():
            raise ValidationError("event_id is required")
        if event["event_id"] in seen:
            raise ValidationError(f"duplicate event_id: {event['event_id']}")
        seen.add(event["event_id"])
        if event["previous_event_hash"] != previous:
            raise ValidationError("event hash chain predecessor mismatch")
        unhashed = dict(event)
        supplied_hash = unhashed.pop("event_hash")
        if supplied_hash != _digest(unhashed):
            raise ValidationError(f"event hash mismatch: {event['event_id']}")
        previous = supplied_hash
    if snapshot.get("event_head") != previous:
        raise ValidationError("event log head does not match snapshot event_head")
    for index, event in enumerate(log, start=1):
        if event["network_revision"] != index:
            raise ValidationError("event log revisions must be contiguous from revision 1")
        if event["network_id"] != snapshot["network_id"] or event["pim_revision"] != snapshot["pim_revision"]:
            raise ValidationError("event log identity or PIM revision mismatch")
        _timestamp(event["occurred_at"])
    if log and log[-1]["network_revision"] != snapshot["network_revision"]:
        raise ValidationError("event log revision does not match snapshot")
    if not log and snapshot.get("network_revision") != 0:
        raise ValidationError("non-zero network revision requires its event log")
    return log


def apply_mne_event(
    snapshot: dict[str, Any],
    event: dict[str, Any],
    *,
    event_log: Iterable[dict[str, Any]] = (),
    expected_pim_revision: int,
    expected_network_revision: int,
) -> dict[str, Any]:
    """Apply one append-only domain event; return a new snapshot and event log.

    Repeating the exact event ID/content is idempotent. Reusing an event ID
    with different content fails closed. The caller must persist the returned
    snapshot and log atomically; this module itself provides no persistence.
    """
    try:
        validate_mne_snapshot(snapshot)
    except MNEValidationError as exc:
        raise ValidationError(f"invalid input snapshot: {exc}") from exc
    if snapshot.get("content_hash") != _snapshot_hash(snapshot):
        raise ValidationError("input snapshot content hash mismatch")
    log = _validate_event_log(event_log, snapshot)
    if not isinstance(event, dict):
        raise ValidationError("event must be an object")
    required = {
        "event_id", "event_type", "expected_pim_revision",
        "expected_network_revision", "actor_ref", "reason",
        "occurred_at", "payload",
    }
    if set(event) != required:
        raise ValidationError("event must contain exactly the required fields")
    if not isinstance(event["event_id"], str) or not event["event_id"].strip():
        raise ValidationError("event_id is required")
    _timestamp(event["occurred_at"])
    if not isinstance(event["actor_ref"], str) or not event["actor_ref"].strip():
        raise ValidationError("actor_ref is required")
    if not isinstance(event["reason"], str) or not event["reason"].strip():
        raise ValidationError("reason is required")
    if isinstance(expected_pim_revision, bool) or not isinstance(expected_pim_revision, int):
        raise ValidationError("expected_pim_revision must be an integer")
    if isinstance(expected_network_revision, bool) or not isinstance(expected_network_revision, int):
        raise ValidationError("expected_network_revision must be an integer")

    prior = next((item for item in log if item["event_id"] == event["event_id"]), None)
    if prior is not None:
        comparable = {
            "event_id": event["event_id"], "event_type": event["event_type"],
            "network_id": snapshot["network_id"],
            "network_revision": prior["network_revision"],
            "pim_revision": event["expected_pim_revision"],
            "actor_ref": event["actor_ref"], "reason": event["reason"],
            "occurred_at": event["occurred_at"], "payload": event["payload"],
        }
        if any(prior[key] != value for key, value in comparable.items()) or prior["network_revision"] != event["expected_network_revision"] + 1:
            raise ValidationError("event_id already exists with different content")
        return {"snapshot": deepcopy(snapshot), "event_log": log, "replayed": True}

    if expected_pim_revision != snapshot["pim_revision"]:
        raise RevisionConflict("expected PIM revision does not match snapshot binding")
    if expected_network_revision != snapshot["network_revision"]:
        raise RevisionConflict("expected network revision does not match current snapshot")
    if event["expected_pim_revision"] != expected_pim_revision or event["expected_network_revision"] != expected_network_revision:
        raise RevisionConflict("event preconditions do not match operation preconditions")
    if log and log[-1]["pim_revision"] != snapshot["pim_revision"]:
        raise RevisionConflict("event log PIM revision differs from snapshot binding")

    payload = event["payload"]
    if not isinstance(payload, dict):
        raise ValidationError("event payload must be an object")
    result = deepcopy(snapshot)
    event_type = event["event_type"]

    if event_type == "VERTEX_ADDED":
        if set(payload) != {"vertex"} or not isinstance(payload["vertex"], dict):
            raise ValidationError("VERTEX_ADDED requires exactly one vertex")
        vertex = deepcopy(payload["vertex"])
        if vertex.get("kind") not in EXPLORATORY_VERTEX_KINDS:
            raise ValidationError("only exploratory vertex kinds may be created by MNE")
        if vertex.get("lifecycle") not in EXPLORATORY_LIFECYCLES:
            raise ValidationError("new exploratory vertices must use a non-terminal lifecycle")
        if vertex.get("epistemic_status") == "VERIFIED":
            raise ValidationError("MNE cannot assert VERIFIED epistemic status")
        result["vertices"].append(vertex)
    elif event_type == "EDGE_ADDED":
        if set(payload) != {"edge"} or not isinstance(payload["edge"], dict):
            raise ValidationError("EDGE_ADDED requires exactly one edge")
        edge = deepcopy(payload["edge"])
        if edge.get("lifecycle") not in EXPLORATORY_LIFECYCLES:
            raise ValidationError("new exploratory edges must use a non-terminal lifecycle")
        if edge.get("epistemic_status") == "VERIFIED":
            raise ValidationError("MNE cannot assert VERIFIED epistemic status")
        result["edges"].append(edge)
    else:
        raise ValidationError(f"unsupported MNE event type: {event_type}")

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
        raise ValidationError(f"event would violate MNE snapshot contract: {exc}") from exc
    return {"snapshot": result, "event_log": log + [record], "replayed": False}


def traverse_mne(
    snapshot: dict[str, Any],
    *,
    start_vertex_id: str,
    relation_types: Iterable[str],
    direction: str,
    max_depth: int,
    max_expansions: int,
    max_results: int,
    include_lifecycles: Iterable[str] = ("ACTIVE",),
) -> dict[str, Any]:
    """Bounded deterministic breadth-first traversal over explicitly allowed relations."""
    try:
        validate_mne_snapshot(snapshot)
    except MNEValidationError as exc:
        raise ValidationError(f"invalid input snapshot: {exc}") from exc
    if snapshot.get("content_hash") != _snapshot_hash(snapshot):
        raise ValidationError("input snapshot content hash mismatch")
    relations = tuple(sorted(set(relation_types)))
    lifecycles = frozenset(include_lifecycles)
    if not relations or any(item not in RELATION_REGISTRY for item in relations):
        raise ValidationError("relation_types must be a non-empty set of registered relations")
    if direction not in DIRECTIONS:
        raise ValidationError("direction must be OUTGOING, INCOMING or BOTH")
    for name, value in (("max_depth", max_depth), ("max_expansions", max_expansions), ("max_results", max_results)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValidationError(f"{name} must be a positive integer")
    if not lifecycles or not lifecycles <= {"DRAFT", "ACTIVE", "UNDER_REVIEW", "ACCEPTED", "REJECTED", "SUPERSEDED", "EXPIRED", "QUARANTINED"}:
        raise ValidationError("include_lifecycles contains an unknown lifecycle")
    vertices = {item["vertex_id"]: item for item in snapshot["vertices"]}
    if start_vertex_id not in vertices:
        raise ValidationError(f"unknown start vertex: {start_vertex_id}")
    edges = [
        edge for edge in snapshot["edges"]
        if edge["relation_type"] in relations and edge["lifecycle"] in lifecycles
    ]
    adjacency: dict[str, list[tuple[str, dict[str, Any]]]] = {ident: [] for ident in vertices}
    for edge in edges:
        source, target = edge["source_vertex_id"], edge["target_vertex_id"]
        if edge["directionality"] == "UNDIRECTED":
            adjacency[source].append((target, edge))
            adjacency[target].append((source, edge))
        else:
            if direction in {"OUTGOING", "BOTH"}:
                adjacency[source].append((target, edge))
            if direction in {"INCOMING", "BOTH"}:
                adjacency[target].append((source, edge))
    for links in adjacency.values():
        links.sort(key=lambda pair: (pair[1]["relation_type"], pair[0], pair[1]["edge_id"]))

    queue: list[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = [
        (start_vertex_id, (start_vertex_id,), (), ())
    ]
    visited = {start_vertex_id}
    results: list[dict[str, Any]] = []
    expansions = 0
    truncated = False
    cursor = 0
    while cursor < len(queue):
        current, vertex_path, edge_path, relation_path = queue[cursor]
        cursor += 1
        depth = len(edge_path)
        if depth >= max_depth:
            continue
        for neighbor, edge in adjacency[current]:
            if expansions >= max_expansions or len(results) >= max_results:
                truncated = True
                break
            expansions += 1
            if neighbor in vertex_path or neighbor in visited:
                continue
            new_vertices = vertex_path + (neighbor,)
            new_edges = edge_path + (edge["edge_id"],)
            new_relations = relation_path + (edge["relation_type"],)
            visited.add(neighbor)
            results.append({
                "vertex_id": neighbor, "kind": vertices[neighbor]["kind"],
                "depth": len(new_edges), "vertex_path": list(new_vertices),
                "edge_path": list(new_edges), "relation_path": list(new_relations),
            })
            queue.append((neighbor, new_vertices, new_edges, new_relations))
        if truncated:
            break
    return {
        "start_vertex_id": start_vertex_id,
        "results": results,
        "expansions": expansions,
        "truncated": truncated,
        "network_revision": snapshot["network_revision"],
        "pim_revision": snapshot["pim_revision"],
        "alignment_state": "NOT_VERIFIED",
        "authority": {"read_only": True, "dependency_authority": False,
            "approval_permitted": False, "dispatch_permitted": False,
            "execution_permitted": False},
    }
