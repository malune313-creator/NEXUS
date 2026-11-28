"""SQLite single-host project store with CAS and hash-chained append-only events."""
from __future__ import annotations
import hashlib, json, sqlite3
from pathlib import Path
from typing import Any
from .engine import RevisionConflict, apply_event, validate_project_map

class StoreIntegrityError(RuntimeError): pass
def _canonical(value: Any) -> str: return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)

class ProjectStore:
    """Local durable store; not distributed or tamper-proof against privileged DB rewrites."""
    def __init__(self,path:str|Path):
        if str(path)==":memory:": raise ValueError("file-backed storage required")
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS projects(project_id TEXT PRIMARY KEY,revision INTEGER NOT NULL,project_json TEXT NOT NULL,project_hash TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS project_events(project_id TEXT NOT NULL,sequence INTEGER NOT NULL,event_json TEXT NOT NULL,previous_hash TEXT NOT NULL,event_hash TEXT NOT NULL,PRIMARY KEY(project_id,sequence),FOREIGN KEY(project_id) REFERENCES projects(project_id));
            CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON project_events BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON project_events BEGIN SELECT RAISE(ABORT,'append only'); END;
            """)
    def _connect(self):
        c=sqlite3.connect(self.path,timeout=10,isolation_level=None); c.execute("PRAGMA foreign_keys=ON"); c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA synchronous=FULL"); return c
    def create(self,project:dict[str,Any])->None:
        validate_project_map(project); encoded=_canonical(project); digest=hashlib.sha256(encoded.encode()).hexdigest()
        try:
            with self._connect() as c:
                c.execute("BEGIN IMMEDIATE"); c.execute("INSERT INTO projects VALUES(?,?,?,?)",(project["project_id"],project["revision"],encoded,digest)); c.commit()
        except sqlite3.IntegrityError as exc: raise RevisionConflict("project already exists") from exc
    def load(self,project_id:str)->dict[str,Any]:
        with self._connect() as c: row=c.execute("SELECT revision,project_json,project_hash FROM projects WHERE project_id=?",(project_id,)).fetchone()
        if row is None: raise KeyError(project_id)
        rev,encoded,digest=row
        if hashlib.sha256(encoded.encode()).hexdigest()!=digest: raise StoreIntegrityError("snapshot hash mismatch")
        p=json.loads(encoded)
        if p.get("revision")!=rev or p.get("project_id")!=project_id: raise StoreIntegrityError("snapshot metadata mismatch")
        validate_project_map(p); return p
    def append_event(self,project_id:str,event:dict[str,Any],*,expected_revision:int)->dict[str,Any]:
        with self._connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT revision,project_json FROM projects WHERE project_id=?",(project_id,)).fetchone()
            if row is None: c.rollback(); raise KeyError(project_id)
            rev,encoded=row
            if rev!=expected_revision: c.rollback(); raise RevisionConflict(f"expected {expected_revision}, found {rev}")
            updated=apply_event(json.loads(encoded),event,expected_revision=expected_revision)
            prior=c.execute("SELECT event_hash FROM project_events WHERE project_id=? ORDER BY sequence DESC LIMIT 1",(project_id,)).fetchone()
            prev=prior[0] if prior else "GENESIS"; ej=_canonical(event); eh=hashlib.sha256((prev+ej).encode()).hexdigest()
            c.execute("INSERT INTO project_events VALUES(?,?,?,?,?)",(project_id,rev+1,ej,prev,eh))
            pj=_canonical(updated); ph=hashlib.sha256(pj.encode()).hexdigest()
            cur=c.execute("UPDATE projects SET revision=?,project_json=?,project_hash=? WHERE project_id=? AND revision=?",(updated["revision"],pj,ph,project_id,expected_revision))
            if cur.rowcount!=1: c.rollback(); raise RevisionConflict("compare-and-swap lost")
            c.commit()
        return updated
    def events(self,project_id:str)->list[dict[str,Any]]:
        with self._connect() as c: rows=c.execute("SELECT sequence,event_json,previous_hash,event_hash FROM project_events WHERE project_id=? ORDER BY sequence",(project_id,)).fetchall()
        return [{"sequence":s,"event":json.loads(e),"previous_hash":p,"event_hash":h} for s,e,p,h in rows]
    def verify(self,project_id:str)->bool:
        p=self.load(project_id); previous="GENESIS"; seq=1
        for item in self.events(project_id):
            payload=_canonical(item["event"])
            if item["sequence"]!=seq or item["previous_hash"]!=previous: raise StoreIntegrityError("event chain linkage mismatch")
            digest=hashlib.sha256((previous+payload).encode()).hexdigest()
            if digest!=item["event_hash"]: raise StoreIntegrityError("event hash mismatch")
            previous=digest; seq+=1
        if p["revision"]!=seq-1: raise StoreIntegrityError("history/revision mismatch")
        return True
