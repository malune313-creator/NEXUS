import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from whale_flight.persistence import (
    IntegrityError,
    PersistenceError,
    RevisionConflict,
    SQLiteRunStore,
)
from whale_flight.workflow import WorkflowError, create_run


def wf1_payload():
    return {
        "intended_outcome": "Improve reliability",
        "system_boundary": "Service API and queue",
        "environment": "Isolated staging",
        "blockage": "Queue saturation",
        "success_criteria": ["Reduce queue latency"],
        "actors": ["service owner"],
        "dependencies": ["queue"],
        "verified_facts": ["Queue depth rises under load"],
        "assumptions": ["Worker count is limiting"],
        "baseline": {"status": "measured"},
    }


class SQLiteRunStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "wfe.sqlite3"
        self.store = SQLiteRunStore(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_create_and_reload_run(self):
        initial = create_run("run-1", "project-1")
        self.store.create(initial)
        restarted = SQLiteRunStore(self.path)
        self.assertEqual(restarted.load("run-1"), initial)
        self.assertTrue(restarted.verify("run-1"))

    def test_append_stage_persists_state_and_hash_chain(self):
        self.store.create(create_run("run-2", "project-1"))
        updated = self.store.append_stage("run-2", "WF-1", wf1_payload(), expected_revision=0)
        self.assertEqual(updated["revision"], 1)
        self.assertEqual(self.store.load("run-2"), updated)
        events = self.store.events("run-2")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["payload"], wf1_payload())
        self.assertTrue(self.store.verify("run-2"))

    def test_stale_writer_is_rejected_across_store_instances(self):
        self.store.create(create_run("run-3", "project-1"))
        second_store = SQLiteRunStore(self.path)
        self.store.append_stage("run-3", "WF-1", wf1_payload(), expected_revision=0)
        with self.assertRaises(RevisionConflict):
            second_store.append_stage("run-3", "WF-2", {"constraints": []}, expected_revision=0)
        self.assertEqual(second_store.load("run-3")["revision"], 1)
        self.assertEqual(len(second_store.events("run-3")), 1)

    def test_failed_stage_does_not_append_partial_event(self):
        self.store.create(create_run("run-4", "project-1"))
        with self.assertRaises(WorkflowError):
            self.store.append_stage("run-4", "WF-2", {}, expected_revision=0)
        self.assertEqual(self.store.load("run-4")["revision"], 0)
        self.assertEqual(self.store.events("run-4"), [])

    def test_state_tampering_is_detected(self):
        self.store.create(create_run("run-5", "project-1"))
        conn = sqlite3.connect(self.path)
        try:
            conn.execute("UPDATE runs SET run_json = '{}' WHERE run_id = 'run-5'")
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(IntegrityError):
            self.store.load("run-5")

    def test_event_rows_are_append_only(self):
        self.store.create(create_run("run-6", "project-1"))
        self.store.append_stage("run-6", "WF-1", wf1_payload(), expected_revision=0)
        conn = sqlite3.connect(self.path)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM events WHERE run_id = 'run-6'")
        finally:
            conn.close()
        self.assertTrue(self.store.verify("run-6"))

    def test_concurrent_writers_from_same_revision_have_one_winner(self):
        self.store.create(create_run("run-concurrent", "project-1"))
        second_store = SQLiteRunStore(self.path)
        barrier = Barrier(2)

        def write(store):
            barrier.wait()
            try:
                store.append_stage("run-concurrent", "WF-1", wf1_payload(), expected_revision=0)
                return "committed"
            except RevisionConflict:
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(write, [self.store, second_store]))
        self.assertEqual(results.count("committed"), 1)
        self.assertEqual(results.count("conflict"), 1)
        self.assertEqual(self.store.load("run-concurrent")["revision"], 1)
        self.assertEqual(len(self.store.events("run-concurrent")), 1)

    def test_backup_is_consistent_and_verified(self):
        self.store.create(create_run("run-backup", "project-1"))
        expected = self.store.append_stage("run-backup", "WF-1", wf1_payload(), expected_revision=0)
        backup_path = Path(self.temp.name) / "backup.sqlite3"
        self.assertEqual(self.store.backup_to(backup_path), backup_path)
        restored = SQLiteRunStore(backup_path)
        self.assertEqual(restored.load("run-backup"), expected)
        self.assertEqual(restored.verify_all(), 1)

    def test_backup_refuses_to_overwrite_live_or_existing_database(self):
        self.store.create(create_run("run-backup-guard", "project-1"))
        with self.assertRaises(PersistenceError):
            self.store.backup_to(self.path)
        existing = Path(self.temp.name) / "already-there.sqlite3"
        existing.touch()
        with self.assertRaises(PersistenceError):
            self.store.backup_to(existing)

    def test_initial_run_rejects_boolean_revision_and_authority_claims(self):
        bad = create_run("bad-run", "project-1")
        bad["revision"] = False
        with self.assertRaises(PersistenceError):
            self.store.create(bad)
        bad = create_run("bad-run-2", "project-1")
        bad["authorization_verified"] = True
        with self.assertRaises(PersistenceError):
            self.store.create(bad)

    def test_initial_run_requires_protocol_version(self):
        bad = create_run("bad-run-3", "project-1")
        bad["protocol_version"] = ""
        with self.assertRaises(PersistenceError):
            self.store.create(bad)

    def test_duplicate_run_id_is_rejected(self):
        initial = create_run("run-7", "project-1")
        self.store.create(initial)
        with self.assertRaises(PersistenceError):
            self.store.create(initial)

    def test_memory_database_is_rejected_as_non_durable(self):
        with self.assertRaises(ValueError):
            SQLiteRunStore(":memory:")


if __name__ == "__main__":
    unittest.main()
