import unittest

from whale_flight.workflow import WorkflowError, advance_stage, create_run


def complete_prefix():
    run = create_run("run-1", "project-1")
    run = advance_stage(run, "WF-1", {
        "intended_outcome": "Improve reliability",
        "system_boundary": "Service API and queue",
        "environment": "Isolated staging",
        "blockage": "Queue saturation",
        "success_criteria": ["Lower queue latency"],
        "actors": ["service owner"],
        "dependencies": ["queue"],
        "verified_facts": ["Queue depth rises under load"],
        "assumptions": ["Worker count is limiting"],
        "baseline": {"status": "measured", "p95_ms": 900},
    })
    run = advance_stage(run, "WF-2", {
        "constraints": [{
            "id": "C-1", "class": "C5", "statement": "Worker capacity is limited",
            "evidence": [{"ref": "load-test-1"}],
        }]
    })
    run = advance_stage(run, "WF-3", {
        "goal_invariants": ["No message loss"],
        "forbidden_tradeoffs": ["No production security bypass"],
        "flexible_means": ["Worker count", "Batch size"],
        "negotiable_conditions": [],
        "decision_owner": "service owner",
    })
    run = advance_stage(run, "WF-4", {
        "routes": [{
            "id": "R-1", "strategy": "ADAPT_WITHIN",
            "description": "Tune worker concurrency",
            "constraint_ids": ["C-1"], "assumptions": [],
            "evidence": [{"ref": "load-test-1"}], "risks": ["Higher memory use"],
            "reversibility": "reversible", "violates_constraints": [],
        }]
    })
    return run


