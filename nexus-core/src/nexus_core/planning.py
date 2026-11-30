"""Compile a sourced project brief into a navigable Project Intelligence Map."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from .engine import ValidationError, _nonempty, _unique, validate_project_map


def _text_list(value: Any, label: str, *, required: bool = False) -> list[str]:
    if (not isinstance(value, list) or (required and not value)
            or any(not _nonempty(item) for item in value)
            or len(value) != len(set(value))):
        raise ValidationError(f"{label} must contain distinct non-empty strings")
    return value


def plan_project(brief: dict[str, Any]) -> dict[str, Any]:
    """Build design, implementation and validation tasks from explicit needs."""
    if not isinstance(brief, dict):
        raise ValidationError("project brief must be an object")
    for field in ("project_id", "approved_goal"):
        if not _nonempty(brief.get(field)):
            raise ValidationError(f"{field} is required")
    goal = {
        "approved_goal": brief["approved_goal"],
        "success_criteria": _text_list(brief.get("success_criteria"), "success_criteria", required=True),
        "invariants": _text_list(brief.get("invariants"), "invariants", required=True),
        "forbidden_tradeoffs": _text_list(
            brief.get("forbidden_tradeoffs"), "forbidden_tradeoffs", required=True,
        ),
        "non_goals": _text_list(brief.get("non_goals", []), "non_goals"),
    }
    for field in ("requirements", "evidence"):
        if not isinstance(brief.get(field), list) or not brief[field]:
            raise ValidationError(f"{field} must be a non-empty list")
    requirements = _unique(brief["requirements"], "requirement_id", "requirement")
    evidence = _unique(brief["evidence"], "evidence_id", "evidence")
    if any(not _nonempty(item.get("source")) for item in evidence.values()):
        raise ValidationError("each evidence record needs a source")

    nodes = []
    dependencies = []
    trace = []
    for requirement_id, requirement in sorted(requirements.items()):
        for field in ("need", "deliverable"):
            if not _nonempty(requirement.get(field)):
                raise ValidationError(f"requirement {requirement_id} needs {field}")
        sources = _text_list(requirement.get("evidence_refs"), "evidence_refs", required=True)
        if set(sources) - evidence.keys():
            raise ValidationError(f"requirement {requirement_id} has unresolved evidence")
        criteria = _text_list(requirement.get("acceptance_criteria"), "acceptance_criteria", required=True)
        prerequisites = _text_list(requirement.get("requires", []), "requires")
        if set(prerequisites) - requirements.keys() or requirement_id in prerequisites:
            raise ValidationError(f"requirement {requirement_id} has invalid prerequisites")
        priority = requirement.get("priority", 100)
        if type(priority) is not int or priority < 0:
            raise ValidationError("priority must be a non-negative integer")

        design, build, verify = (f"{stage}:{requirement_id}" for stage in ("design", "build", "verify"))
        deliverable = requirement["deliverable"]
        stages = (
            (design, "Design", f"Design for {deliverable}",
             ["Record a design that addresses the need and project constraints"], []),
            (build, "Build", deliverable,
             ["Record implementation evidence against the design"], [design]),
            (verify, "Verify", f"Validation evidence for {deliverable}", criteria, [build]),
        )
        for node_id, label, output, checks, blockers in stages:
            nodes.append({
                "node_id": node_id, "node_type": "TASK", "title": f"{label} {deliverable}",
                "status": "PLANNED", "priority": priority, "expected_output": output,
                "requirement_id": requirement_id, "requirement_need": requirement["need"],
                "requirement_evidence_refs": sources,
                "acceptance_criteria": [
                    {"criterion_id": f"check-{index}", "statement": check,
                     "status": "OPEN", "evidence_refs": []}
                    for index, check in enumerate(checks, 1)
                ],
            })
            if node_id == design:
                blockers = [f"verify:{item}" for item in sorted(prerequisites)]
            for index, blocker in enumerate(blockers, 1):
                dependencies.append({
                    "edge_id": f"{index}:{node_id}", "from_node": node_id,
                    "to_node": blocker, "type": "REQUIRES",
                })
        trace.append({
            "requirement_id": requirement_id, "need": requirement["need"],
            "evidence_refs": sources, "task_ids": [design, build, verify],
        })

    project = {
        "schema_version": "1.0.0", "project_id": brief["project_id"], "revision": 0,
        "goal_contract": goal, "lifecycle_position": {"stage": "REQUIREMENTS_SPECIFICATION"},
        "nodes": nodes, "dependencies": dependencies, "requirements": trace,
        "evidence": [evidence[key] for key in sorted(evidence)],
        "decisions": [], "checkpoints": [], "change_log": [],
    }
    return validate_project_map(deepcopy(project))
