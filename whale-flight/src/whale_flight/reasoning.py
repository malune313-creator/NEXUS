"""Pluggable reasoning boundary for WHALE FLIGHT.

Provider outputs are untrusted proposals. The deterministic validator enforces
record shape and declared C1/C2 boundaries; it does not verify evidence truth.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping, Protocol, Sequence

from .exploration import suggest_strategy_families
from .workflow import CONSTRAINT_CLASSES, REVERSIBILITY, STRATEGIES, WorkflowError


AUTHORITY_FIELDS = {
    "approval_status",
    "authorization_granted",
    "authorization_status",
    "authorization_reference",
    "authorized_by",
    "approved",
    "execution_status",
    "execution_performed",
    "execution_performed_by",
    "execution_authorization_reference",
}


class ReasoningProvider(Protocol):
    """Minimal adapter contract for an external or local reasoning provider."""

    provider_id: str

    def propose_routes(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Return candidate routes and uncertainties; do not execute anything."""
        ...


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(_nonempty(item) for item in value)


def _evidence_list(value: Any) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, Mapping)
        and any(_nonempty(item.get(key)) for key in ("source", "ref", "id"))
        for item in value
    )


def _validate_constraints(constraints: Sequence[Mapping[str, Any]]) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    class_by_id: dict[str, str] = {}
    if not isinstance(constraints, (list, tuple)) or not constraints:
        return {}, ["constraints must be a non-empty list"]
    for index, constraint in enumerate(constraints):
        prefix = f"constraints[{index}]"
        if not isinstance(constraint, Mapping):
            errors.append(f"{prefix} must be an object")
            continue
        cid, cls = constraint.get("id"), constraint.get("class")
        if not _nonempty(cid) or cid in class_by_id:
            errors.append(f"{prefix}.id must be unique and non-empty")
            continue
        if not isinstance(cls, str) or cls not in CONSTRAINT_CLASSES:
            errors.append(f"{prefix}.class must be C1-C7")
            continue
        if not _nonempty(constraint.get("statement")):
            errors.append(f"{prefix}.statement is required")
        evidence = constraint.get("evidence", [])
        if not _evidence_list(evidence):
            errors.append(f"{prefix}.evidence must contain objects with source, ref, or id")
        if cls == "C6" and not _nonempty(constraint.get("next_discriminating_test")):
            errors.append(f"{prefix} is C6 and requires next_discriminating_test")
        class_by_id[cid] = cls
    return class_by_id, errors


