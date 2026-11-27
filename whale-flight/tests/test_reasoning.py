import unittest

from whale_flight.reasoning import prepare_reasoning_request, validate_reasoning_response


class ReasoningBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.constraints = [
            {"id": "C1", "class": "C1", "statement": "Physical invariant", "evidence": []},
            {"id": "C2", "class": "C2", "statement": "Mandatory authorization", "evidence": []},
            {"id": "C3", "class": "C5", "statement": "Compute capacity", "evidence": []},
        ]

    def test_request_carries_goal_ocean_and_hard_constraints(self):
        request = prepare_reasoning_request(
            goal_contract={"goal": "Preserve service availability"},
            ocean_map={"blockage": "Capacity"},
            constraints=self.constraints,
        )
        self.assertEqual(request["request_type"], "WFE_ROUTE_EXPLORATION")
        self.assertEqual(
            {item["id"] for item in request["non_bypassable_constraints"]},
            {"C1", "C2"},
        )
        self.assertTrue(any("Never bypass C1" in item for item in request["instructions"]))

    def test_reasoner_response_is_proposal_not_authorization(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Tune workload",
                "constraint_ids": ["C3"], "assumptions": [], "evidence": [],
                "risks": ["Capacity contention"], "violates_constraints": [],
            }],
            "uncertainties": [],
            "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["approval_status"], "proposal_only")
        self.assertFalse(result["authorization_granted"])
        self.assertFalse(result["execution_performed"])

    def test_c2_violation_is_rejected(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R2", "strategy": "ROUTE_AROUND", "description": "Bypass permission",
                "constraint_ids": ["C2"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": ["C2"],
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(any("C1/C2" in error for error in result["errors"]))

    def test_no_feasible_route_must_be_explained(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider", "routes": [],
            "uncertainties": ["Missing authority"], "no_feasible_route": True,
            "no_feasible_route_rationale": "No route satisfies the required authorization boundary",
        }, self.constraints)
        self.assertEqual(result["status"], "PASS")

    def test_missing_provider_provenance_blocks(self):
        result = validate_reasoning_response({
            "routes": [], "uncertainties": [], "no_feasible_route": True,
            "no_feasible_route_rationale": "No feasible route",
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_no_route_flag_cannot_conflict_with_candidate_routes(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["C3"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [],
            }],
            "uncertainties": [], "no_feasible_route": True,
            "no_feasible_route_rationale": "No route",
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
