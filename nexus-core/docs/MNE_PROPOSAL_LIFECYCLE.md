# MNE-04 — Proposal Lifecycle

**Status:** Implemented candidate; exact-head CI and owner review pending.  
**Authority:** Exploratory proposal recording only. Canonical PIM remains authoritative.

## Lifecycle

- New proposals are append-only and must begin as `DRAFT`.
- `DRAFT → READY_FOR_REVIEW` requires a review packet: at least one goal reference, at least one support reference, explicit support/contradiction and constraint lists, and a host-recorded hard-boundary assessment of `PASS` linked to a canonical `DECISION_REF`.
- Contradictions are never erased or treated as outweighed. An empty contradiction list is explicit and permitted; any known contradiction must be retained.
- `READY_FOR_REVIEW → ACCEPTED | REJECTED | DEFERRED | INCONCLUSIVE` requires a canonical decision reference present in the host-supplied `authorized_decision_refs` set. The host must authenticate the actor and verify decision scope before constructing that set.
- `DEFERRED` and `INCONCLUSIVE` may return to review after new evidence; `ACCEPTED`, `REJECTED` and `WITHDRAWN` are terminal.
- `WITHDRAWN` is available from DRAFT, READY_FOR_REVIEW, DEFERRED and INCONCLUSIVE without an approval decision.

## Safety and authority boundaries

- `actor_ref` is audit metadata, not authentication.
- A `DECISION_REF` vertex is a reference, not proof of authorization by itself.
- The core trusts only the host-provided authorization set; an untrusted caller must never populate it.
- The hard-boundary assessment is an externally recorded assessment. MNE records and requires it; MNE does not independently certify legal, security, safety or physical constraints.
- Acceptance does not edit PIM, tree parentage, goal/scope, ownership, canonical dependencies or task status.
- No promotion, dispatch, execution, experiment execution or automatic PIM mutation is implemented.
- The host must atomically persist the returned snapshot and complete event log. This slice remains in-memory.

## Event contract

- `PROPOSAL_ADDED`: payload contains exactly one DRAFT proposal.
- `PROPOSAL_TRANSITIONED`: payload contains proposal ID, target lifecycle and nullable decision reference.
- Events use the same append-only hash chain, contiguous network revision, PIM revision binding and idempotency envelope as MNE-03.
- Proposal references must resolve to vertices in the same snapshot. Goal refs must be PIM node references; constraint refs must be constraint or PIM node references; support/contradiction refs must be evidence, observation or external-knowledge references; decision refs must be decision references.

## Deliberate non-goals for this slice

No proposal editing/version supersession, automated scoring, evidence truth adjudication, policy evaluation engine, authenticated RBAC, durable MNE event store, promotion transaction, PNE/CIE/WFE integration or release acceptance.
