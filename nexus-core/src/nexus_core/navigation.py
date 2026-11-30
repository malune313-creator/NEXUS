"""Deterministic PNE checkpoint and resume drift reconciliation."""
from __future__ import annotations
import hashlib, json
from datetime import datetime
from typing import Any
from .engine import ValidationError, next_action, validate_project_map

CHECKPOINT_VERSION = "1.0.0"
_FIELDS = ("parent_id", "status", "priority", "acceptance_criteria")

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()

def _timestamp(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("checkpoint timestamp is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("invalid checkpoint timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValidationError("checkpoint timestamp must include timezone")

def create_checkpoint(project: dict[str, Any], *, checkpoint_id: str, actor: str, reason: str, timestamp: str) -> dict[str, Any]:
    """Return a portable content-addressed checkpoint; does not mutate or persist."""
    validate_project_map(project)
    for name, value in (("checkpoint_id", checkpoint_id), ("actor", actor), ("reason", reason)):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{name} is required")
    _timestamp(timestamp)
    nodes = {n["node_id"]: {k: n.get(k) for k in _FIELDS} for n in sorted(project["nodes"], key=lambda x: x["node_id"])}
    edges = sorted(project["dependencies"], key=lambda x: x["edge_id"])
    return {
        "checkpoint_version": CHECKPOINT_VERSION, "checkpoint_id": checkpoint_id,
        "project_id": project["project_id"], "project_revision": project["revision"],
        "lifecycle_stage": project["lifecycle_position"]["stage"],
        "goal_digest": _digest(project["goal_contract"]), "node_state_digest": _digest(nodes),
        "node_ids": sorted(nodes), "dependency_digest": _digest(edges),
        "map_digest": _digest(project), "created_at": timestamp, "actor": actor, "reason": reason,
    }

def reconcile_checkpoint(project: dict[str, Any], checkpoint: dict[str, Any]) -> dict[str, Any]:
    """Return a fail-closed resume assessment and advisory next action."""
    validate_project_map(project)
    if not isinstance(checkpoint, dict):
        raise ValidationError("checkpoint must be an object")
    required = ("checkpoint_version","checkpoint_id","project_id","project_revision","lifecycle_stage",
                "goal_digest","node_state_digest","node_ids","dependency_digest","map_digest","created_at","actor","reason")
    missing = [k for k in required if k not in checkpoint]
    if missing:
        raise ValidationError(f"checkpoint missing fields: {missing}")
    if checkpoint["checkpoint_version"] != CHECKPOINT_VERSION:
        raise ValidationError("unsupported checkpoint version")
    if checkpoint["project_id"] != project["project_id"]:
        raise ValidationError("checkpoint belongs to another project")
    rev = checkpoint["project_revision"]
    if isinstance(rev, bool) or not isinstance(rev, int) or rev < 0:
        raise ValidationError("invalid checkpoint project_revision")
    ids = checkpoint["node_ids"]
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids) or len(ids) != len(set(ids)):
        raise ValidationError("invalid or duplicate checkpoint node_ids")
    for key in ("goal_digest","node_state_digest","dependency_digest","map_digest"):
        value = checkpoint[key]
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValidationError(f"invalid {key}")
    _timestamp(checkpoint["created_at"])
    for key in ("checkpoint_id","actor","reason","lifecycle_stage"):
        if not isinstance(checkpoint[key], str) or not checkpoint[key].strip():
            raise ValidationError(f"invalid {key}")
    nodes = {n["node_id"]: {k: n.get(k) for k in _FIELDS} for n in sorted(project["nodes"], key=lambda x: x["node_id"])}
    current_ids, saved_ids = set(nodes), set(ids)
    changes = {
        "revision_advanced": project["revision"] != rev,
        "lifecycle_stage_changed": project["lifecycle_position"]["stage"] != checkpoint["lifecycle_stage"],
        "goal_changed": _digest(project["goal_contract"]) != checkpoint["goal_digest"],
        "node_state_changed": _digest(nodes) != checkpoint["node_state_digest"],
        "dependencies_changed": _digest(sorted(project["dependencies"], key=lambda x: x["edge_id"])) != checkpoint["dependency_digest"],
        "added_node_ids": sorted(current_ids - saved_ids), "removed_node_ids": sorted(saved_ids - current_ids),
        "map_digest_changed": _digest(project) != checkpoint["map_digest"],
    }
    critical = changes["goal_changed"] or changes["dependencies_changed"] or bool(changes["removed_node_ids"])
    material = critical or changes["lifecycle_stage_changed"] or changes["node_state_changed"] or bool(changes["added_node_ids"])
    if critical:
        status = "RESUME_REQUIRES_REVIEW"
    elif material or changes["revision_advanced"] or changes["map_digest_changed"]:
        status = "RESUME_WITH_REVALIDATION"
    else:
        status = "RESUME_SAFE"
    reasons = {
        "RESUME_SAFE": "No project drift detected since checkpoint.",
        "RESUME_WITH_REVALIDATION": "Project revision or navigation state changed; revalidate before continuing.",
        "RESUME_REQUIRES_REVIEW": "Goal, dependency structure, or node identity changed; owner review is required.",
    }
    return {
        "checkpoint_id": checkpoint["checkpoint_id"], "project_id": project["project_id"],
        "checkpoint_revision": rev, "current_revision": project["revision"], "status": status,
        "changes": changes, "next_action": next_action(project),
        "requires_human_review": status != "RESUME_SAFE",
        "dispatch_permitted": False, "rationale": reasons[status],
    }
