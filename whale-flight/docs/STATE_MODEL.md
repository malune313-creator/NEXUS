# WHALE FLIGHT — Workflow State Model

**Version:** 0.2.0 prototype  
**Status:** Design model; transition implementation exists, persistence and concurrency are external.

## 1. Run envelope

A run contains:
- `run_id`, `project_id`, and `protocol_version`;
- `status`: IN_PROGRESS or COMPLETED;
- `current_stage`: null or WF-1…WF-6;
- `stage_outputs`: validated stage records;
- `history`: stage-record events;
- `authorization_verified=false`;
- `execution_performed=false` (the WFE engine itself performs no external execution).

## 2. State transitions

```mermaid
stateDiagram-v2
    [*] --> IN_PROGRESS
    IN_PROGRESS --> WF1: valid WF-1
    WF1 --> WF2: valid WF-2
    WF2 --> WF3: valid WF-3
    WF3 --> WF4: valid WF-4
    WF4 --> WF5: valid WF-5
    WF5 --> WF6: valid WF-6 and recovery complete
    WF6 --> COMPLETED
    IN_PROGRESS --> IN_PROGRESS: invalid transition rejected; input run unchanged
    WF1 --> WF1: invalid WF-2 rejected
    WF2 --> WF2: invalid WF-3 rejected
    WF3 --> WF3: invalid WF-4 rejected
    WF4 --> WF4: invalid WF-5 rejected
    WF5 --> WF5: invalid WF-6 rejected
```

A rejected transition raises WorkflowError and returns no new state. The prior run object is not mutated by the transition function.

## 3. Stage gates

| Stage | Gate summary |
|---|---|
| WF-1 | Outcome, boundary, environment, blockage, baseline, actors, dependencies, facts, assumptions |
| WF-2 | Unique C1–C7 constraint IDs, evidence list, C6 discriminating test |
| WF-3 | Goal invariants, forbidden trade-offs, flexible means, negotiable conditions, decision owner |
| WF-4 | Unique route IDs, recognized strategy, known constraint references, reversibility, explicit risks, no C1/C2 violations |
| WF-5 | Decision owner, rationale, criteria, trade-offs, residual risks, selected route or defer/stop/escalate; experiment contract where required |
| WF-6 | Actual results, baseline comparison, unexpected effects, evidence, disposition, recovery status, owner, reopening trigger; external authorization reference if execution occurred |

## 4. Authorization semantics

- `pending`, `unknown`, or `denied` never authorize execution.
- `approved` is a recorded external assertion, not proof verified by WFE.
- An approved experiment must include an external authorization reference.
- WF-6 must match the authorization reference recorded in WF-5.
- A route proposal is never an execution command.
- The WFE engine's `execution_performed` flag remains false even when WF-6 records externally supplied execution evidence.

## 5. Recovery semantics

- A rollback disposition requires `recovery_status=restored`.
- WF-6 cannot close while recovery is `pending` or `failed`.
- A non-executed decision must use `not_applicable` or `not_needed` recovery status and cannot be marked adopted, iterated, or rolled back.
- A completed run is a completed record cycle, not proof that the project goal was achieved.

## 6. Reopening and concurrency

The current prototype has no in-place backward transition. If new evidence invalidates an earlier stage, start a new run referencing the prior run ID and superseding reason. PNE/CIE must reconcile the new run with the canonical project revision and affected nodes.

The prototype has no durable persistence, locking, optimistic concurrency, or immutable storage. Those guarantees belong to a host integration and are required before multi-user or production use.


## Revision and concurrency contract (0.2.0)

The in-memory workflow envelope carries a monotonically increasing integer revision.
Each accepted stage transition increments it by exactly one and appends a history
event containing that revision. A caller that persists or coordinates a run across
workers must pass the revision it originally read as expected_revision to
advance_stage. A mismatch is rejected as a stale-write conflict; the core does
not implement storage, atomic compare-and-swap, distributed locking, or identity
verification. Omitting expected_revision is retained only for backward-compatible
single-writer/offline use and must not be treated as concurrency-safe.


## Serialized run schema

The repository includes schemas/run.schema.json for the serializable run envelope.
The schema validates the basic stage/status envelope and prevents WFE authorization
or execution flags from being asserted as true. The Python workflow also enforces
revision/history sequence consistency. Neither schema nor in-memory validation
provides durable storage, cryptographic authenticity, or distributed locking.


## Durable local storage adapter

The package now includes an optional SQLiteRunStore adapter. It persists canonical
run JSON and append-only stage events, checks the caller's expected revision inside
a SQLite write transaction, and verifies state/event SHA-256 hashes on reads.
The adapter is local file-backed persistence; it is not a distributed database,
identity provider, authorization service, encryption layer, or backup system.
See PERSISTENCE.md for operational boundaries and usage.