class WorkflowTests(unittest.TestCase):
    def test_revision_increments_after_each_transition(self):
        run = create_run("revision-run", "project-1")
        self.assertEqual(run["revision"], 0)
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Goal", "system_boundary": "Boundary",
            "environment": "Sandbox", "blockage": "Blockage",
            "success_criteria": ["Criterion"], "actors": [], "dependencies": [],
            "verified_facts": [], "assumptions": [], "baseline": {},
        }, expected_revision=0)
        self.assertEqual(run["revision"], 1)
        self.assertEqual(run["history"][-1]["revision"], 1)

    def test_stale_revision_is_rejected(self):
        run = create_run("stale-run", "project-1")
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Goal", "system_boundary": "Boundary",
            "environment": "Sandbox", "blockage": "Blockage",
            "success_criteria": ["Criterion"], "actors": [], "dependencies": [],
            "verified_facts": [], "assumptions": [], "baseline": {},
        }, expected_revision=0)
        with self.assertRaisesRegex(WorkflowError, "stale run revision"):
            advance_stage(run, "WF-2", {"constraints": []}, expected_revision=0)

    def test_boolean_revision_is_not_accepted_as_integer(self):
        run = create_run("bad-revision", "project-1")
        run["revision"] = True
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-1", {}, expected_revision=1)

    def test_route_evidence_requires_provenance_reference(self):
        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        wf4 = dict(run["stage_outputs"]["WF-4"])
        wf4["routes"] = [dict(wf4["routes"][0])]
        wf4["routes"][0]["evidence"] = ["made-up evidence"]
        run["stage_outputs"]["WF-4"] = wf4
        with self.assertRaisesRegex(WorkflowError, "evidence must contain objects"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Evidence is not attributable", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

    def test_tampered_stage_history_fails_closed(self):
        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        run["stage_outputs"].pop("WF-2")
        with self.assertRaisesRegex(WorkflowError, "do not match the completed stage sequence"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Tampered stage state", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

    def test_tampered_constraint_register_is_revalidated(self):
        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        run["stage_outputs"]["WF-2"] = dict(run["stage_outputs"]["WF-2"])
        run["stage_outputs"]["WF-2"]["constraints"] = [
            dict(run["stage_outputs"]["WF-2"]["constraints"][0], **{"class": "C8"})
        ]
        with self.assertRaisesRegex(WorkflowError, "class must be C1-C7"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Tampered constraint register", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

    def test_tampered_history_event_is_rejected(self):
        run = complete_prefix()
        run = dict(run)
        run["history"] = list(run["history"])
        run["history"][1] = dict(run["history"][1], stage="WF-5")
        with self.assertRaisesRegex(WorkflowError, "history contains an invalid"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "History tampered", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

    def test_malformed_enum_types_fail_closed(self):
        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        wf4 = dict(run["stage_outputs"]["WF-4"])
        wf4["routes"] = [dict(wf4["routes"][0], strategy=[])]
        run["stage_outputs"]["WF-4"] = wf4
        with self.assertRaisesRegex(WorkflowError, "strategy is not a recognized"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Invalid prior route", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        wf2 = dict(run["stage_outputs"]["WF-2"])
        wf2["constraints"] = [dict(wf2["constraints"][0], **{"class": []})]
        run["stage_outputs"]["WF-2"] = wf2
        with self.assertRaisesRegex(WorkflowError, "class must be C1-C7"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Invalid prior constraint", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

        run = complete_prefix()
        run = dict(run)
        run["stage_outputs"] = dict(run["stage_outputs"])
        wf4 = dict(run["stage_outputs"]["WF-4"])
        wf4["routes"] = [dict(wf4["routes"][0], **{"bypass_hard_boundary": "false"})]
        run["stage_outputs"]["WF-4"] = wf4
        with self.assertRaisesRegex(WorkflowError, "bypass_hard_boundary must be boolean"):
            advance_stage(run, "WF-5", {
                "decision": "defer", "selected_route_id": None,
                "rationale": "Invalid bypass type", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

        run = complete_prefix()
        with self.assertRaisesRegex(WorkflowError, "decision must be"):
            advance_stage(run, "WF-5", {
                "decision": [], "selected_route_id": None,
                "rationale": "Invalid decision type", "decision_owner": "owner",
                "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
            })

        run = complete_prefix()
        run = advance_stage(run, "WF-5", {
            "decision": "defer", "selected_route_id": None,
            "rationale": "No route selected", "decision_owner": "owner",
            "criteria": [], "tradeoffs": [], "residual_risks": [], "experiment": None,
        })
        with self.assertRaisesRegex(WorkflowError, "disposition is invalid"):
            advance_stage(run, "WF-6", {
                "execution_status": "not_executed", "disposition": [],
                "actual_results": {}, "baseline_comparison": {"summary": "No execution"},
                "unexpected_effects": [], "recovery_status": "not_applicable",
                "evidence": [], "owner": "owner", "reopen_trigger": "New evidence",
            })

    def test_stages_must_be_sequential(self):
        run = create_run("r", "p")
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-2", {})

    def test_wf2_requires_wf1(self):
        run = create_run("r", "p")
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-2", {"constraints": []})

    def test_c6_requires_discriminating_test(self):
        run = create_run("r", "p")
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Goal", "system_boundary": "Boundary",
            "environment": "Sandbox", "blockage": "Unknown",
            "success_criteria": ["Criterion"], "actors": [], "dependencies": [],
            "verified_facts": [], "assumptions": ["Maybe a limitation"],
            "baseline": {"status": "unknown"},
        })
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-2", {"constraints": [{
                "id": "A-1", "class": "C6", "statement": "Assumed constraint", "evidence": []
            }]})

    def test_hard_constraint_violation_blocks_wf4(self):
        run = create_run("r-hard", "p-hard")
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Preserve compliant service",
            "system_boundary": "Service and authorization gateway",
            "environment": "Staging",
            "blockage": "Mandatory authorization requirement",
            "success_criteria": ["Service works through approved authorization"],
            "actors": ["service owner"],
            "dependencies": ["identity provider"],
            "verified_facts": ["Authorization is mandatory"],
            "assumptions": [],
            "baseline": {"status": "documented"},
        })
        run = advance_stage(run, "WF-2", {"constraints": [{
            "id": "C-SEC", "class": "C2",
            "statement": "Mandatory authorization boundary",
            "evidence": [{"ref": "security-policy"}],
        }]})
        run = advance_stage(run, "WF-3", {
            "goal_invariants": ["Authorization remains enforced"],
            "forbidden_tradeoffs": ["No bypass of authorization"],
            "flexible_means": ["Approved identity integration"],
            "negotiable_conditions": [],
            "decision_owner": "security owner",
        })
        payload = {
            "routes": [{
                "id": "R-1", "strategy": "ROUTE_AROUND",
                "description": "Attempt to bypass the authorization gateway",
                "constraint_ids": ["C-SEC"], "assumptions": [],
                "evidence": [{"ref": "none"}], "risks": ["Unauthorized access"],
                "reversibility": "reversible", "violates_constraints": ["C-SEC"],
            }]
        }
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-4", payload)


    def test_wf5_must_select_known_route(self):
        run = complete_prefix()
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-5", {"decision": "select_route", "selected_route_id": "missing", "decision_owner": "owner", "rationale": "test", "criteria": ["safety"], "tradeoffs": ["time"], "residual_risks": []})

    def test_wf6_requires_execution_evidence(self):
        run = complete_prefix()
        run = advance_stage(run, "WF-5", {
            "decision": "select_route", "selected_route_id": "R-1",
            "rationale": "Lowest-risk reversible route", "decision_owner": "service owner", "criteria": ["reversibility"], "tradeoffs": ["time"], "residual_risks": ["memory use"], "experiment": None,
        })
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-6", {
                "execution_status": "executed", "disposition": "adopt",
                "reopen_trigger": "New regression", "owner": "owner",
                "actual_results": {}, "baseline_comparison": {"summary": "No comparison"},
                "unexpected_effects": [], "recovery_status": "not_needed",
                "evidence": [],
                "execution_authorization_reference": "approval-1",
                "execution_performed_by": "operator",
            })

    def test_full_six_stage_recording(self):
        run = complete_prefix()
        run = advance_stage(run, "WF-5", {
            "decision": "select_route", "selected_route_id": "R-1",
            "rationale": "Bounded and reversible", "decision_owner": "service owner", "criteria": ["safety"], "tradeoffs": ["latency"], "residual_risks": [], "experiment": None,
        })
        run = advance_stage(run, "WF-6", {
            "execution_status": "executed", "disposition": "adopt",
            "reopen_trigger": "Queue p95 exceeds threshold", "owner": "service owner",
            "actual_results": {"p95_ms": 600},
            "baseline_comparison": {"summary": "p95 improved from 900ms to 600ms"},
            "unexpected_effects": [], "recovery_status": "not_needed",
            "evidence": [{"ref": "staging-run-22"}],
            "execution_authorization_reference": "approval-22",
            "execution_performed_by": "operator-1",
        })
        self.assertEqual(run["status"], "COMPLETED")
        self.assertEqual(run["current_stage"], "WF-6")
        self.assertFalse(run["authorization_verified"])
        self.assertFalse(run["execution_performed"])

    def test_run_is_immutable_across_transitions(self):
        original = create_run("r", "p")
        updated = advance_stage(original, "WF-1", {
            "intended_outcome": "Goal", "system_boundary": "Boundary",
            "environment": "Sandbox", "blockage": "Blockage",
            "success_criteria": [], "actors": [], "dependencies": [],
            "verified_facts": [], "assumptions": [], "baseline": {},
        })
        self.assertIsNone(original["current_stage"])
        self.assertEqual(updated["current_stage"], "WF-1")

    def test_pending_experiment_authorization_cannot_be_used_as_execution_approval(self):
        run = complete_prefix()
        run = advance_stage(run, "WF-5", {
            "decision": "select_route", "selected_route_id": "R-1",
            "rationale": "Reversible staging experiment",
            "decision_owner": "service owner",
            "criteria": ["safety", "reversibility"],
            "tradeoffs": ["test duration"],
            "residual_risks": ["staging variance"],
            "experiment": {
                "hypothesis": "Worker tuning reduces latency",
                "smallest_safe_test": "Run isolated staging benchmark",
                "baseline": "Baseline run 1",
                "comparator": "Baseline run 2",
                "environment": "Isolated staging",
                "success_threshold": "p95 improves by 10%",
                "failure_threshold": "Any message loss",
                "inconclusive_threshold": "Change within noise",
                "resource_budget": "One staging run",
                "guardrails": ["No production traffic"],
                "stop_conditions": ["Any data integrity issue"],
                "rollback_plan": "Restore prior worker configuration",
                "owner": "service owner",
                "authorization_status": "pending",
            },
        })
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-6", {
                "execution_status": "executed", "disposition": "adopt",
                "reopen_trigger": "Latency regresses", "owner": "service owner",
                "actual_results": {"p95_ms": 500},
                "baseline_comparison": {"summary": "Measured against baseline"},
                "unexpected_effects": [], "recovery_status": "not_needed",
                "evidence": [{"ref": "run-3"}],
                "execution_authorization_reference": "approval-not-issued",
                "execution_performed_by": "operator",
            })

    def test_unknown_constraint_reference_is_rejected(self):
        run = create_run("r-unknown", "p-unknown")
        run = advance_stage(run, "WF-1", {
            "intended_outcome": "Goal", "system_boundary": "Boundary",
            "environment": "Sandbox", "blockage": "Blocked",
            "success_criteria": ["Criterion"], "actors": [], "dependencies": [],
            "verified_facts": [], "assumptions": [], "baseline": {},
        })
        run = advance_stage(run, "WF-2", {"constraints": [{
            "id": "C-1", "class": "C5", "statement": "Capacity",
            "evidence": [],
        }]})
        run = advance_stage(run, "WF-3", {
            "goal_invariants": ["Invariant"], "forbidden_tradeoffs": ["No unsafe action"],
            "flexible_means": [], "negotiable_conditions": [],
            "decision_owner": "owner",
        })
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-4", {"routes": [{
                "id": "R-unknown", "strategy": "ADAPT_WITHIN",
                "description": "References missing constraint",
                "constraint_ids": ["C-MISSING"], "assumptions": [],
                "evidence": [], "risks": [], "reversibility": "reversible",
                "violates_constraints": [],
            }]})

    def test_incomplete_recovery_cannot_close_wf6(self):
        run = complete_prefix()
        run = advance_stage(run, "WF-5", {
            "decision": "select_route", "selected_route_id": "R-1",
            "rationale": "Bounded and reversible", "decision_owner": "service owner",
            "criteria": ["safety"], "tradeoffs": [], "residual_risks": [],
            "experiment": None,
        })
        with self.assertRaises(WorkflowError):
            advance_stage(run, "WF-6", {
                "execution_status": "executed", "disposition": "stop",
                "reopen_trigger": "Recovery verified", "owner": "service owner",
                "actual_results": {"status": "failed"},
                "baseline_comparison": {"summary": "Compared with baseline"},
                "unexpected_effects": ["Service remained degraded"],
                "recovery_status": "pending",
                "evidence": [{"ref": "run-44"}],
                "execution_authorization_reference": "approval-44",
                "execution_performed_by": "operator-1",
            })


if __name__ == "__main__":
    unittest.main()
