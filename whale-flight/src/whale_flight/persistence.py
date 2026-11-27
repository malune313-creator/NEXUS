"""Durable SQLite run storage with optimistic concurrency and an append-only hash chain.

This adapter is local persistence, not an identity, authorization, or distributed
coordination service. Use a shared transactional database/host for multi-node use.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Mapping

from .workflow import STAGES, WorkflowError, advance_stage


class PersistenceError(RuntimeError):
    """Raised when durable state cannot be safely read or written."""


class RevisionConflict(PersistenceError):
    """Raised when a caller attempts to write from a stale run revision."""

    def __init__(self, expected: int, actual: int) -> None:
        self.expected = expected
        self.actual = actual
        super().__init__(f"revision conflict: expected {expected}, current revision is {actual}")


class IntegrityError(PersistenceError):
    """Raised when stored state or its event chain fails integrity checks."""


def _canonical(value: Any) -> str:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise PersistenceError(f"value is not canonical JSON data: {exc}") from exc


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class SQLiteRunStore:
    """SQLite-backed run store with transactional revision checks.

    The database file is intended for a single host/process family. Every write
    uses BEGIN IMMEDIATE and an expected revision. Events cannot be updated or
    deleted through ordinary SQL because database triggers reject those writes.
    """

    def __init__(self, path: str | Path, timeout: float = 10.0) -> None:
        if str(path) == ":memory:":
            raise ValueError("use a file-backed SQLite database for durable run storage")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.path = str(path)
        self.timeout = timeout
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=self.timeout, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute(f"PRAGMA busy_timeout = {int(self.timeout * 1000)}")
        conn.execute("PRAGMA synchronous = FULL")
        return conn

    def _initialize(self) -> None:
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    run_json TEXT NOT NULL,
                    state_hash TEXT NOT NULL,
                    genesis_hash TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    run_id TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    stage TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL,
                    PRIMARY KEY (run_id, revision),
                    FOREIGN KEY (run_id) REFERENCES runs(run_id)
                )
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS events_no_update
                BEFORE UPDATE ON events
                BEGIN
                    SELECT RAISE(ABORT, 'WFE events are append-only');
                END
            """)
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS events_no_delete
                BEFORE DELETE ON events
                BEGIN
                    SELECT RAISE(ABORT, 'WFE events are append-only');
                END
            """)
        finally:
            conn.close()

    def create(self, run: Mapping[str, Any]) -> dict[str, Any]:
        """Persist a fresh revision-zero run envelope."""
        if not isinstance(run, Mapping):
            raise PersistenceError("run must be an object")
        candidate = dict(run)
        revision = candidate.get("revision")
        if (
            isinstance(revision, bool)
            or revision != 0
            or not isinstance(candidate.get("protocol_version"), str)
            or not candidate.get("protocol_version", "").strip()
            or candidate.get("current_stage") is not None
            or candidate.get("status") != "IN_PROGRESS"
            or candidate.get("stage_outputs") != {}
            or candidate.get("history") != []
            or candidate.get("authorization_verified") is not False
            or candidate.get("execution_performed") is not False
        ):
            raise PersistenceError("only a fresh, unadvanced, non-authorizing run can be created")
        run_id, project_id = candidate.get("run_id"), candidate.get("project_id")
        if not isinstance(run_id, str) or not run_id.strip():
            raise PersistenceError("run_id is required")
        if not isinstance(project_id, str) or not project_id.strip():
            raise PersistenceError("project_id is required")
        serialized = _canonical(candidate)
        digest = _sha256(serialized)
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO runs(run_id, project_id, revision, run_json, state_hash, genesis_hash) "
                "VALUES (?, ?, 0, ?, ?, ?)",
                (run_id, project_id, serialized, digest, digest),
            )
        except sqlite3.IntegrityError as exc:
            raise PersistenceError(f"run already exists or violates storage constraints: {exc}") from exc
        finally:
            conn.close()
        return json.loads(serialized)

    def _read_verified(self, conn: sqlite3.Connection, run_id: str) -> tuple[dict[str, Any], str]:
        row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            raise PersistenceError(f"run not found: {run_id}")
        if _sha256(row["run_json"]) != row["state_hash"]:
            raise IntegrityError("run state hash mismatch")
        try:
            state = json.loads(row["run_json"])
        except json.JSONDecodeError as exc:
            raise IntegrityError("stored run JSON is invalid") from exc
        if not isinstance(state, dict):
            raise IntegrityError("stored run state is not an object")
        if state.get("run_id") != run_id or state.get("project_id") != row["project_id"]:
            raise IntegrityError("stored run identity does not match its index")
        state_revision = state.get("revision")
        if (
            isinstance(state_revision, bool)
            or not isinstance(state_revision, int)
            or state_revision != row["revision"]
        ):
            raise IntegrityError("stored run revision does not match its index")
        if state.get("authorization_verified") is not False or state.get("execution_performed") is not False:
            raise IntegrityError("WFE run state cannot assert authorization or external execution")

        events = conn.execute(
            "SELECT * FROM events WHERE run_id = ? ORDER BY revision", (run_id,)
        ).fetchall()
        previous_hash = row["genesis_hash"]
        summaries: list[dict[str, Any]] = []
        for expected_revision, event_row in enumerate(events, start=1):
            if event_row["revision"] != expected_revision:
                raise IntegrityError("event revisions are not contiguous")
            if event_row["previous_hash"] != previous_hash:
                raise IntegrityError("event hash chain predecessor mismatch")
            try:
                event = json.loads(event_row["event_json"])
            except json.JSONDecodeError as exc:
                raise IntegrityError("stored event JSON is invalid") from exc
            if not isinstance(event, dict):
                raise IntegrityError("stored event is not an object")
            expected_hash = _sha256(previous_hash + "\n" + _canonical(event))
            if event_row["event_hash"] != expected_hash:
                raise IntegrityError("event hash mismatch")
            event_revision = event.get("revision")
            if (
                isinstance(event_revision, bool)
                or not isinstance(event_revision, int)
                or event_revision != expected_revision
                or event.get("stage") != event_row["stage"]
                or event.get("stage") != STAGES[expected_revision - 1]
                or not isinstance(event.get("payload"), dict)
            ):
                raise IntegrityError("event index does not match event content")
            if event.get("status") != "recorded":
                raise IntegrityError("event status is invalid")
            summaries.append({
                "revision": expected_revision,
                "stage": event["stage"],
                "status": "recorded",
            })
            previous_hash = expected_hash

        if len(events) != row["revision"]:
            raise IntegrityError("event count does not match run revision")
        if state.get("history") != summaries:
            raise IntegrityError("run history does not match append-only events")
        return state, previous_hash

    def load(self, run_id: str) -> dict[str, Any]:
        conn = self._connect()
        try:
            state, _ = self._read_verified(conn, run_id)
            return state
        finally:
            conn.close()

    def append_stage(
        self,
        run_id: str,
        stage: str,
        payload: Mapping[str, Any],
        *,
        expected_revision: int,
    ) -> dict[str, Any]:
        """Atomically validate, append and persist one stage at the expected revision."""
        if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 0:
            raise PersistenceError("expected_revision must be a non-negative integer")
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            state, previous_hash = self._read_verified(conn, run_id)
            actual = state["revision"]
            if expected_revision != actual:
                raise RevisionConflict(expected_revision, actual)
            updated = advance_stage(
                state, stage, payload, expected_revision=expected_revision
            )
            event = {
                "revision": updated["revision"],
                "stage": stage,
                "status": "recorded",
                "payload": dict(payload),
            }
            event_json = _canonical(event)
            event_hash = _sha256(previous_hash + "\n" + event_json)
            conn.execute(
                "INSERT INTO events(run_id, revision, stage, event_json, previous_hash, event_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (run_id, updated["revision"], stage, event_json, previous_hash, event_hash),
            )
            run_json = _canonical(updated)
            conn.execute(
                "UPDATE runs SET revision = ?, run_json = ?, state_hash = ? WHERE run_id = ?",
                (updated["revision"], run_json, _sha256(run_json), run_id),
            )
            conn.execute("COMMIT")
            return updated
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def events(self, run_id: str) -> list[dict[str, Any]]:
        """Return verified event payloads in revision order."""
        conn = self._connect()
        try:
            self._read_verified(conn, run_id)
            rows = conn.execute(
                "SELECT event_json FROM events WHERE run_id = ? ORDER BY revision",
                (run_id,),
            ).fetchall()
            return [json.loads(row["event_json"]) for row in rows]
        finally:
            conn.close()

    def verify(self, run_id: str) -> bool:
        """Verify the state hash, event hash chain and history consistency."""
        conn = self._connect()
        try:
            self._read_verified(conn, run_id)
            return True
        finally:
            conn.close()

    def verify_all(self) -> int:
        """Verify every run in the database and return the number checked."""
        conn = self._connect()
        try:
            run_ids = [
                row["run_id"]
                for row in conn.execute("SELECT run_id FROM runs ORDER BY run_id").fetchall()
            ]
            for run_id in run_ids:
                self._read_verified(conn, run_id)
            return len(run_ids)
        finally:
            conn.close()

    def backup_to(self, destination: str | Path) -> Path:
        """Create a consistent SQLite backup and verify every copied run.

        Existing destinations and the live database path are never overwritten.
        """
        target_path = Path(destination)
        if target_path.resolve() == Path(self.path).resolve():
            raise PersistenceError("backup destination must differ from the live database")
        if target_path.exists():
            raise PersistenceError("backup destination already exists")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        self.verify_all()
        source = self._connect()
        target = sqlite3.connect(str(target_path), timeout=self.timeout)
        try:
            source.backup(target)
        except Exception:
            target.close()
            source.close()
            target_path.unlink(missing_ok=True)
            raise
        else:
            target.close()
            source.close()
        try:
            copied = SQLiteRunStore(target_path, timeout=self.timeout)
            copied.verify_all()
        except Exception:
            target_path.unlink(missing_ok=True)
            raise
        return target_path
