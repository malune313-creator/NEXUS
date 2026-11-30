import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from whale_flight.workflow import advance_stage, create_run


ROOT = Path(__file__).resolve().parents[1]


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads((ROOT / "schemas" / "case.schema.json").read_text(encoding="utf-8"))
        self.validator = Draft202012Validator(self.schema)
        self.run_schema = json.loads((ROOT / "schemas" / "run.schema.json").read_text(encoding="utf-8"))
        self.run_validator = Draft202012Validator(self.run_schema)

    def test_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(self.schema)

    def test_minimal_example_conforms_to_schema(self):
        example = json.loads((ROOT / "examples" / "minimal_case.json").read_text(encoding="utf-8"))
        self.assertEqual(list(self.validator.iter_errors(example)), [])

    def test_empty_routes_require_explicit_no_feasible_route(self):
        example = json.loads((ROOT / "examples" / "minimal_case.json").read_text(encoding="utf-8"))
        example["routes"] = []
        self.assertTrue(list(self.validator.iter_errors(example)))
        example["no_feasible_route"] = True
        example["no_feasible_route_rationale"] = "No compliant route is currently supported."
        self.assertEqual(list(self.validator.iter_errors(example)), [])

    def test_run_schema_is_valid_draft_2020_12(self):
        Draft202012Validator.check_schema(self.run_schema)

    def test_new_run_conforms_to_run_schema(self):
        run = create_run("schema-run", "project-1")
        self.assertEqual(list(self.run_validator.iter_errors(run)), [])

    def test_wf1_run_snapshot_conforms_to_run_schema(self):
        run = create_run("schema-run", "project-1")
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Improve reliability", "system_boundary": "Service API",
            "environment": "Isolated staging", "blockage": "Queue saturation",
            "success_criteria": ["Reduce queue latency"], "actors": ["service owner"],
            "dependencies": ["queue"], "verified_facts": ["Queue depth rises under load"],
            "assumptions": ["Worker count is limiting"], "baseline": {"status": "measured"}
        }, expected_revision=0)
        self.assertEqual(list(self.run_validator.iter_errors(run)), [])

    def test_approved_experiment_requires_authorization_reference(self):
        example = json.loads((ROOT / "examples" / "minimal_case.json").read_text(encoding="utf-8"))
        example["experiment"] = {
            "hypothesis": "Test hypothesis", "smallest_safe_test": "Isolated test",
            "baseline": "Baseline", "comparator": "Comparator", "environment": "Sandbox",
            "success_threshold": "Success", "failure_threshold": "Failure",
            "inconclusive_threshold": "Inconclusive", "resource_budget": "One run",
            "guardrails": ["No production access"], "rollback_plan": "Restore snapshot",
            "stop_conditions": ["Any breach"], "owner": "Owner",
            "authorization_status": "approved"
        }
        self.assertTrue(list(self.validator.iter_errors(example)))
        example["experiment"]["authorization_reference"] = "approval-123"
        self.assertEqual(list(self.validator.iter_errors(example)), [])


if __name__ == "__main__":
    unittest.main()
