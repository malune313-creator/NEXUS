"""Evidence-led strategy-family exploration prompts for WHALE FLIGHT.

This module expands the search space deterministically. It does not generate
concrete solutions, rank routes, or assert novelty.
"""
from __future__ import annotations

from typing import Any, Mapping


STRATEGY_GUIDANCE = {
    "ACCEPT_AND_CONTROL": {
        "label": "Accept and control",
        "question": "If this boundary remains fixed, what buffer, tolerance, containment, or graceful-degradation design preserves the goal?",
    },
    "ADAPT_WITHIN": {
        "label": "Adapt within",
        "question": "Can timing, sequence, scale, parameters, operating mode, or resource allocation change without violating the boundary?",
    },
    "ROUTE_AROUND": {
        "label": "Route around",
        "question": "Is there a compliant alternative interface, supplier, path, location, process, or dependency that removes this bottleneck from the critical path?",
    },
    "TRANSFORM_SYSTEM": {
        "label": "Transform the system",
        "question": "Which internal coupling, topology, ownership, incentive, workflow, or system boundary can be redesigned without denying physical or mandatory constraints?",
    },
    "CHALLENGE_ASSUMPTION": {
        "label": "Challenge the assumption",
        "question": "What is the smallest safe, discriminating test that could falsify or narrow this claimed constraint?",
    },
    "DEFER_STOP_ESCALATE": {
        "label": "Defer, stop, or escalate",
        "question": "What evidence, authority, specialist review, or changed condition is required before proceeding safely?",
    },
}

CLASS_TO_STRATEGIES = {
    "C1": ("ACCEPT_AND_CONTROL", "ROUTE_AROUND", "DEFER_STOP_ESCALATE"),
    "C2": ("ACCEPT_AND_CONTROL", "ADAPT_WITHIN", "ROUTE_AROUND", "DEFER_STOP_ESCALATE"),
    "C3": ("ACCEPT_AND_CONTROL", "ADAPT_WITHIN", "ROUTE_AROUND", "TRANSFORM_SYSTEM", "DEFER_STOP_ESCALATE"),
    "C4": ("ADAPT_WITHIN", "ROUTE_AROUND", "TRANSFORM_SYSTEM", "ACCEPT_AND_CONTROL"),
    "C5": ("ADAPT_WITHIN", "ROUTE_AROUND", "TRANSFORM_SYSTEM", "DEFER_STOP_ESCALATE"),
    "C6": ("CHALLENGE_ASSUMPTION", "ACCEPT_AND_CONTROL", "ADAPT_WITHIN", "DEFER_STOP_ESCALATE"),
    "C7": ("ACCEPT_AND_CONTROL", "ADAPT_WITHIN", "ROUTE_AROUND", "TRANSFORM_SYSTEM", "DEFER_STOP_ESCALATE"),
}


def suggest_strategy_families(constraints: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Return relevant strategy families with their triggering constraint IDs.

    Input records must include unique non-empty id, valid C1-C7 class, and a
    non-empty statement. The returned list is an exploration aid, not a ranked
    recommendation. C1/C2 are never treated as breakable.
    """
    if not isinstance(constraints, list) or not constraints:
        raise ValueError("constraints must be a non-empty list")

    by_strategy: dict[str, list[dict[str, str]]] = {}
    seen_ids: set[str] = set()
    for index, constraint in enumerate(constraints):
        if not isinstance(constraint, Mapping):
            raise ValueError(f"constraints[{index}] must be an object")
        cid, cls, statement = constraint.get("id"), constraint.get("class"), constraint.get("statement")
        if not isinstance(cid, str) or not cid.strip() or cid in seen_ids:
            raise ValueError(f"constraints[{index}].id must be unique and non-empty")
        if cls not in CLASS_TO_STRATEGIES:
            raise ValueError(f"constraints[{index}].class must be C1-C7")
        if not isinstance(statement, str) or not statement.strip():
            raise ValueError(f"constraints[{index}].statement is required")
        seen_ids.add(cid)
        for strategy in CLASS_TO_STRATEGIES[cls]:
            by_strategy.setdefault(strategy, []).append({
                "constraint_id": cid,
                "constraint_class": cls,
                "constraint_statement": statement.strip(),
            })

    results = []
    for strategy, triggers in by_strategy.items():
        results.append({
            "strategy": strategy,
            "label": STRATEGY_GUIDANCE[strategy]["label"],
            "exploration_question": STRATEGY_GUIDANCE[strategy]["question"],
            "trigger_constraints": triggers,
            "ranked": False,
            "approval_status": "not_applicable_exploration_only",
        })
    return results
