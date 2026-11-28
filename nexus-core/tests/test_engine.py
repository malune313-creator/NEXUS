import tempfile, unittest
from pathlib import Path
from nexus_core.engine import RevisionConflict,ValidationError,analyze_change_impact,apply_event,completion_gate,next_action,validate_project_map
from nexus_core.store import ProjectStore,StoreIntegrityError

def sample():
 return {"schema_version":"1.0.0","project_id":"demo","revision":0,"goal_contract":{"approved_goal":"Ship reliable feature","success_criteria":["works"],"invariants":["no unsafe writes"]},"lifecycle_position":{"stage":"SYSTEM_MAPPING"},"nodes":[{"node_id":"root","title":"Root","status":"VERIFIED","priority":1,"acceptance_criteria":[{"criterion_id":"r1","status":"PASSED","evidence_refs":["ev1"]}]},{"node_id":"api","title":"API","status":"READY","priority":2,"acceptance_criteria":[{"criterion_id":"a1","status":"OPEN","evidence_refs":[]}]},{"node_id":"ui","title":"UI","status":"PLANNED","priority":3,"acceptance_criteria":[{"criterion_id":"u1","status":"OPEN","evidence_refs":[]}]}],"dependencies":[{"edge_id":"e1","from_node":"api","to_node":"root","type":"REQUIRES"},{"edge_id":"e2","from_node":"ui","to_node":"api","type":"REQUIRES"}],"evidence":[{"evidence_id":"ev1","source":"test://root","status":"VERIFIED"}],"decisions":[],"checkpoints":[],"change_log":[]}