def prepare_reasoning_request(
    *,
    goal_contract: Mapping[str, Any],
    ocean_map: Mapping[str, Any],
    constraints: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build a provenance-preserving request for a pluggable reasoner."""
    if not isinstance(goal_contract, Mapping) or not isinstance(ocean_map, Mapping):
        raise WorkflowError("goal_contract and ocean_map must be objects")
    _, errors = _validate_constraints(constraints)
    if errors:
        raise WorkflowError("; ".join(errors))
    families = suggest_strategy_families(constraints)
    hard_constraints = [
        {"id": c["id"], "class": c["class"], "statement": c["statement"]}
        for c in constraints if c["class"] in {"C1", "C2"}
    ]
    return {
        "request_type": "WFE_ROUTE_EXPLORATION",
        "goal_contract": dict(goal_contract),
        "ocean_map": dict(ocean_map),
        "constraints": [dict(c) for c in constraints],
        "strategy_families": families,
        "non_bypassable_constraints": hard_constraints,
        "instructions": [
            "Propose materially different candidate routes only where relevant.",
            "Preserve all goal invariants and forbidden trade-offs.",
            "Never bypass C1 physical/logical invariants or C2 legal/safety/security/authorization boundaries.",
            "Separate evidence, assumptions, hypotheses, and unknowns.",
            "Include failure modes, reversibility, dependencies, and residual risks.",
            "Do not rank candidates unless the caller supplies justified criteria and weights.",
            "Do not claim approval, authorization, or execution.",
            "Do not include authority or execution fields in the proposal.",
            "If no evidenced feasible route exists, say so and explain why.",
        ],
        "output_contract": {
            "routes": "list of candidate route objects",
            "uncertainties": "list of unresolved questions",
            "no_feasible_route": "boolean",
            "no_feasible_route_rationale": "string required when no_feasible_route is true",
        },
    }


def validate_reasoning_response(
    response: Mapping[str, Any],
    constraints: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Validate candidate proposal shape and hard-boundary compliance."""
    errors: list[str] = []
    class_by_id, constraint_errors = _validate_constraints(constraints)
    errors.extend(constraint_errors)
    if not isinstance(response, Mapping):
        return {
            "status": "BLOCKED",
            "errors": errors + ["response must be an object"],
            "warnings": [],
            "routes": [],
            "approval_status": "proposal_only",
            "execution_performed": False,
            "authorization_granted": False,
        }

    reserved = AUTHORITY_FIELDS.intersection(response.keys())
    if reserved:
        errors.append(f"provider response contains reserved authority fields: {sorted(reserved)}")
    provider_id = response.get("provider_id")
    if not _nonempty(provider_id):
        errors.append("provider_id is required for provenance")

    routes = response.get("routes")
    if not isinstance(routes, list):
        errors.append("routes must be a list")
        routes = []
    seen: set[str] = set()
    for i, route in enumerate(routes):
        prefix = f"routes[{i}]"
        if not isinstance(route, Mapping):
            errors.append(f"{prefix} must be an object")
            continue
        route_reserved = AUTHORITY_FIELDS.intersection(route.keys())
        if route_reserved:
            errors.append(f"{prefix} contains reserved authority fields: {sorted(route_reserved)}")
        rid = route.get("id")
        if not _nonempty(rid) or rid in seen:
            errors.append(f"{prefix}.id must be unique and non-empty")
            continue
        seen.add(rid)
        strategy = route.get("strategy")
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            errors.append(f"{prefix}.strategy is invalid")
        if not _nonempty(route.get("description")):
            errors.append(f"{prefix}.description is required")
        reversibility = route.get("reversibility")
        if not isinstance(reversibility, str) or reversibility not in REVERSIBILITY:
            errors.append(f"{prefix}.reversibility must be one of {sorted(REVERSIBILITY)}")
        for field in ("constraint_ids", "assumptions", "risks", "violates_constraints"):
            if not _string_list(route.get(field)):
                errors.append(f"{prefix}.{field} must be a list of non-empty strings")
        if not _evidence_list(route.get("evidence")):
            errors.append(f"{prefix}.evidence must contain objects with source, ref, or id")
        bypass = route.get("bypass_hard_boundary", False)
        if not isinstance(bypass, bool):
            errors.append(f"{prefix}.bypass_hard_boundary must be boolean")
        elif bypass:
            errors.append(f"{prefix} declares prohibited hard-boundary bypass")

        route_constraints = route.get("constraint_ids", [])
        if isinstance(route_constraints, list):
            unknown = [cid for cid in route_constraints if isinstance(cid, str) and cid not in class_by_id]
            if unknown:
                errors.append(f"{prefix}.constraint_ids contains unknown references: {unknown}")
        violations = route.get("violates_constraints", [])
        if isinstance(violations, list):
            unknown_violations = [cid for cid in violations if isinstance(cid, str) and cid not in class_by_id]
            if unknown_violations:
                errors.append(f"{prefix}.violates_constraints contains unknown references: {unknown_violations}")
            hard = [cid for cid in violations if isinstance(cid, str) and class_by_id.get(cid) in {"C1", "C2"}]
            if hard:
                errors.append(f"{prefix} violates non-bypassable C1/C2 constraints: {hard}")

    no_route = response.get("no_feasible_route", False)
    if not isinstance(no_route, bool):
        errors.append("no_feasible_route must be boolean")
    if no_route and not _nonempty(response.get("no_feasible_route_rationale")):
        errors.append("no_feasible_route_rationale is required when no_feasible_route is true")
    if no_route and routes:
        errors.append("no_feasible_route=true conflicts with a non-empty candidate route list")
    if not routes and no_route is not True:
        errors.append("provide candidate routes or explicitly report no_feasible_route")
    uncertainties = response.get("uncertainties", [])
    if not _string_list(uncertainties):
        errors.append("uncertainties must be a list of non-empty strings")
    elif any(
        isinstance(route, Mapping) and route.get("evidence") == []
        for route in routes
    ) and not uncertainties:
        errors.append("routes without evidence must declare at least one uncertainty")

    blocked = bool(errors)
    return {
        "status": "BLOCKED" if blocked else "PASS",
        "errors": errors,
        "warnings": [],
        "routes": [] if blocked else [dict(route) for route in routes if isinstance(route, Mapping)],
        "uncertainties": list(uncertainties) if _string_list(uncertainties) else [],
        "approval_status": "proposal_only",
        "execution_performed": False,
        "authorization_granted": False,
    }


def explore_with_provider(
    provider: ReasoningProvider,
    *,
    goal_contract: Mapping[str, Any],
    ocean_map: Mapping[str, Any],
    constraints: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Invoke a configured provider and validate its output as proposals only.

    Provider invocation may perform external computation/network activity
    depending on the supplied adapter. This package does not configure a
    provider or grant permission to access external systems.
    """
    provider_id = getattr(provider, "provider_id", None)
    if not _nonempty(provider_id):
        return {
            "status": "BLOCKED",
            "errors": ["reasoning provider must expose a non-empty provider_id"],
            "routes": [],
            "approval_status": "proposal_only",
            "authorization_granted": False,
            "execution_performed": False,
        }
    if not callable(getattr(provider, "propose_routes", None)):
        return {
            "status": "BLOCKED",
            "errors": ["reasoning provider must implement propose_routes(request)"],
            "routes": [],
            "approval_status": "proposal_only",
            "authorization_granted": False,
            "execution_performed": False,
        }

    request = prepare_reasoning_request(
        goal_contract=goal_contract,
        ocean_map=ocean_map,
        constraints=constraints,
    )
    try:
        raw_response = provider.propose_routes(deepcopy(request))
    except Exception as exc:
        return {
            "status": "PROVIDER_ERROR",
            "errors": [f"provider invocation failed: {type(exc).__name__}"],
            "routes": [],
            "approval_status": "proposal_only",
            "authorization_granted": False,
            "execution_performed": False,
        }

    if not isinstance(raw_response, Mapping):
        return {
            "status": "BLOCKED",
            "errors": ["provider response must be an object"],
            "routes": [],
            "approval_status": "proposal_only",
            "authorization_granted": False,
            "execution_performed": False,
        }
    response = dict(raw_response)
    response_provider_id = response.get("provider_id")
    if response_provider_id is None:
        response["provider_id"] = provider_id
    elif response_provider_id != provider_id:
        return {
            "status": "BLOCKED",
            "errors": ["provider_id in response does not match the invoked provider"],
            "routes": [],
            "approval_status": "proposal_only",
            "authorization_granted": False,
            "execution_performed": False,
        }

    validation = validate_reasoning_response(response, constraints)
    return {
        "request": request,
        "provider_response": response,
        "validation": validation,
        **validation,
    }
