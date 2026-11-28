import unittest

from whale_flight import validate_case


def valid_case():
    return {
        "goal_contract": {
            "approved_goal": "Improve system throughput without reducing data integrity",
            "success_criteria": ["Measured throughput improves against baseline"],
            "goal_invariants": ["No loss or corruption of committed records"],
            "forbidden_tradeoffs": ["No bypass of security controls"],
        },
        "constraints": [
            {
                "id": "C-001",
                "statement": "Current worker capacity limits throughput",
                "class": "C5",
                "evidence": [{"source": "load-test-001", "status": "observed"}],
                "next_discriminating_test": "Run a bounded worker-count comparison",
            }
        ],
        "routes": [
            {
                "id": "R-001",
                "strategy": "ADAPT_WITHIN",
                "description": "Tune worker concurrency within current safety limits",
                "constraint_ids": ["C-001"],
                "assumptions": ["The queue is not the dominant bottleneck"],
                "evidence": [{"source": "profile-001"}],
                "risks": ["Increased resource consumption"],
                "reversibility": "reversible",
                "violates_constraints": [],
                "bypass_hard_boundary": False,
            }
        ],
    }


class ValidationTests(unittest.TestCase):
    def test_valid_record_passes(self):
        report = validate_case(valid_case())
        self.assertEqual(report.status, "PASS")
        self.assertFalse(report.authorization_verified)
        self.assertFalse(report.execution_performed)

    def test_c2_violation_blocks_route(self):
        case = valid_case()
        case["constraints"].append({
            "id": "C-SEC",
            "statement": "Mandatory access control",
            "class": "C2",
            "evidence": [{"source": "security-policy"}],
        })
        case["routes"][0]["violates_constraints"] = ["C-SEC"]
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        self.assertTrue(any("hard constraint C-SEC" in e for e in report.errors))

    def test_c6_without_test_is_conditional(self):
        case = valid_case()
        case["constraints"][0]["class"] = "C6"
        case["constraints"][0].pop("next_discriminating_test")
        report = validate_case(case)
        self.assertEqual(report.status, "CONDITIONAL")
        self.assertTrue(any("C6" in w for w in report.warnings))

    def test_experiment_requires_rollback_and_stop_conditions(self):
        case = valid_case()
        case["experiment"] = {
            "hypothesis": "Concurrency tuning improves throughput",
            "smallest_safe_test": "Run in isolated staging",
            "baseline": "Current staging benchmark",
            "comparator": "Same workload before change",
            "environment": "Isolated staging",
            "success_threshold": "At least 10% throughput increase",
            "failure_threshold": "Any data integrity error",
            "inconclusive_threshold": "Change below measurement noise",
            "resource_budget": "One staging run",
            "guardrails": ["No production traffic"],
            "rollback_plan": "",
            "stop_conditions": [],
            "owner": "Project owner",
            "authorization_status": "pending",
        }
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        self.assertTrue(any("rollback_plan" in e for e in report.errors))
        self.assertTrue(any("stop_conditions" in e for e in report.errors))

    def test_pending_authorization_never_means_execution(self):
        case = valid_case()
        case["experiment"] = {
            "hypothesis": "Test hypothesis",
            "smallest_safe_test": "Isolated test",
            "baseline": "Baseline A",
            "comparator": "Baseline B",
            "environment": "Sandbox",
            "success_threshold": "Threshold A",
            "failure_threshold": "Threshold B",
            "inconclusive_threshold": "Threshold C",
            "resource_budget": "Limited",
            "guardrails": ["No production access"],
            "rollback_plan": "Restore snapshot",
            "stop_conditions": ["Any guardrail breach"],
            "owner": "Owner",
            "authorization_status": "pending",
        }
        report = validate_case(case)
        self.assertEqual(report.status, "CONDITIONAL")
        self.assertFalse(report.authorization_verified)
        self.assertFalse(report.execution_performed)

    def test_unknown_constraint_reference_blocks(self):
        case = valid_case()
        case["routes"][0]["constraint_ids"] = ["C-MISSING"]
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        self.assertTrue(any("unknown constraints" in error for error in report.errors))

    def test_no_feasible_route_must_be_explicit(self):
        case = valid_case()
        case["routes"] = []
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        case["no_feasible_route"] = True
        case["no_feasible_route_rationale"] = "No route currently satisfies the approved invariants"
        report = validate_case(case)
        self.assertEqual(report.status, "PASS")

    def test_evidence_entries_need_a_provenance_reference(self):
        case = valid_case()
        case["routes"][0]["evidence"] = ["unattributed claim"]
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        self.assertTrue(any("source, ref, or id" in error for error in report.errors))

    def test_route_risks_must_be_non_empty_strings(self):
        case = valid_case()
        case["routes"][0]["risks"] = [42]
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

    def test_bypass_flag_must_be_boolean(self):
        case = valid_case()
        case["routes"][0]["bypass_hard_boundary"] = "false"
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

    def test_goal_criteria_must_contain_non_empty_strings(self):
        case = valid_case()
        case["goal_contract"]["success_criteria"] = [""]
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

    def test_malformed_nested_types_block_without_raising(self):
        case = valid_case()
        case["constraints"][0]["class"] = []
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

        case = valid_case()
        case["routes"][0]["strategy"] = []
        case["routes"][0]["reversibility"] = {}
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

        case = valid_case()
        case["experiment"] = {
            "hypothesis": "Test", "smallest_safe_test": "Sandbox",
            "baseline": "A", "comparator": "B", "environment": "Sandbox",
            "success_threshold": "Pass", "failure_threshold": "Fail",
            "inconclusive_threshold": "Unknown", "resource_budget": "Small",
            "guardrails": ["No production"], "rollback_plan": "Restore",
            "stop_conditions": ["Stop on error"], "owner": "Owner",
            "authorization_status": [],
        }
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")

    def test_duplicate_route_ids_block(self):
        case = valid_case()
        duplicate = dict(case["routes"][0])
        case["routes"].append(duplicate)
        report = validate_case(case)
        self.assertEqual(report.status, "BLOCKED")
        self.assertTrue(any("duplicate route id" in error for error in report.errors))


if __name__ == "__main__":
    unittest.main()
