import unittest

from whale_flight.exploration import suggest_strategy_families


class ExplorationTests(unittest.TestCase):
    def test_c6_prioritizes_assumption_challenge(self):
        result = suggest_strategy_families([{
            "id": "A-1", "class": "C6", "statement": "Unverified vendor limitation"
        }])
        strategies = {item["strategy"] for item in result}
        self.assertIn("CHALLENGE_ASSUMPTION", strategies)
        self.assertIn("ACCEPT_AND_CONTROL", strategies)

    def test_c2_never_suggests_transform_as_a_bypass(self):
        result = suggest_strategy_families([{
            "id": "S-1", "class": "C2", "statement": "Mandatory authorization boundary"
        }])
        strategies = {item["strategy"] for item in result}
        self.assertNotIn("TRANSFORM_SYSTEM", strategies)
        self.assertIn("DEFER_STOP_ESCALATE", strategies)
        self.assertIn("ROUTE_AROUND", strategies)

    def test_mixed_constraints_merge_trigger_provenance(self):
        result = suggest_strategy_families([
            {"id": "E-1", "class": "C3", "statement": "External supplier dependency"},
            {"id": "I-1", "class": "C4", "statement": "Internal workflow bottleneck"},
        ])
        transform = next(item for item in result if item["strategy"] == "TRANSFORM_SYSTEM")
        self.assertEqual(
            {trigger["constraint_id"] for trigger in transform["trigger_constraints"]},
            {"E-1", "I-1"},
        )

    def test_results_are_unranked_exploration_not_approval(self):
        result = suggest_strategy_families([{
            "id": "R-1", "class": "C5", "statement": "Limited compute"
        }])
        self.assertTrue(all(item["ranked"] is False for item in result))
        self.assertTrue(all(item["approval_status"] == "not_applicable_exploration_only" for item in result))

    def test_empty_or_invalid_constraints_fail_closed(self):
        with self.assertRaises(ValueError):
            suggest_strategy_families([])
        with self.assertRaises(ValueError):
            suggest_strategy_families([{"id": "x", "class": "C9", "statement": "invalid"}])


if __name__ == "__main__":
    unittest.main()
