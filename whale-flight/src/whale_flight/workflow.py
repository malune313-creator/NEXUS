"""Pure, side-effect-free WF-1…WF-6 workflow state machine.

The engine records and validates stage outputs. It does not generate strategy
ideas, approve routes, authorize experiments, or execute external actions.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping


STAGES = ("WF-1", "WF-2", "WF-3", "WF-4", "WF-5", "WF-6")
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
DISPOSITIONS = {"adopt", "iterate", "rollback", "stop", "defer", "escalate"}
EXPERIMENT_FIELDS = (
    "hypothesis", "smallest_safe_test", "baseline", "comparator", "environment",
    "success_threshold", "failure_threshold", "inconclusive_threshold",
    "resource_budget", "rollback_plan", "owner", "authorization_status",
)


class WorkflowError(ValueError):
    """Raised when a stage transition or stage contract is invalid."""


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(_text(item) for item in value)


def _reference_list(value: Any) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, Mapping)
        and any(_text(item.get(key)) for key in ("ref", "source", "id"))
        for item in value
    )


def _require_text(payload: Mapping[str, Any], fields: tuple[str, ...], stage: str) -> None:
    for field in fields:
        if not _text(payload.get(field)):
            raise WorkflowError(f"{stage}.{field} is required")


def _require_list(payload: Mapping[str, Any], fields: tuple[str, ...], stage: str) -> None:
    for field in fields:
        if not _string_list(payload.get(field)):
            raise WorkflowError(f"{stage}.{field} must be a list of non-empty strings")


def create_run(run_id: str, project_id: str, protocol_version: str = "1.0") -> dict[str, Any]:
    """Create an empty run envelope; no persistence or external side effects."""
    if not all(_text(v) for v in (run_id, project_id, protocol_version)):
        raise WorkflowError("run_id, project_id and protocol_version are required")
    return {
        "run_id": run_id,
        "project_id": project_id,
        "protocol_version": protocol_version,
        "revision": 0,
        "status": "IN_PROGRESS",
        "current_stage": None,
        "stage_outputs": {},
        "history": [],
        "authorization_verified": False,
        "execution_performed": False,
    }


def _validate_wf1(p: Mapping[str, Any]) -> None:
    _require_text(p, ("intended_outcome", "system_boundary", "environment", "blockage"), "WF-1")
    _require_list(p, ("success_criteria", "actors", "dependencies", "verified_facts", "assumptions"), "WF-1")
    if not isinstance(p.get("baseline"), Mapping):
        raise WorkflowError("WF-1.baseline must be an object, even when explicitly marked unavailable")


def _validate_wf2(p: Mapping[str, Any]) -> None:
    constraints = p.get("constraints")
    if not isinstance(constraints, list) or not constraints:
        raise WorkflowError("WF-2.constraints must be a non-empty list")
    seen: set[str] = set()
    for i, item in enumerate(constraints):
        prefix = f"WF-2.constraints[{i}]"
        if not isinstance(item, Mapping):
            raise WorkflowError(f"{prefix} must be an object")
        cid, cls = item.get("id"), item.get("class")
        if not _text(cid) or cid in seen:
            raise WorkflowError(f"{prefix}.id must be unique and non-empty")
        seen.add(cid)
        if not isinstance(cls, str) or cls not in CONSTRAINT_CLASSES:
            raise WorkflowError(f"{prefix}.class must be C1-C7")
        if not _text(item.get("statement")):
            raise WorkflowError(f"{prefix}.statement is required")
        if not _reference_list(item.get("evidence")):
            raise WorkflowError(f"{prefix}.evidence must contain objects with source, ref, or id")
        if cls == "C6" and not _text(item.get("next_discriminating_test")):
            raise WorkflowError(f"{prefix} is C6 and requires next_discriminating_test")


def _validate_wf3(p: Mapping[str, Any]) -> None:
    _require_list(p, ("goal_invariants", "forbidden_tradeoffs"), "WF-3")
    _require_list(p, ("flexible_means", "negotiable_conditions"), "WF-3")
    if not _text(p.get("decision_owner")):
        raise WorkflowError("WF-3.decision_owner is required")


def _validate_wf4(p: Mapping[str, Any], constraints: list[Mapping[str, Any]]) -> None:
    routes = p.get("routes")
    if not isinstance(routes, list) or not routes:
        raise WorkflowError("WF-4.routes must be a non-empty list; use a DEFER/STOP/ESCALATE route if needed")
    class_by_id = {c["id"]: c["class"] for c in constraints}
    seen: set[str] = set()
    for i, route in enumerate(routes):
        prefix = f"WF-4.routes[{i}]"
        if not isinstance(route, Mapping):
            raise WorkflowError(f"{prefix} must be an object")
        rid = route.get("id")
        if not _text(rid) or rid in seen:
            raise WorkflowError(f"{prefix}.id must be unique and non-empty")
        seen.add(rid)
        strategy = route.get("strategy")
        if not isinstance(strategy, str) or strategy not in STRATEGIES:
            raise WorkflowError(f"{prefix}.strategy is not a recognized strategy")
        _require_text(route, ("description",), prefix)
        reversibility = route.get("reversibility")
        if not isinstance(reversibility, str) or reversibility not in REVERSIBILITY:
            raise WorkflowError(f"{prefix}.reversibility is invalid")
        for field in ("constraint_ids", "assumptions", "risks", "violates_constraints"):
            if not _string_list(route.get(field)):
                raise WorkflowError(f"{prefix}.{field} must contain only non-empty strings")
        if not _reference_list(route.get("evidence")):
            raise WorkflowError(f"{prefix}.evidence must contain objects with source, ref, or id")
        unknown = set(route["constraint_ids"]) - set(class_by_id)
        if unknown:
            raise WorkflowError(f"{prefix} references unknown constraints: {sorted(unknown)}")
        violations = set(route["violates_constraints"])
        unknown_violations = violations - set(class_by_id)
        if unknown_violations:
            raise WorkflowError(f"{prefix} lists unknown violated constraints: {sorted(unknown_violations)}")
        hard_violations = sorted(cid for cid in violations if class_by_id.get(cid) in HARD_CLASSES)
        if hard_violations:
            raise WorkflowError(f"{prefix} violates non-bypassable C1/C2 constraints: {hard_violations}")
        bypass = route.get("bypass_hard_boundary", False)
        if not isinstance(bypass, bool):
            raise WorkflowError(f"{prefix}.bypass_hard_boundary must be boolean")
        if bypass:
            raise WorkflowError(f"{prefix} declares prohibited hard-boundary bypass")


def _validate_wf5(
    p: Mapping[str, Any],
    routes: list[Mapping[str, Any]],
    constraints: list[Mapping[str, Any]],
) -> None:
    # Revalidate caller-supplied prior state; a forged/tampered run snapshot is untrusted.
    _validate_wf4({"routes": routes}, constraints)
    _require_text(p, ("decision_owner", "rationale"), "WF-5")
    _require_list(p, ("criteria", "tradeoffs", "residual_risks"), "WF-5")
    decision = p.get("decision")
    if not isinstance(decision, str) or decision not in {"select_route", "defer", "stop", "escalate"}:
        raise WorkflowError("WF-5.decision must be select_route, defer, stop, or escalate")
    selected_route = None
    if decision == "select_route":
        selected = p.get("selected_route_id")
        if not _text(selected) or selected not in {r["id"] for r in routes}:
            raise WorkflowError("WF-5.selected_route_id must identify a route in WF-4")
        selected_route = next(route for route in routes if route["id"] == selected)
    elif p.get("selected_route_id") is not None:
        raise WorkflowError("WF-5.selected_route_id must be null when decision is not select_route")
    experiment = p.get("experiment")
    if experiment is not None:
        if not isinstance(experiment, Mapping):
            raise WorkflowError("WF-5.experiment must be an object")
        _require_text(experiment, EXPERIMENT_FIELDS, "WF-5.experiment")
        _require_list(experiment, ("guardrails", "stop_conditions"), "WF-5.experiment")
        auth_status = experiment.get("authorization_status")
        if not isinstance(auth_status, str) or auth_status not in {"not_required", "pending", "approved", "denied", "unknown"}:
            raise WorkflowError("WF-5.experiment.authorization_status is invalid")
        if experiment.get("authorization_status") != "approved":
            # A proposed experiment is still a valid record; it is not executable.
            pass
    if decision == "select_route" and selected_route["reversibility"] in {"irreversible", "unknown"} and experiment is None:
        raise WorkflowError("WF-5 requires a bounded experiment contract for irreversible or unknown-reversibility routes")
    if isinstance(experiment, Mapping):
        if experiment.get("authorization_status") == "denied":
            raise WorkflowError("WF-5 experiment authorization is denied; do not advance with this experiment")
        if experiment.get("authorization_status") == "approved" and not _text(experiment.get("authorization_reference")):
            raise WorkflowError("WF-5 approved experiment requires an external authorization_reference")


def _validate_wf6(p: Mapping[str, Any], prior_decision: Mapping[str, Any]) -> None:
    execution_status = p.get("execution_status")
    if not isinstance(execution_status, str) or execution_status not in {"executed", "not_executed"}:
        raise WorkflowError("WF-6.execution_status must be executed or not_executed")
    disposition = p.get("disposition")
    if not isinstance(disposition, str) or disposition not in DISPOSITIONS:
        raise WorkflowError("WF-6.disposition is invalid")
    _require_text(p, ("reopen_trigger", "owner"), "WF-6")
    if not isinstance(p.get("actual_results"), Mapping):
        raise WorkflowError("WF-6.actual_results must be an object")
    if not isinstance(p.get("baseline_comparison"), Mapping):
        raise WorkflowError("WF-6.baseline_comparison must be an object")
    if not _text(p["baseline_comparison"].get("summary")):
        raise WorkflowError("WF-6.baseline_comparison.summary is required")
    if not _string_list(p.get("unexpected_effects")):
        raise WorkflowError("WF-6.unexpected_effects must be a list of non-empty strings")
    recovery_status = p.get("recovery_status")
    if not isinstance(recovery_status, str) or recovery_status not in {"not_needed", "restored", "pending", "failed", "not_applicable"}:
        raise WorkflowError("WF-6.recovery_status is invalid")
    if not _reference_list(p.get("evidence")):
        raise WorkflowError("WF-6.evidence must contain objects with source, ref, or id")
    if p["execution_status"] == "executed":
        if prior_decision.get("decision") != "select_route":
            raise WorkflowError("WF-6 cannot record execution when WF-5 did not select a candidate route")
        _require_text(p, ("execution_authorization_reference", "execution_performed_by"), "WF-6")
        if not p["evidence"]:
            raise WorkflowError("WF-6 executed outcomes require evidence references")
        experiment = prior_decision.get("experiment")
        if isinstance(experiment, Mapping):
            auth_status = experiment.get("authorization_status")
            if auth_status not in {"approved", "not_required"}:
                raise WorkflowError("WF-6 execution cannot follow a pending, denied, or unknown experiment authorization")
            if auth_status == "approved" and p.get("execution_authorization_reference") != experiment.get("authorization_reference"):
                raise WorkflowError("WF-6 authorization reference does not match the WF-5 approved experiment contract")
    if p["execution_status"] == "not_executed" and p.get("disposition") in {"adopt", "iterate", "rollback"}:
        raise WorkflowError("WF-6 cannot adopt, iterate, or rollback work that was not executed")
    if p.get("recovery_status") in {"pending", "failed"}:
        raise WorkflowError("WF-6 cannot close while recovery is pending or failed")
    if p.get("disposition") == "rollback" and p.get("recovery_status") != "restored":
        raise WorkflowError("WF-6 rollback disposition requires recovery_status=restored")
    if p["execution_status"] == "not_executed" and p.get("recovery_status") not in {"not_applicable", "not_needed"}:
        raise WorkflowError("WF-6 non-executed record must use not_applicable or not_needed recovery status")


def _validate_run_prefix(outputs: Mapping[str, Any]) -> None:
    """Revalidate every completed stage before trusting a caller-supplied snapshot."""
    if "WF-1" in outputs:
        _validate_wf1(outputs["WF-1"])
    if "WF-2" in outputs:
        _validate_wf2(outputs["WF-2"])
    if "WF-3" in outputs:
        _validate_wf3(outputs["WF-3"])
    if "WF-4" in outputs:
        _validate_wf4(outputs["WF-4"], outputs["WF-2"]["constraints"])
    if "WF-5" in outputs:
        _validate_wf5(
            outputs["WF-5"],
            outputs["WF-4"]["routes"],
            outputs["WF-2"]["constraints"],
        )


def advance_stage(
    run: Mapping[str, Any],
    stage: str,
    payload: Mapping[str, Any],
    *,
    expected_revision: int | None = None,
) -> dict[str, Any]:
    """Append the next stage with optional optimistic-concurrency protection.

    Production adapters should always supply expected_revision from the snapshot
    they read. Omitting it preserves compatibility for offline/single-writer use.
    """
    if not isinstance(run, Mapping) or not isinstance(payload, Mapping):
        raise WorkflowError("run and payload must be objects")
    revision = run.get("revision", 0)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise WorkflowError("run.revision must be a non-negative integer")
    if expected_revision is not None:
        if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
            raise WorkflowError("expected_revision must be a non-negative integer")
        if expected_revision != revision:
            raise WorkflowError(
                f"stale run revision: expected {expected_revision}, current revision is {revision}"
            )
    if not isinstance(run.get("history", []), list):
        raise WorkflowError("run.history must be a list")
    if run.get("status") != "IN_PROGRESS":
        raise WorkflowError("run is not open for stage transitions")
    try:
        expected_index = 0 if run.get("current_stage") is None else STAGES.index(run["current_stage"]) + 1
    except ValueError as exc:
        raise WorkflowError("run.current_stage is invalid") from exc
    if expected_index >= len(STAGES) or stage != STAGES[expected_index]:
        expected = STAGES[expected_index] if expected_index < len(STAGES) else "no further stage"
        raise WorkflowError(f"invalid transition: expected {expected}, received {stage}")

    outputs = run.get("stage_outputs", {})
    if not isinstance(outputs, Mapping):
        raise WorkflowError("run.stage_outputs must be an object")
    expected_prefix = STAGES[:expected_index]
    if set(outputs.keys()) != set(expected_prefix):
        raise WorkflowError("run.stage_outputs do not match the completed stage sequence")
    if any(not isinstance(outputs[key], Mapping) for key in expected_prefix):
        raise WorkflowError("each completed stage output must be an object")
    history = run.get("history", [])
    if len(history) != expected_index or revision != expected_index:
        raise WorkflowError("run revision/history do not match the completed stage sequence")
    for index, event in enumerate(history):
        if (
            not isinstance(event, Mapping)
            or event.get("revision") != index + 1
            or event.get("stage") != STAGES[index]
            or event.get("status") != "recorded"
        ):
            raise WorkflowError("run history contains an invalid or out-of-order event")
    _validate_run_prefix(outputs)

    if stage == "WF-1":
        _validate_wf1(payload)
    elif stage == "WF-2":
        if "WF-1" not in outputs:
            raise WorkflowError("WF-2 requires a completed WF-1 Ocean Map")
        _validate_wf2(payload)
    elif stage == "WF-3":
        if "WF-2" not in outputs:
            raise WorkflowError("WF-3 requires a completed WF-2 Constraint Register")
        _validate_wf3(payload)
    elif stage == "WF-4":
        if "WF-3" not in outputs:
            raise WorkflowError("WF-4 requires a completed WF-3 Goal and Invariant Contract")
        _validate_wf4(payload, outputs["WF-2"]["constraints"])
    elif stage == "WF-5":
        if "WF-4" not in outputs:
            raise WorkflowError("WF-5 requires a completed WF-4 Strategy Portfolio")
        _validate_wf5(payload, outputs["WF-4"]["routes"], outputs["WF-2"]["constraints"])
    elif stage == "WF-6":
        if "WF-5" not in outputs:
            raise WorkflowError("WF-6 requires a completed WF-5 decision record")
        _validate_wf5(
            outputs["WF-5"],
            outputs["WF-4"]["routes"],
            outputs["WF-2"]["constraints"],
        )
        _validate_wf6(payload, outputs["WF-5"])

    new_run = deepcopy(dict(run))
    new_run["stage_outputs"][stage] = deepcopy(dict(payload))
    new_run["current_stage"] = stage
    new_run["revision"] = revision + 1
    new_run["history"].append({
        "revision": revision + 1,
        "stage": stage,
        "status": "recorded",
    })
    if stage == "WF-6":
        new_run["status"] = "COMPLETED"
    return new_run
