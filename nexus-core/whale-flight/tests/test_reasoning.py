import unittest

from whale_flight.reasoning import explore_with_provider, prepare_reasoning_request, validate_reasoning_response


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
                "reversibility": "reversible",
            }],
            "uncertainties": ["No evidence has been collected for this candidate yet"],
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
                "reversibility": "reversible",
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
                "reversibility": "reversible",
            }],
            "uncertainties": [], "no_feasible_route": True,
            "no_feasible_route_rationale": "No route",
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_provider_wrapper_invokes_and_validates_proposal(self):
        class FakeProvider:
            provider_id = "fake-provider"

            def propose_routes(self, request):
                self.request = request
                return {
                    "routes": [{
                        "id": "R-1", "strategy": "ADAPT_WITHIN",
                        "description": "Adjust capacity within constraints",
                        "constraint_ids": ["C3"], "assumptions": [],
                        "evidence": [], "risks": ["Cost increase"],
                        "violates_constraints": [], "reversibility": "reversible",
                    }],
                    "uncertainties": ["Capacity estimate needs confirmation"],
                    "no_feasible_route": False,
                }

        provider = FakeProvider()
        result = explore_with_provider(
            provider,
            goal_contract={"approved_goal": "Maintain availability"},
            ocean_map={"blockage": "Capacity"},
            constraints=self.constraints,
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["provider_response"]["provider_id"], "fake-provider")
        self.assertFalse(result["authorization_granted"])
        self.assertFalse(result["execution_performed"])

    def test_provider_cannot_claim_authority_or_execution(self):
        response = {
            "provider_id": "test-provider",
            "approval_status": "approved",
            "routes": [],
            "uncertainties": [],
            "no_feasible_route": True,
            "no_feasible_route_rationale": "No route",
        }
        result = validate_reasoning_response(response, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["routes"], [])
        self.assertFalse(result["authorization_granted"])

    def test_route_cannot_smuggle_authority_fields(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["C3"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [], "reversibility": "reversible",
                "authorization_status": "approved",
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["routes"], [])

    def test_bypass_flag_must_be_boolean_and_false_is_not_string(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["C3"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [], "reversibility": "reversible",
                "bypass_hard_boundary": "false",
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_malformed_evidence_and_risk_types_are_rejected(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["C3"], "assumptions": [4], "evidence": ["unknown"],
                "risks": [None], "violates_constraints": [], "reversibility": "reversible",
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_route_without_evidence_must_state_uncertainty(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["C3"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [], "reversibility": "reversible",
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_unknown_constraint_reference_is_rejected(self):
        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": "ADAPT_WITHIN", "description": "Candidate",
                "constraint_ids": ["MISSING"], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [], "reversibility": "reversible",
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_malformed_nested_types_block_without_raising(self):
        malformed_constraints = [
            {"id": "C1", "class": [], "statement": "Bad class", "evidence": []},
        ]
        result = validate_reasoning_response({
            "provider_id": "test-provider", "routes": [],
            "uncertainties": [], "no_feasible_route": True,
            "no_feasible_route_rationale": "Invalid constraint input",
        }, malformed_constraints)
        self.assertEqual(result["status"], "BLOCKED")

        result = validate_reasoning_response({
            "provider_id": "test-provider",
            "routes": [{
                "id": "R1", "strategy": [], "description": "Malformed route",
                "constraint_ids": [{}], "assumptions": [], "evidence": [],
                "risks": [], "violates_constraints": [{}], "reversibility": {},
            }],
            "uncertainties": [], "no_feasible_route": False,
        }, self.constraints)
        self.assertEqual(result["status"], "BLOCKED")

    def test_provider_failure_is_contained(self):
        class FailingProvider:
            provider_id = "failing-provider"

            def propose_routes(self, request):
                raise RuntimeError("private provider detail")

        result = explore_with_provider(
            FailingProvider(),
            goal_contract={"approved_goal": "Maintain availability"},
            ocean_map={"blockage": "Capacity"},
            constraints=self.constraints,
        )
        self.assertEqual(result["status"], "PROVIDER_ERROR")
        self.assertNotIn("private provider detail", str(result))


if __name__ == "__main__":
    unittest.main()
