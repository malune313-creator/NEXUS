import sqlite3
import tempfile
import unittest
from pathlib import Path

from nexus_core import (
    ProjectStore, RevisionConflict, StoreIntegrityError, ValidationError,
    canonical_pim_hash, review_stored_project_routes, verify_hybrid_alignment,
)
from test_engine import sample
from test_mne_domain import STAMP, event, vertex
from test_wfe_integration import FixtureProvider


class MNEPersistenceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "projects.sqlite"
        self.store = ProjectStore(self.path)
        self.project = sample()
        self.project["goal_contract"]["forbidden_tradeoffs"] = ["No unsafe writes"]
        self.store.create(self.project)
        initial = self.store.create_mne_network("demo", created_at=STAMP, expected_pim_revision=0)
        self.network_id = initial["network_id"]
        self.explore = event("record-hypothesis", "VERTEX_ADDED",
                             {"vertex": vertex("hypothesis", "HYPOTHESIS")})

    def append(self, item, *, revision=0):
        return self.store.append_mne_event(
            "demo", self.network_id, item,
            expected_pim_revision=0, expected_network_revision=revision,
        )

    def read(self, revision=0):
        return self.store.load_mne_network("demo", self.network_id, pim_revision=revision)

    def test_persistence_replay_and_wfe_review(self):
        added = self.append(self.explore)
        self.store = ProjectStore(self.path)
        network = self.read()
        self.assertEqual(network["snapshot"], added["snapshot"])
        self.assertEqual(network["event_log"], added["event_log"])
        self.assertTrue(self.append(self.explore)["replayed"])
        self.assertEqual(len(self.read()["event_log"]), 1)
        result = review_stored_project_routes(
            self.store, "demo", network["snapshot"], FixtureProvider(),
            request_id="stored-network-review", timestamp=STAMP, expected_project_revision=0,
            expected_project_hash=canonical_pim_hash(self.project), focus_node_ids=["api"],
            trigger="Review persisted network", constraints=[{
                "id": "hard", "class": "C2", "statement": "Keep mandatory checks",
                "evidence": [{"ref": "ev1"}],
            }], event_log=network["event_log"],
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["request"]["mne_context"]["network_revision"], 1)

    def test_project_advance_seals_old_network_and_keeps_history(self):
        self.append(self.explore)
        project = self.store.append_event("demo", {
            "event_id": "advance", "type": "EVIDENCE_REGISTERED", "actor": "owner",
            "reason": "New evidence", "timestamp": STAMP,
            "payload": {"evidence": {"evidence_id": "new", "source": "test://new"}},
        }, expected_revision=0)
        with self.assertRaises(RevisionConflict):
            self.append(self.explore)
        self.assertEqual(verify_hybrid_alignment(project, **self.read())["alignment_state"], "STALE")
        fresh = self.store.create_mne_network("demo", created_at=STAMP, expected_pim_revision=1)
        self.assertEqual(fresh["network_id"], self.network_id)
        self.assertEqual(self.read(1)["event_log"], [])
        self.assertEqual(len(self.read()["event_log"]), 1)

    def test_invalid_append_leaves_no_partial_write_and_tampering_is_detected(self):
        bad = event("bad", "VERTEX_ADDED", {"vertex": vertex("bad", "DECISION_REF")})
        with self.assertRaises(ValidationError):
            self.append(bad)
        self.assertEqual(self.read()["event_log"], [])
        self.append(self.explore)
        with sqlite3.connect(self.path) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM mne_events")
            connection.execute("DROP TRIGGER mne_events_no_update")
            connection.execute("UPDATE mne_events SET event_json='{}'")
        with self.assertRaises(StoreIntegrityError):
            self.read()
