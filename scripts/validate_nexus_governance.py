#!/usr/bin/env python3
"""Validate the NEXUS completion-record contract and its fail-closed invariants."""

from __future__ import annotations

import copy
import json
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "completion-record.schema.json"


def valid_complete_record() -> dict:
    return {
        "record_version": "1.0.0",
        "work_item_id": "NXS-EXAMPLE-001",
        "title": "Example verified work item",
        "parent_project_id": "NEXUS",
        "owner": "project-owner",
        "revision": "1",
        "branch": "feature/example",
        "commit": "0123456789abcdef0123456789abcdef01234567",
        "status": "COMPLETE_VERIFIED",
        "scope": {"included": ["Defined behavior"], "excluded": [], "assumptions": []},
        "acceptance_criteria": [
            {
                "criterion_id": "AC-1",
                "description": "The scoped behavior is verified.",
                "result": "PASS",
                "evidence_ids": ["EV-1"],
            }
        ],
        "evidence": [
            {
                "evidence_id": "EV-1",
                "claim": "The contract test passed on the candidate commit.",
                "type": "TEST_RUN",
                "reference": "https://example.invalid/evidence/1",
                "commit": "0123456789abcdef0123456789abcdef01234567",
                "command": "python -m unittest",
                "environment": "Python 3.11",
                "result": "PASS",
                "captured_at": "2026-11-28T13:00:00Z",
                "producer": "CI",
                "reviewer": None,
                "integrity_sha256": None,
                "limitations": ["Does not prove production behavior."],
            }
        ],
        "residual_risks": [],
        "blockers": [],
        "approvals": [],
        "reopening_triggers": ["A material requirement or dependency changes."],
        "defense_summary": "The criterion is linked to a test on the exact candidate commit.",
        "updated_at": "2026-11-28T13:05:00Z",
    }


def validate_record(record: dict, validator: Draft202012Validator) -> None:
    validator.validate(record)
    timestamps = [record["updated_at"]]
    timestamps.extend(item["captured_at"] for item in record.get("evidence", []))
    timestamps.extend(item["recorded_at"] for item in record.get("approvals", []))
    for value in timestamps:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(f"Timestamp must include a timezone: {value}")

    evidence_ids = [item["evidence_id"] for item in record.get("evidence", [])]
    criterion_ids = [item["criterion_id"] for item in record.get("acceptance_criteria", [])]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValueError("Evidence IDs must be unique.")
    if len(criterion_ids) != len(set(criterion_ids)):
        raise ValueError("Acceptance criterion IDs must be unique.")
    known_evidence = set(evidence_ids)
    referenced_evidence = {
        evidence_id
        for criterion in record.get("acceptance_criteria", [])
        for evidence_id in criterion.get("evidence_ids", [])
    }
    dangling = referenced_evidence - known_evidence
    if dangling:
        raise ValueError(f"Acceptance criteria reference unknown evidence IDs: {sorted(dangling)}")


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    baseline = valid_complete_record()
    validate_record(baseline, validator)

    invalid_cases: list[tuple[str, dict]] = []

    missing_evidence = copy.deepcopy(baseline)
    missing_evidence["evidence"] = []
    invalid_cases.append(("complete record without evidence", missing_evidence))

    unlinked_criterion = copy.deepcopy(baseline)
    unlinked_criterion["acceptance_criteria"][0]["evidence_ids"] = []
    invalid_cases.append(("PASS criterion without evidence link", unlinked_criterion))

    failed_criterion = copy.deepcopy(baseline)
    failed_criterion["acceptance_criteria"][0]["result"] = "FAIL"
    invalid_cases.append(("complete record with failed criterion", failed_criterion))

    unresolved_blocker = copy.deepcopy(baseline)
    unresolved_blocker["blockers"] = [
        {
            "blocker_id": "BL-1",
            "description": "An external approval is missing.",
            "dependency_owner": "provider",
            "unblocking_action": "Obtain written approval.",
        }
    ]
    invalid_cases.append(("complete record with blocker", unresolved_blocker))

    blocking_risk = copy.deepcopy(baseline)
    blocking_risk["residual_risks"] = [
        {
            "risk_id": "R-1",
            "description": "Unmitigated critical risk.",
            "severity": "CRITICAL",
            "owner": "security-owner",
            "disposition": "BLOCKING",
        }
    ]
    invalid_cases.append(("complete record with blocking risk", blocking_risk))

    malformed_timestamp = copy.deepcopy(baseline)
    malformed_timestamp["updated_at"] = "not-a-timestamp"
    invalid_cases.append(("invalid date-time", malformed_timestamp))

    dangling_evidence = copy.deepcopy(baseline)
    dangling_evidence["acceptance_criteria"][0]["evidence_ids"] = ["EV-MISSING"]
    invalid_cases.append(("criterion referencing missing evidence", dangling_evidence))

    duplicate_evidence = copy.deepcopy(baseline)
    duplicate_evidence["evidence"].append(copy.deepcopy(duplicate_evidence["evidence"][0]))
    invalid_cases.append(("duplicate evidence identifier", duplicate_evidence))

    accepted_without_approval = copy.deepcopy(baseline)
    accepted_without_approval["status"] = "ACCEPTED_RELEASED"
    invalid_cases.append(("accepted/released without approval", accepted_without_approval))

    for label, record in invalid_cases:
        try:
            validate_record(record, validator)
        except (ValidationError, ValueError, TypeError):
            continue
        raise AssertionError(f"Schema incorrectly accepted: {label}")

    print(f"PASS: Draft 2020-12 schema meta-validation")
    print(f"PASS: valid COMPLETE_VERIFIED record")
    print(f"PASS: {len(invalid_cases)}/{len(invalid_cases)} invalid completion claims rejected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
