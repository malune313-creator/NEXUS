import json, sqlite3, tempfile, unittest
from pathlib import Path
from nexus_core.engine import RevisionConflict, ValidationError
from nexus_core.store import ProjectStore, StoreIntegrityError
from test_engine import sample

class CheckpointPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "nexus.sqlite"
        self.store = ProjectStore(self.path)
        self.store.create(sample())

    def create(self, checkpoint_id="cp-1"):
        return self.store.create_checkpoint(
            "demo", checkpoint_id=checkpoint_id, actor="owner",
            reason="pause for review", timestamp="2026-11-28T12:00:00Z")

    def test_new_project_requires_revision_zero(self):
        project = sample()
        project["project_id"] = "imported"
        project["revision"] = 5
        with self.assertRaisesRegex(ValidationError, "revision zero"):
            self.store.create(project)
        with self.assertRaises(KeyError):
            self.store.load("imported")

    def test_append_rejects_corrupted_snapshot_without_recording_event(self):
        project = sample()
        project["goal_contract"]["approved_goal"] = "Altered goal"
        with sqlite3.connect(self.path) as connection:
            connection.execute("UPDATE projects SET project_json=?", (json.dumps(project),))
        event = {"event_id": "evt1", "type": "EVIDENCE_REGISTERED", "actor": "owner",
                 "reason": "add evidence", "timestamp": "2026-11-28T12:01:00Z",
                 "payload": {"evidence": {"evidence_id": "ev2", "source": "test://new"}}}
        with self.assertRaisesRegex(StoreIntegrityError, "snapshot hash"):
            self.store.append_event("demo", event, expected_revision=0)
        self.assertEqual(self.store.events("demo"), [])

    def test_checkpoint_persists_and_roundtrips(self):
        created = self.create()
        loaded = self.store.load_checkpoint("demo", "cp-1")
        self.assertEqual(loaded, created)
        self.assertEqual(self.store.list_checkpoints("demo"), [{
            "checkpoint_id":"cp-1","project_revision":0,"created_at":"2026-11-28T12:00:00Z"}])
        self.assertTrue(self.store.verify("demo"))

    def test_checkpoint_is_immutable_and_duplicate_rejected(self):
        self.create()
        with self.assertRaises(RevisionConflict):
            self.create()
        with sqlite3.connect(self.path) as c:
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("UPDATE project_checkpoints SET checkpoint_json='{}' WHERE checkpoint_id='cp-1'")
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("DELETE FROM project_checkpoints WHERE checkpoint_id='cp-1'")

    def test_checkpoint_survives_project_advance_and_reconciles(self):
        self.create()
        event = {"event_id":"evt1","type":"EVIDENCE_REGISTERED","actor":"owner","reason":"add evidence",
                 "timestamp":"2026-11-28T12:01:00Z",
                 "payload":{"evidence":{"evidence_id":"ev2","source":"test://new"}}}
        self.store.append_event("demo", event, expected_revision=0)
        loaded = self.store.load_checkpoint("demo", "cp-1")
        from nexus_core.navigation import reconcile_checkpoint
        assessment = reconcile_checkpoint(self.store.load("demo"), loaded)
        self.assertEqual(assessment["status"], "RESUME_WITH_REVALIDATION")
        self.assertTrue(self.store.verify("demo"))

    def test_privileged_checkpoint_tampering_is_detected(self):
        self.create()
        # Simulate an actor with direct DB control who disables the guard and rewrites bytes.
        with sqlite3.connect(self.path) as c:
            c.execute("DROP TRIGGER checkpoints_no_update")
            c.execute("UPDATE project_checkpoints SET checkpoint_json=? WHERE checkpoint_id='cp-1'",
                      (json.dumps({"tampered":True}),))
        with self.assertRaises(StoreIntegrityError):
            self.store.load_checkpoint("demo", "cp-1")
        with self.assertRaises(StoreIntegrityError):
            self.store.verify("demo")

    def test_missing_project_or_checkpoint_is_explicit(self):
        with self.assertRaises(KeyError):
            self.store.create_checkpoint("missing", checkpoint_id="x", actor="owner",
                                         reason="pause", timestamp="2026-11-28T12:00:00Z")
        with self.assertRaises(KeyError):
            self.store.load_checkpoint("demo", "missing")
        with self.assertRaises(KeyError):
            self.store.list_checkpoints("missing")

if __name__ == "__main__":
    unittest.main()
