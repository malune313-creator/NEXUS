import unittest
from nexus_core.engine import RevisionConflict, ValidationError
from nexus_core.tree import (build_project_tree, create_node, flatten_project_tree,
    get_descendants, get_node_path, get_siblings, move_node, reorder_node, summarize_project_tree)
from test_engine import sample

class ProjectTreeTests(unittest.TestCase):
 def test_deterministic_forest_and_preorder(self):
  p=sample(); p["nodes"][1]["parent_id"]="root"; p["nodes"][2]["parent_id"]="root"
  p["nodes"][1]["sort_order"]=20; p["nodes"][2]["sort_order"]=10
  t=build_project_tree(p)
  self.assertEqual([x["node_id"] for x in t["roots"]],["root"])
  self.assertEqual([x["node_id"] for x in t["roots"][0]["children"]],["ui","api"])
  self.assertEqual([x["node_id"] for x in flatten_project_tree(p)],["root","ui","api"])
 def test_deep_tree_build_flatten_and_descendants(self):
  project = sample()
  count = 1100
  project["nodes"] = [
   {"node_id": str(index), "parent_id": str(index - 1) if index else None,
    "status": "PLANNED"}
   for index in range(count)
  ]
  project["dependencies"] = []
  self.assertEqual(build_project_tree(project)["summary"]["max_depth"], count - 1)
  self.assertEqual(flatten_project_tree(project)[-1]["depth"], count - 1)
  self.assertEqual(get_descendants(project, "0"), list(map(str, range(1, count))))
 def test_multiple_roots(self):
  p=sample(); p["nodes"][1]["parent_id"]=None; p["nodes"][2]["parent_id"]=None
  self.assertEqual(len(build_project_tree(p)["roots"]),3)
 def test_paths_descendants_and_siblings(self):
  p=sample(); p["nodes"][1]["parent_id"]="root"; p["nodes"][2]["parent_id"]="api"
  self.assertEqual(get_node_path(p,"ui"),["root","api","ui"])
  self.assertEqual(get_descendants(p,"root"),["api","ui"])
  self.assertEqual(get_descendants(p,"api",include_self=True),["api","ui"])
  self.assertEqual(get_siblings(p,"api"),["api"])
 def test_summary(self):
  p=sample(); p["nodes"][1]["parent_id"]="root"; p["nodes"][2]["parent_id"]="root"; s=summarize_project_tree(p)
  self.assertEqual((s["node_count"],s["root_count"],s["leaf_count"],s["max_depth"]),(3,1,2,1))
 def test_unknown_node_and_bad_sort(self):
  with self.assertRaises(ValidationError): get_node_path(sample(),"missing")
  p=sample(); p["nodes"][1]["sort_order"]=1.5
  with self.assertRaises(ValidationError): build_project_tree(p)
 def test_create_node_is_audited_copy_on_write(self):
  p=sample(); q=create_node(p,{"node_id":"docs","status":"PLANNED","node_type":"DELIVERABLE","parent_id":"root"},
   expected_revision=0,event_id="c1",actor="owner",reason="add docs",timestamp="2026-11-29T12:00:00Z")
  self.assertEqual(q["revision"],1); self.assertEqual(p["revision"],0)
  self.assertEqual(q["change_log"][-1]["type"],"NODE_CREATED")
  self.assertEqual(get_node_path(q,"docs"),["root","docs"])
 def test_create_rejects_duplicate_and_orphan(self):
  with self.assertRaises(ValidationError):
   create_node(sample(),{"node_id":"api","status":"PLANNED"},expected_revision=0,event_id="c1",actor="owner",reason="dup",timestamp="2026-11-29T12:00:00Z")
  with self.assertRaises(ValidationError):
   create_node(sample(),{"node_id":"new","status":"PLANNED","parent_id":"missing"},expected_revision=0,event_id="c2",actor="owner",reason="orphan",timestamp="2026-11-29T12:00:00Z")
 def test_move_and_cycle_rejection(self):
  p=sample(); p["nodes"][1]["parent_id"]="root"; p["nodes"][2]["parent_id"]="api"
  q=move_node(p,"ui",None,expected_revision=0,event_id="m1",actor="owner",reason="promote",timestamp="2026-11-29T12:00:00Z")
  self.assertEqual(get_node_path(q,"ui"),["ui"])
  with self.assertRaises(ValidationError):
   move_node(p,"root","ui",expected_revision=0,event_id="m2",actor="owner",reason="cycle",timestamp="2026-11-29T12:00:00Z")
 def test_move_rejects_unknown_and_stale_revision(self):
  with self.assertRaises(ValidationError):
   move_node(sample(),"api","missing",expected_revision=0,event_id="m1",actor="owner",reason="bad",timestamp="2026-11-29T12:00:00Z")
  with self.assertRaises(RevisionConflict):
   move_node(sample(),"api",None,expected_revision=3,event_id="m2",actor="owner",reason="stale",timestamp="2026-11-29T12:00:00Z")
 def test_reorder(self):
  p=sample(); p["nodes"][1]["parent_id"]="root"; p["nodes"][2]["parent_id"]="root"
  p["nodes"][1]["sort_order"]=1; p["nodes"][2]["sort_order"]=2
  q=reorder_node(p,"ui",0,expected_revision=0,event_id="o1",actor="owner",reason="order",timestamp="2026-11-29T12:00:00Z")
  self.assertEqual(get_siblings(q,"api"),["ui","api"])
  with self.assertRaises(ValidationError):
   reorder_node(p,"ui",True,expected_revision=0,event_id="o2",actor="owner",reason="bad",timestamp="2026-11-29T12:00:00Z")
 def test_event_replay_rejected(self):
  p=sample(); args=dict(expected_revision=0,event_id="once",actor="owner",reason="create",timestamp="2026-11-29T12:00:00Z")
  q=create_node(p,{"node_id":"x","status":"PLANNED"},**args)
  with self.assertRaises(ValidationError): create_node(q,{"node_id":"y","status":"PLANNED"},**{**args,"expected_revision":1})

if __name__=="__main__": unittest.main()
