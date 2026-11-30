import tempfile
import unittest
from pathlib import Path

from nexus_core import ProjectStore, ValidationError, next_action, plan_project


def brief():
    return {
        "project_id": "sample", "approved_goal": "Validate exchange data offline",
        "success_criteria": ["Replay outcomes are reproducible"],
        "invariants": ["Keep original input immutable"],
        "forbidden_tradeoffs": ["Never send market orders"],
        "evidence": [{"evidence_id": "report", "source": "repo://requirements/replay"}],
        "requirements": [
            {"requirement_id": "capture", "need": "Inputs cannot be reproduced",
             "deliverable": "Input archive", "evidence_refs": ["report"],
             "acceptance_criteria": ["Archive checksum is reproducible"]},
            {"requirement_id": "replay", "need": "Results cannot be compared",
             "deliverable": "Replay report", "evidence_refs": ["report"],
             "requires": ["capture"], "acceptance_criteria": ["Replay outputs match"]},
        ],
    }


class PlanningTests(unittest.TestCase):
    def test_sourced_requirements_unlock_in_order_and_survive_reload(self):
        plan = plan_project(brief())
        self.assertEqual(next_action(plan)["action"]["node_id"], "design:capture")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects.sqlite"
            store = ProjectStore(path)
            store.create(plan)

            def append(kind, ident, payload):
                return store.append_event("sample", {
                    "type": kind, "event_id": ident, "actor": "reviewer", "reason": "Offline review",
                    "timestamp": "2026-12-01T00:00:00Z", "payload": payload,
                }, expected_revision=store.load("sample")["revision"])

            def record(node_id, evidence_id, status):
                return append("NODE_VERIFICATION_RECORDED", f"{node_id}:{status}", {
                    "node_id": node_id, "criteria": [{
                        "criterion_id": "check-1", "status": status, "evidence_refs": [evidence_id],
                    }],
                })

            with self.assertRaisesRegex(ValidationError, "prerequisites"):
                record("build:capture", "report", "PASSED")
            with self.assertRaisesRegex(ValidationError, "linked to the node"):
                record("design:capture", "report", "PASSED")
            for stage in ("design", "build", "verify"):
                node_id = f"{stage}:capture"
                evidence_id = f"result:{stage}"
                append("EVIDENCE_REGISTERED", evidence_id, {"evidence": {
                    "evidence_id": evidence_id, "source": f"repo://artifacts/{stage}",
                    "subject_node_ids": [node_id],
                }})
                if stage == "verify":
                    failed = record(node_id, evidence_id, "FAILED")
                    self.assertEqual(next_action(failed)["action"]["node_id"], node_id)
                record(node_id, evidence_id, "PASSED")
            self.assertTrue(store.verify("sample"))
            self.assertEqual(next_action(ProjectStore(path).load("sample"))["action"]["node_id"], "design:replay")

    def test_missing_source_and_circular_needs_are_rejected(self):
        candidate = brief()
        candidate["requirements"][0]["evidence_refs"] = ["unknown"]
        with self.assertRaisesRegex(ValidationError, "unresolved evidence"):
            plan_project(candidate)
        candidate = brief()
        candidate["requirements"][0]["requires"] = ["replay"]
        with self.assertRaisesRegex(ValidationError, "dependency cycle"):
            plan_project(candidate)
