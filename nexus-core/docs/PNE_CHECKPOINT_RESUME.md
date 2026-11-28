# PNE Checkpoint Persistence and Restore Contract 1.1

## Scope
The SQLite ProjectStore now creates, persists, loads, lists and integrity-checks
immutable PNE checkpoint records. Creation is performed under a SQLite
`BEGIN IMMEDIATE` transaction, so the checkpoint is bound to one consistent
project revision and cannot race a concurrent writer using the same store.

## API
- `ProjectStore.create_checkpoint(project_id, checkpoint_id=..., actor=..., reason=..., timestamp=...)`
- `ProjectStore.load_checkpoint(project_id, checkpoint_id)`
- `ProjectStore.list_checkpoints(project_id)`
- `ProjectStore.verify(project_id)` now also verifies all checkpoint hashes and metadata.

Checkpoint IDs are unique per project. Existing checkpoints cannot be updated or
deleted through SQLite triggers. A project can advance after a checkpoint; loading
the historical checkpoint remains valid, and `reconcile_checkpoint` determines
whether revalidation or owner review is required.

## Atomicity and integrity
The checkpoint is derived from the project snapshot read inside the same write
transaction used to insert the checkpoint. The stored JSON is canonicalized and
protected by a SHA-256 content hash. The database stores redundant project ID,
checkpoint ID, revision and timestamp columns; loads compare these values to the
JSON payload. The store validates the project snapshot hash before checkpoint
creation and validates the checkpoint contract on load and full-store verification.

The store uses SQLite WAL, FULL synchronous mode, foreign keys and a local
single-host locking model. This is not distributed consensus, cryptographic
signing, external immutable anchoring, or protection against a privileged actor
who can rewrite the database and recompute hashes.

## Resume remains advisory
Persistence does not authorize task execution. `reconcile_checkpoint` always
returns `dispatch_permitted=false`; callers must perform any required evidence
revalidation and owner review. No task dispatch or external action is performed.

## Tests
The persistence tests cover round-trip, duplicate ID rejection, append-only
immutability, historical checkpoint loading after project revision advance,
hash-tamper detection and missing-record handling.
