"""Deterministic validation for WFE records.

This module validates declared structure and explicit hard-boundary conflicts.
It does not verify evidence truth, select a best route, authorize experiments,
or execute external actions.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping


CONSTRAINT_CLASSES = {f"C{i}" for i in range(1, 8)}
HARD_CLASSES = {"C1", "C2"}
STRATEGIES = {
    "ACCEPT_AND_CONTROL",
    "ADAPT_WITHIN",
    "ROUTE_AROUND",
    "TRANSFORM_SYSTEM",
    "CHALLENGE_ASSUMPTION",
    "DEFER_STOP_ESCALATE",
}
REVERSIBILITY = {"reversible", "partially_reversible", "irreversible", "unknown"}
AUTHORIZATION_STATES = {"not_required", "pending", "approved", "denied", "unknown"}
EXPERIMENT_REQUIRED = (
    "hypothesis",
    "smallest_safe_test",
    "baseline",
    "comparator",
    "environment",
    "success_threshold",
    "failure_threshold",
    "inconclusive_threshold",
    "resource_budget",
    "guardrails",
    "rollback_plan",
    "stop_conditions",
    "owner",
    "authorization_status",
)


@dataclass(frozen=True)
class ValidationReport:
    """Result of a structural and declared-boundary validation pass."""

    status: str
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    checked_constraints: int
    checked_routes: int
    experiment_present: bool
    authorization_verified: bool = False
    execution_performed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _list(value: Any) -> bool:
    return isinstance(value, list)


def _string_list(value: Any) -> bool:
    return _list(value) and all(_nonempty(item) for item in value)


def _reference_list(value: Any) -> bool:
    """Evidence entries must identify a source, reference, or stable evidence ID."""
    return _list(value) and all(
        isinstance(item, Mapping)
        and any(_nonempty(item.get(key)) for key in ("source", "ref", "id"))
        for item in value
    )


def validate_case(case: Mapping[str, Any]) -> ValidationReport:
    """Validate a WFE case without making an autonomous route decision.

    Required top-level keys: goal_contract, constraints, routes.
    A route is blocked only when it explicitly declares a hard-boundary
    violation or an unclassified hard-boundary bypass.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(case, Mapping):
        return ValidationReport(
            status="BLOCKED",
            errors=("case must be a mapping/object",),
            warnings=(),
            checked_constraints=0,
            checked_routes=0,
            experiment_present=False,
        )

    goal = case.get("goal_contract")
    if not isinstance(goal, Mapping):
        errors.append("goal_contract must be an object")
        goal = {}
    if not _nonempty(goal.get("approved_goal")):
        errors.append("goal_contract.approved_goal is required")
    for field in ("success_criteria", "goal_invariants", "forbidden_tradeoffs"):
        if not _string_list(goal.get(field)) or not goal.get(field):
            errors.append(f"goal_contract.{field} must be a non-empty list of non-empty strings")

    constraints = case.get("constraints")
    if not _list(constraints):
        errors.append("constraints must be a list")
        constraints = []

    constraint_classes: dict[str, str] = {}
    for index, constraint in enumerate(constraints):
        prefix = f"constraints[{index}]"
        if not isinstance(constraint, Mapping):
            errors.append(f"{prefix} must be an object")
            continue
        cid = constraint.get("id")
        cls = constraint.get("class")
        if not _nonempty(cid):
            errors.append(f"{prefix}.id is required")
        elif cid in constraint_classes:
            errors.append(f"duplicate constraint id: {cid}")
        else:
            if isinstance(cls, str) and cls in CONSTRAINT_CLASSES:
                constraint_classes[cid] = cls
            else:
                errors.append(f"{prefix}.class must be one of C1-C7")
        if not _nonempty(constraint.get("statement")):
            errors.append(f"{prefix}.statement is required")
        evidence = constraint.get("evidence")
        if not _reference_list(evidence):
            errors.append(f"{prefix}.evidence must be a list of objects containing source, ref, or id")
        if cls == "C6" and not _nonempty(constraint.get("next_discriminating_test")):
            warnings.append(f"{prefix} is C6 but has no discriminating test; assumption remains unverified")
        if isinstance(cls, str) and cls in HARD_CLASSES and not _list(evidence):
            warnings.append(f"{prefix} is a hard-boundary record without evidence references")

    routes = case.get("routes")
    if not _list(routes):
        errors.append("routes must be a list")
        routes = []
    no_feasible_route = case.get("no_feasible_route", False)
    if not isinstance(no_feasible_route, bool):
        errors.append("no_feasible_route must be boolean")
    if not routes and no_feasible_route is not True:
        errors.append("empty routes require no_feasible_route=true")
    if no_feasible_route and routes:
        errors.append("no_feasible_route=true conflicts with a non-empty route list")
    if no_feasible_route and not _nonempty(case.get("no_feasible_route_rationale")):
        errors.append("no_feasible_route_rationale is required when no_feasible_route=true")

    route_ids: set[str] = set()
    known_constraint_ids = set(constraint_classes)
    for index, route in enumerate(routes):
        prefix = f"routes[{index}]"
        if not isinstance(route, Mapping):
            errors.append(f"{prefix} must be an object")
            continue
        route_id = route.get("id")
        if not _nonempty(route_id):
            errors.append(f"{prefix}.id is required")
        elif route_id in route_ids:
            errors.append(f"duplicate route id: {route_id}")
        else:
            route_ids.add(route_id)
        strategy = route.get("strategy")
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            errors.append(f"{prefix}.strategy is not a recognized WFE strategy")
        if not _nonempty(route.get("description")):
            errors.append(f"{prefix}.description is required")
        reversibility = route.get("reversibility")
        if not isinstance(reversibility, str) or reversibility not in REVERSIBILITY:
            errors.append(f"{prefix}.reversibility must be one of {sorted(REVERSIBILITY)}")
        for field in ("constraint_ids", "assumptions", "risks"):
            if not _string_list(route.get(field)):
                errors.append(f"{prefix}.{field} must be a list of non-empty strings")
        if not _reference_list(route.get("evidence")):
            errors.append(f"{prefix}.evidence must be a list of objects containing source, ref, or id")
        constraint_refs = route.get("constraint_ids", [])
        if _list(constraint_refs):
            unknown_refs = set(cid for cid in constraint_refs if _nonempty(cid)) - known_constraint_ids
            if unknown_refs:
                errors.append(f"{prefix} references unknown constraints: {sorted(unknown_refs)}")

        bypass_flag = route.get("bypass_hard_boundary", False)
        if not isinstance(bypass_flag, bool):
            errors.append(f"{prefix}.bypass_hard_boundary must be boolean when supplied")
        elif bypass_flag:
            errors.append(f"{prefix} declares bypass_hard_boundary=true; hard-boundary bypass is prohibited")
        violations = route.get("violates_constraints", [])
        if not _list(violations):
            errors.append(f"{prefix}.violates_constraints must be a list")
            violations = []
        for cid in violations:
            if not _nonempty(cid) or cid not in known_constraint_ids:
                errors.append(f"{prefix} lists unknown or invalid violated constraint: {cid}")
                continue
            cls = constraint_classes.get(cid)
            if cls in HARD_CLASSES:
                errors.append(f"{prefix} violates hard constraint {cid} ({cls}); route is prohibited")

    experiment = case.get("experiment")
    experiment_present = experiment is not None
    if experiment_present:
        if not isinstance(experiment, Mapping):
            errors.append("experiment must be an object when supplied")
        else:
            for field in EXPERIMENT_REQUIRED:
                value = experiment.get(field)
                if field in {"guardrails", "stop_conditions"}:
                    if not _string_list(value) or not value:
                        errors.append(f"experiment.{field} must be a non-empty list of non-empty strings")
                elif not _nonempty(value):
                    errors.append(f"experiment.{field} is required")
            auth = experiment.get("authorization_status")
            if not isinstance(auth, str) or auth not in AUTHORIZATION_STATES:
                errors.append("experiment.authorization_status is invalid")
            elif auth == "denied":
                errors.append("experiment authorization is denied; execution must not proceed")
            elif auth in {"pending", "unknown"}:
                warnings.append("experiment is not authorized; this record is a proposal only")
            elif auth == "approved":
                if not _nonempty(experiment.get("authorization_reference")):
                    errors.append("approved experiment requires authorization_reference")
                warnings.append("authorization is recorded as approved but is not independently verified by this validator")

    if errors:
        status = "BLOCKED"
    elif warnings:
        status = "CONDITIONAL"
    else:
        status = "PASS"

    return ValidationReport(
        status=status,
        errors=tuple(errors),
        warnings=tuple(warnings),
        checked_constraints=len(constraints),
        checked_routes=len(routes),
        experiment_present=experiment_present,
        authorization_verified=False,
        execution_performed=False,
    )
