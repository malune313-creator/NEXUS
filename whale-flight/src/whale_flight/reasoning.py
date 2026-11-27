"""Pluggable reasoning boundary for WHALE FLIGHT.

Reasoning providers may be model-based, rule-based, or human-assisted. Their
outputs are untrusted candidate proposals and must pass deterministic checks.
This module deliberately ships no network client and invokes no provider.
"""
from __future__ import annotations

from typing import Any, Mapping, Protocol, Sequence

from .exploration import suggest_strategy_families
from .workflow import STRATEGIES, WorkflowError


class ReasoningProvider(Protocol):
    """Minimal adapter contract for an external or local reasoning provider."""

    provider_id: str

    def propose_routes(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        """Return candidate routes and uncertainties; do not execute anything."""
        ...


def prepare_reasoning_request(
    *,
    goal_contract: Mapping[str, Any],
    ocean_map: Mapping[str, Any],
    constraints: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build a provenance-preserving request for a pluggable reasoner."""
    if not isinstance(goal_contract, Mapping) or not isinstance(ocean_map, Mapping):
        raise WorkflowError("goal_contract and ocean_map must be objects")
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
            "Do not authorize, execute, or claim approval for any route or experiment.",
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
    warnings: list[str] = []
    if not isinstance(response, Mapping):
        return {"status": "BLOCKED", "errors": ["response must be an object"], "warnings": [], "routes": []}

    provider_id = response.get("provider_id")
    if not isinstance(provider_id, str) or not provider_id.strip():
        errors.append("provider_id is required for provenance")

    class_by_id = {c.get("id"): c.get("class") for c in constraints if isinstance(c, Mapping)}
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
        rid = route.get("id")
        if not isinstance(rid, str) or not rid.strip() or rid in seen:
            errors.append(f"{prefix}.id must be unique and non-empty")
            continue
        seen.add(rid)
        strategy = route.get("strategy")
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            errors.append(f"{prefix}.strategy is invalid")
        if not isinstance(route.get("description"), str) or not route["description"].strip():
            errors.append(f"{prefix}.description is required")
        for field in ("constraint_ids", "assumptions", "evidence", "risks", "violates_constraints"):
            if not isinstance(route.get(field), list):
                errors.append(f"{prefix}.{field} must be a list")
        if errors and any(error.startswith(prefix) for error in errors):
            continue
        if not all(isinstance(cid, str) and cid in class_by_id for cid in route["constraint_ids"]):
            errors.append(f"{prefix}.constraint_ids contains unknown references")
        violations = route["violates_constraints"]
        if not all(isinstance(cid, str) and cid in class_by_id for cid in violations):
            errors.append(f"{prefix}.violates_constraints contains unknown references")
        else:
            hard = [cid for cid in violations if class_by_id[cid] in {"C1", "C2"}]
            if hard:
                errors.append(f"{prefix} violates non-bypassable C1/C2 constraints: {hard}")
        if route.get("bypass_hard_boundary") is True:
            errors.append(f"{prefix} declares prohibited hard-boundary bypass")

    no_route = response.get("no_feasible_route", False)
    if not isinstance(no_route, bool):
        errors.append("no_feasible_route must be boolean")
    if no_route and (not isinstance(response.get("no_feasible_route_rationale"), str) or not response["no_feasible_route_rationale"].strip()):
        errors.append("no_feasible_route_rationale is required when no_feasible_route is true")
    if no_route and routes:
        errors.append("no_feasible_route=true conflicts with a non-empty candidate route list")
    if not routes and not no_route:
        errors.append("provide candidate routes or explicitly report no_feasible_route")
    uncertainties = response.get("uncertainties", [])
    if not isinstance(uncertainties, list):
        errors.append("uncertainties must be a list")
    if not provider_id:
        warnings.append("provider provenance is missing")
    return {
        "status": "BLOCKED" if errors else ("CONDITIONAL" if warnings else "PASS"),
        "errors": errors,
        "warnings": warnings,
        "routes": [dict(route) for route in routes if isinstance(route, Mapping)],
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
    if not isinstance(provider_id, str) or not provider_id.strip():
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
        raw_response = provider.propose_routes(request)
    except Exception as exc:  # provider failures are contained as a failed proposal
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