class EngineTests(unittest.TestCase):
 def test_valid_map(self):
  project=sample(); self.assertIs(validate_project_map(project),project)
 def test_cycle_rejected(self):
  p=sample(); p["dependencies"].append({"edge_id":"e3","from_node":"root","to_node":"ui","type":"REQUIRES"})
  with self.assertRaises(ValidationError): validate_project_map(p)
 def test_completion_gate(self):
  self.assertTrue(completion_gate(sample(),"root")["eligible"]); self.assertFalse(completion_gate(sample(),"api")["eligible"])
 def test_navigation_respects_dependency(self): self.assertEqual(next_action(sample())["action"]["node_id"],"api")
 def test_impact_is_transitive(self):
  r=analyze_change_impact(sample(),["root"]); self.assertEqual(r["direct_impacts"],["api"]); self.assertEqual(r["transitive_impacts"],["api","ui"])
 def test_cie_interface_propagation_test_selection_and_stale_evidence(self):
  p=sample()
  p["interface_contracts"]=[{"interface_id":"orders.v1","provider_node_id":"root","consumer_node_ids":["api"],"contract_version":"1.0","status":"ACTIVE"}]
  p["test_catalog"]=[{"test_id":"api-contract","owner_node_id":"api","covers_node_ids":["api"],"covers_interface_ids":["orders.v1"]},{"test_id":"disabled-ui","owner_node_id":"ui","covers_node_ids":["ui"],"status":"DISABLED"}]
  p["evidence"].append({"evidence_id":"api-proof","source":"test://api","subject_node_ids":["api"],"interface_refs":["orders.v1"]})
  r=analyze_change_impact(p,[],changed_interface_ids=["orders.v1"])
  self.assertEqual(r["direct_impacts"],["api"])
  self.assertEqual(r["transitive_impacts"],["api","root","ui"])
  self.assertEqual(r["selected_regression_tests"],["api-contract"])
  self.assertEqual(r["stale_evidence_candidates"],["api-proof"])
  self.assertFalse(r["execution_permitted"])
 def test_cie_coverage_gaps_and_legacy_call(self):
  r=analyze_change_impact(sample(),["root"])
  self.assertEqual(r["transitive_impacts"],["api","ui"])
  self.assertEqual(r["coverage_gaps"],[{"scope_type":"NODE","scope_id":"api"},{"scope_type":"NODE","scope_id":"root"},{"scope_type":"NODE","scope_id":"ui"}])
 def test_cie_rejects_unknown_interface_and_bad_provider(self):
  p=sample()
  with self.assertRaises(ValidationError): analyze_change_impact(p,[],changed_interface_ids=["missing"])
  p["interface_contracts"]=[{"interface_id":"i1","provider_node_id":"missing","consumer_node_ids":[]}]
  with self.assertRaises(ValidationError): analyze_change_impact(p,[],changed_interface_ids=["i1"])
 def test_cie_rejects_duplicate_change_ids(self):
  with self.assertRaises(ValidationError): analyze_change_impact(sample(),["root","root"])
 def test_unknown_impact_node(self):
  with self.assertRaises(ValidationError): analyze_change_impact(sample(),["missing"])
 def test_stale_revision(self):
  with self.assertRaises(RevisionConflict): apply_event(sample(),{},expected_revision=2)
 def test_stage_skip(self):
  e={"event_id":"x","type":"LIFECYCLE_STAGE_CHANGED","actor":"owner","reason":"advance","timestamp":"2026-11-28T12:00:00Z","payload":{"stage":"ENGINEERING"}}
  with self.assertRaises(ValidationError): apply_event(sample(),e,expected_revision=0)
 def test_verification_gate(self):
  e={"event_id":"x","type":"NODE_STATUS_CHANGED","actor":"owner","reason":"claim","timestamp":"2026-11-28T12:00:00Z","payload":{"node_id":"api","status":"VERIFIED"}}
  with self.assertRaises(ValidationError): apply_event(sample(),e,expected_revision=0)
 def test_timezone_required(self):
  e={"event_id":"x","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"add","timestamp":"2026-11-28T12:00:00","payload":{"evidence":{"evidence_id":"ev2","source":"manual"}}}
  with self.assertRaises(ValidationError): apply_event(sample(),e,expected_revision=0)
 def test_duplicate_criterion_rejected(self):
  p=sample(); p["nodes"][1]["acceptance_criteria"].append({"criterion_id":"a1","status":"OPEN","evidence_refs":[]})
  with self.assertRaises(ValidationError): validate_project_map(p)
 def test_parent_tree_cycle_rejected(self):
  p=sample(); p["nodes"][0]["parent_id"]="api"; p["nodes"][1]["parent_id"]="root"
  with self.assertRaises(ValidationError): validate_project_map(p)
 def test_event_replay_rejected(self):
  p=sample()
  e={"event_id":"evt1","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"attach","timestamp":"2026-11-28T12:00:00Z","payload":{"evidence":{"evidence_id":"ev2","source":"test://new"}}}
  once=apply_event(p,e,expected_revision=0)
  with self.assertRaises(ValidationError): apply_event(once,e,expected_revision=1)

class StoreTests(unittest.TestCase):
 def test_roundtrip_event_and_verify(self):
  with tempfile.TemporaryDirectory() as d:
   s=ProjectStore(Path(d)/"p.sqlite"); s.create(sample())
   e={"event_id":"evt1","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"attach","timestamp":"2026-11-28T12:00:00Z","payload":{"evidence":{"evidence_id":"ev2","source":"test://new"}}}
   updated=s.append_event("demo",e,expected_revision=0)
   self.assertEqual(updated["revision"],1); self.assertTrue(s.verify("demo")); self.assertEqual(s.load("demo"),updated)
 def test_stale_write_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   s=ProjectStore(Path(d)/"p.sqlite"); s.create(sample())
   e={"event_id":"evt1","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"attach","timestamp":"2026-11-28T12:00:00Z","payload":{"evidence":{"evidence_id":"ev2","source":"test://new"}}}
   s.append_event("demo",e,expected_revision=0)
   with self.assertRaises(RevisionConflict): s.append_event("demo",e,expected_revision=0)
 def test_snapshot_tamper_detected(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/"p.sqlite"; s=ProjectStore(path); s.create(sample())
   with sqlite3.connect(path) as c: c.execute("UPDATE projects SET project_json='{}' WHERE project_id='demo'")
   with self.assertRaises(StoreIntegrityError): s.load("demo")

if __name__=="__main__": unittest.main()
