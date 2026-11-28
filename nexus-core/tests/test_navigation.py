import unittest
from copy import deepcopy
from nexus_core.engine import ValidationError, apply_event
from nexus_core.navigation import create_checkpoint, reconcile_checkpoint
from test_engine import sample

class NavigationCheckpointTests(unittest.TestCase):
    def checkpoint(self, p=None):
        return create_checkpoint(p or sample(), checkpoint_id="cp-1", actor="owner",
                                 reason="pause", timestamp="2026-11-28T12:00:00Z")
    def test_unchanged_resume_safe(self):
        p=sample(); r=reconcile_checkpoint(p,self.checkpoint(p))
        self.assertEqual(r["status"],"RESUME_SAFE"); self.assertFalse(r["dispatch_permitted"])
    def test_revision_advance_requires_revalidation(self):
        p=sample(); cp=self.checkpoint(p)
        q=apply_event(p,{"event_id":"evt-1","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"add",
          "timestamp":"2026-11-28T12:01:00Z","payload":{"evidence":{"evidence_id":"ev2","source":"test://new"}}},expected_revision=0)
        r=reconcile_checkpoint(q,cp); self.assertEqual(r["status"],"RESUME_WITH_REVALIDATION")
    def test_goal_change_requires_owner_review(self):
        p=sample(); cp=self.checkpoint(p); q=deepcopy(p); q["goal_contract"]["approved_goal"]="New goal"
        self.assertEqual(reconcile_checkpoint(q,cp)["status"],"RESUME_REQUIRES_REVIEW")
    def test_dependency_change_requires_owner_review(self):
        p=sample(); cp=self.checkpoint(p); q=deepcopy(p)
        q["dependencies"].append({"edge_id":"e3","from_node":"ui","to_node":"root","type":"INTERFACES_WITH"})
        self.assertEqual(reconcile_checkpoint(q,cp)["status"],"RESUME_REQUIRES_REVIEW")
    def test_node_state_change_requires_revalidation(self):
        p=sample(); cp=self.checkpoint(p); q=deepcopy(p); q["nodes"][1]["priority"]=1
        self.assertEqual(reconcile_checkpoint(q,cp)["status"],"RESUME_WITH_REVALIDATION")
    def test_wrong_project_rejected(self):
        p=sample(); cp=self.checkpoint(p); q=deepcopy(p); q["project_id"]="other"
        with self.assertRaises(ValidationError): reconcile_checkpoint(q,cp)
    def test_digest_tampering_rejected(self):
        cp=self.checkpoint(); cp["goal_digest"]="bad"
        with self.assertRaises(ValidationError): reconcile_checkpoint(sample(),cp)
    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValidationError):
            create_checkpoint(sample(),checkpoint_id="cp",actor="owner",reason="pause",timestamp="2026-11-28T12:00:00")
if __name__ == "__main__": unittest.main()
