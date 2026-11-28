# WHALE FLIGHT — Local Persistence Adapter

**Component:** SQLiteRunStore  
**Status:** Implemented prototype; pending independent security and reliability review.

## Purpose

Provide durable, local run storage for the independent WFE engine without making
the reasoning core dependent on a hosted database or external service.

## Guarantees implemented

- File-backed SQLite database; in-memory databases are rejected.
- Canonical JSON serialization for stored run state and event payloads.
- SQLite WAL mode and FULL synchronous setting.
- Stage append is performed inside BEGIN IMMEDIATE / COMMIT transaction.
- Every append requires expected_revision; stale snapshots raise RevisionConflict.
- Run state carries a revision and is checked against the database index.
- Every stage transition creates an append-only event with a SHA-256 hash chained
  to the previous event.
- SQL triggers reject ordinary UPDATE and DELETE operations on event rows.
- Reads verify state hash, event chain, contiguous revisions, and consistency
  between event summaries and the run's history.
- A consistent SQLite backup can be created to a new path; the copied database is
  reopened and all runs are verified before the backup call succeeds.
- Failed stage validation rolls back without appending an event.

## Minimal usage

```python
from whale_flight import SQLiteRunStore, create_run

store = SQLiteRunStore("data/wfe-runs.sqlite3")
run = store.create(create_run("run-001", "project-001"))

run = store.append_stage(
    "run-001",
    "WF-1",
    {
        "intended_outcome": "Improve service reliability",
        "system_boundary": "Service API and queue",
        "environment": "Isolated staging",
        "blockage": "Queue saturation",
        "success_criteria": ["Reduce queue latency"],
        "actors": ["service owner"],
        "dependencies": ["queue"],
        "verified_facts": ["Queue depth rises under load"],
        "assumptions": ["Worker count is limiting"],
        "baseline": {"status": "measured"},
    },
    expected_revision=run["revision"],
)

assert store.verify("run-001")
```

On a subsequent transition, pass the revision from the latest successfully read
snapshot. If another writer has already advanced the run, the store raises
RevisionConflict; reload and reconcile instead of retrying with a stale revision.

## Security and operational limits

- This is a local, file-backed SQLite adapter for one host or a tightly controlled
  local process family. Do not assume safe multi-host use over a network filesystem.
- It does not authenticate users, verify decision-owner identity, grant permissions,
  or authorize experiments. Those responsibilities remain outside WFE.
- It does not encrypt the database, manage keys, rotate credentials, or provide
  backups, retention policy, disaster recovery, or availability guarantees.
- Hashes and append-only triggers help detect accidental corruption and ordinary
  row edits. They are not cryptographic proof against a privileged attacker who
  can rewrite the database, schema, triggers and all hashes. Use an external
  signature, trusted audit sink or immutable backup for stronger tamper evidence.
- The adapter does not implement distributed consensus, cross-host locks, or a
  remote database abstraction.
- Protect the database file with operating-system permissions and include it in
  a tested backup/restore policy before operational use.

## Validation coverage

The test suite covers create/reload, stage persistence, stale writers across two
store instances, simultaneous competing writers, failed-transition rollback,
state-hash tampering, append-only event triggers, duplicate IDs, rejection of
in-memory databases, and verified backup/restore via a copied database.

These are local unit tests, not a production security audit, crash-consistency
campaign, load test or multi-host integration test.
