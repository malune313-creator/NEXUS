"""SQLite single-host project store with CAS, audit chain and immutable PNE checkpoints."""
from __future__ import annotations
import hashlib, json, sqlite3
from pathlib import Path
from typing import Any
from .engine import RevisionConflict, ValidationError, apply_event, validate_project_map
from .navigation import create_checkpoint, reconcile_checkpoint

class StoreIntegrityError(RuntimeError):
    pass

def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

class ProjectStore:
    """Local durable store; not distributed or tamper-proof against privileged DB rewrites."""
    def __init__(self, path: str | Path):
        if str(path) == ":memory:":
            raise ValueError("file-backed storage required")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS projects(
                project_id TEXT PRIMARY KEY, revision INTEGER NOT NULL,
                project_json TEXT NOT NULL, project_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_events(
                project_id TEXT NOT NULL, sequence INTEGER NOT NULL, event_json TEXT NOT NULL,
                previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL,
                PRIMARY KEY(project_id,sequence),
                FOREIGN KEY(project_id) REFERENCES projects(project_id)
            );
            CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON project_events
                BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON project_events
                BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TABLE IF NOT EXISTS project_checkpoints(
                project_id TEXT NOT NULL, checkpoint_id TEXT NOT NULL,
                project_revision INTEGER NOT NULL, created_at TEXT NOT NULL,
                checkpoint_json TEXT NOT NULL, checkpoint_hash TEXT NOT NULL,
                PRIMARY KEY(project_id, checkpoint_id),
                FOREIGN KEY(project_id) REFERENCES projects(project_id)
            );
            CREATE INDEX IF NOT EXISTS checkpoints_by_revision
                ON project_checkpoints(project_id, project_revision);
            CREATE TRIGGER IF NOT EXISTS checkpoints_no_update BEFORE UPDATE ON project_checkpoints
                BEGIN SELECT RAISE(ABORT,'immutable checkpoint'); END;
            CREATE TRIGGER IF NOT EXISTS checkpoints_no_delete BEFORE DELETE ON project_checkpoints
                BEGIN SELECT RAISE(ABORT,'immutable checkpoint'); END;
            """)

    def _connect(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=FULL")
        return c

    def create(self, project: dict[str, Any]) -> None:
        validate_project_map(project)
        if project["revision"] != 0:
            raise ValidationError("new projects must start at revision zero")
        encoded = _canonical(project)
        try:
            with self._connect() as c:
                c.execute("BEGIN IMMEDIATE")
                c.execute("INSERT INTO projects VALUES(?,?,?,?)",
                          (project["project_id"], project["revision"], encoded, _sha(encoded)))
                c.commit()
        except sqlite3.IntegrityError as exc:
            raise RevisionConflict("project already exists") from exc

    def load(self, project_id: str) -> dict[str, Any]:
        with self._connect() as c:
            row = c.execute("SELECT revision,project_json,project_hash FROM projects WHERE project_id=?",
                            (project_id,)).fetchone()
        if row is None:
            raise KeyError(project_id)
        rev, encoded, digest = row
        if _sha(encoded) != digest:
            raise StoreIntegrityError("snapshot hash mismatch")
        p = json.loads(encoded)
        if p.get("revision") != rev or p.get("project_id") != project_id:
            raise StoreIntegrityError("snapshot metadata mismatch")
        validate_project_map(p)
        return p

    def append_event(self, project_id: str, event: dict[str, Any], *, expected_revision: int) -> dict[str, Any]:
        with self._connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT revision,project_json,project_hash FROM projects WHERE project_id=?",
                            (project_id,)).fetchone()
            if row is None:
                c.rollback()
                raise KeyError(project_id)
            rev, encoded, digest = row
            if rev != expected_revision:
                c.rollback()
                raise RevisionConflict(f"expected {expected_revision}, found {rev}")
            if _sha(encoded) != digest:
                raise StoreIntegrityError("snapshot hash mismatch")
            project = json.loads(encoded)
            if project.get("revision") != rev or project.get("project_id") != project_id:
                raise StoreIntegrityError("snapshot metadata mismatch")
            updated = apply_event(project, event, expected_revision=expected_revision)
            prior = c.execute("SELECT event_hash FROM project_events WHERE project_id=? ORDER BY sequence DESC LIMIT 1",
                              (project_id,)).fetchone()
            prev = prior[0] if prior else "GENESIS"
            ej = _canonical(event)
            eh = _sha(prev + ej)
            c.execute("INSERT INTO project_events VALUES(?,?,?,?,?)", (project_id, rev + 1, ej, prev, eh))
            pj = _canonical(updated)
            cur = c.execute("UPDATE projects SET revision=?,project_json=?,project_hash=? WHERE project_id=? AND revision=?",
                            (updated["revision"], pj, _sha(pj), project_id, expected_revision))
            if cur.rowcount != 1:
                c.rollback()
                raise RevisionConflict("compare-and-swap lost")
            c.commit()
        return updated

    def create_checkpoint(self, project_id: str, *, checkpoint_id: str, actor: str,
                          reason: str, timestamp: str) -> dict[str, Any]:
        """Atomically snapshot current project state and append an immutable checkpoint."""
        with self._connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT revision,project_json,project_hash FROM projects WHERE project_id=?",
                            (project_id,)).fetchone()
            if row is None:
                c.rollback()
                raise KeyError(project_id)
            revision, encoded, stored_hash = row
            if _sha(encoded) != stored_hash:
                c.rollback()
                raise StoreIntegrityError("snapshot hash mismatch during checkpoint creation")
            project = json.loads(encoded)
            if project.get("project_id") != project_id or project.get("revision") != revision:
                c.rollback()
                raise StoreIntegrityError("snapshot metadata mismatch during checkpoint creation")
            validate_project_map(project)
            checkpoint = create_checkpoint(project, checkpoint_id=checkpoint_id, actor=actor,
                                           reason=reason, timestamp=timestamp)
            payload = _canonical(checkpoint)
            try:
                c.execute("INSERT INTO project_checkpoints VALUES(?,?,?,?,?,?)",
                          (project_id, checkpoint_id, revision, timestamp, payload, _sha(payload)))
            except sqlite3.IntegrityError as exc:
                c.rollback()
                raise RevisionConflict("checkpoint ID already exists or checkpoint violates storage constraints") from exc
            c.commit()
            return checkpoint

    def load_checkpoint(self, project_id: str, checkpoint_id: str) -> dict[str, Any]:
        """Load and integrity-check a stored checkpoint; historical drift is allowed."""
        with self._connect() as c:
            row = c.execute(
                "SELECT project_revision,created_at,checkpoint_json,checkpoint_hash "
                "FROM project_checkpoints WHERE project_id=? AND checkpoint_id=?",
                (project_id, checkpoint_id),
            ).fetchone()
        if row is None:
            raise KeyError((project_id, checkpoint_id))
        revision, created_at, encoded, digest = row
        if _sha(encoded) != digest:
            raise StoreIntegrityError("checkpoint hash mismatch")
        checkpoint = json.loads(encoded)
        if (checkpoint.get("project_id") != project_id or
                checkpoint.get("checkpoint_id") != checkpoint_id or
                checkpoint.get("project_revision") != revision or
                checkpoint.get("created_at") != created_at):
            raise StoreIntegrityError("checkpoint storage metadata mismatch")
        # Validate the full checkpoint contract without requiring current state to match it.
        current = self.load(project_id)
        reconcile_checkpoint(current, checkpoint)
        return checkpoint

    def list_checkpoints(self, project_id: str) -> list[dict[str, Any]]:
        """Return immutable checkpoint metadata, oldest first."""
        with self._connect() as c:
            exists = c.execute("SELECT 1 FROM projects WHERE project_id=?", (project_id,)).fetchone()
            if exists is None:
                raise KeyError(project_id)
            rows = c.execute(
                "SELECT checkpoint_id,project_revision,created_at FROM project_checkpoints "
                "WHERE project_id=? ORDER BY project_revision,created_at,checkpoint_id",
                (project_id,),
            ).fetchall()
        return [{"checkpoint_id": cid, "project_revision": rev, "created_at": created}
                for cid, rev, created in rows]

    def events(self, project_id: str) -> list[dict[str, Any]]:
        with self._connect() as c:
            rows = c.execute("SELECT sequence,event_json,previous_hash,event_hash FROM project_events WHERE project_id=? ORDER BY sequence",
                             (project_id,)).fetchall()
        return [{"sequence": s, "event": json.loads(e), "previous_hash": p, "event_hash": h}
                for s, e, p, h in rows]

    def verify(self, project_id: str) -> bool:
        p = self.load(project_id)
        previous = "GENESIS"
        seq = 1
        for item in self.events(project_id):
            payload = _canonical(item["event"])
            if item["sequence"] != seq or item["previous_hash"] != previous:
                raise StoreIntegrityError("event chain linkage mismatch")
            digest = _sha(previous + payload)
            if digest != item["event_hash"]:
                raise StoreIntegrityError("event hash mismatch")
            previous = digest
            seq += 1
        if p["revision"] != seq - 1:
            raise StoreIntegrityError("history/revision mismatch")
        # Verify every checkpoint's row hash and metadata, including historical checkpoints.
        with self._connect() as c:
            rows = c.execute(
                "SELECT checkpoint_id,project_revision,created_at,checkpoint_json,checkpoint_hash "
                "FROM project_checkpoints WHERE project_id=? ORDER BY checkpoint_id", (project_id,)
            ).fetchall()
        for cid, rev, created, encoded, digest in rows:
            if _sha(encoded) != digest:
                raise StoreIntegrityError("checkpoint hash mismatch")
            cp = json.loads(encoded)
            if (cp.get("project_id") != project_id or cp.get("checkpoint_id") != cid or
                    cp.get("project_revision") != rev or cp.get("created_at") != created):
                raise StoreIntegrityError("checkpoint metadata mismatch")
            reconcile_checkpoint(p, cp)
        return True
