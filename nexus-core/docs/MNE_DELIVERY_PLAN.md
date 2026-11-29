# MNE Delivery Plan — NEXUS 14-Stage Lifecycle

**Status:** MNE-01 through MNE-05 implemented; MNE-05 code-candidate CI passed; documentation-inclusive exact-head CI and owner review pending.  
**Branch:** `feature/whale-flight-core`  
**Parent architecture:** `NXS-ARCH-HIA-001`  
**Design spec:** `MNE_DESIGN_SPEC.md`

## Delivery rule

The project-level 14-stage lifecycle governs the full MNE workstream. Within each stage, use the smaller branch funnel (define → research → design → build → test → integrate → accept/release). No stage is marked complete without exit evidence. No merge to `main` without explicit owner approval.

## 14-stage execution tracker

| # | Lifecycle stage | MNE work | Status |
|---:|---|---|---|
| 1 | System Mapping | Map PIM, Tree, Dependency Engine, PNE, CIE, WFE, Store and Governance boundaries | BASELINE DOCUMENTED |
| 2 | Research | Review graph semantics, provenance, revisioning, canonicalization and safe traversal | BASELINE DOCUMENTED; further research ongoing |
| 3 | Exploration | Compare graph representations, event models, cycle policies and query budgets | BASELINE DOCUMENTED |
| 4 | Evaluation | Evaluate determinism, safety, complexity, compatibility and testability | BASELINE DOCUMENTED |
| 5 | Requirements & Specification | Finalize entity/edge registry, endpoint matrix, state transitions and APIs | IMPLEMENTED BASELINE; OWNER REVIEW REQUIRED |
| 6 | Modeling | Define typed schemas, canonical serialization, revision/hash envelope and event model | IMPLEMENTED; OWNER REVIEW REQUIRED |
| 7 | Architecture Design | Define package boundaries, adapters, read-only projection and integration contracts | MNE-02 + MNE-05 ADAPTERS IMPLEMENTED |
| 8 | Engineering | Implement pure domain engine, immutable operations and integration adapters | MNE-01…05 IMPLEMENTED |
| 9 | Validation | Schema, deterministic, negative and adversarial tests | CODE-CANDIDATE CI PASSED; FINAL EXACT-HEAD CI TRACKED BY PR |
| 10 | Problem Diagnosis & Resolution | Resolve defects and rerun affected branch plus regression | ACTIVE AS DEFECTS ARISE |
| 11 | Integration & System Testing | Integrate Tree/PIM projection, PNE/CIE read-only consumers | ADAPTER CONTRACTS TESTED; HOST RUNTIME INCOMPLETE |
| 12 | Optimization | Profile traversal, serialization and memory; tune explicit budgets | NOT STARTED |
| 13 | Completion & Release | Owner acceptance, docs/status/PR evidence, release gate | NOT STARTED |
| 14 | Monitoring & Maintenance | Integrity checks, stale-snapshot monitoring, recovery and compatibility policy | NOT STARTED |

## Component delivery

### MNE-01 — Domain contract and schemas
- [x] Authority boundary, non-goals, snapshot/vertex/edge/proposal/conflict concepts.
- [x] Relation registry and endpoint-kind compatibility matrix.
- [x] Machine-readable JSON Schema and executable semantic validation.
- [x] Contract validation tests and public API exports.
- [ ] Owner review.

### MNE-02 — Read-only PIM projection
- [x] Stable PIM reference vertices for nodes, evidence, decisions and interface contracts.
- [x] Canonical BLOCKS/REQUIRES dependencies only; other dependency kinds explicitly excluded.
- [x] Deterministic snapshot, PIM revision/content hash, tamper and stale-binding checks.
- [x] Tree move/reorder preserves stable vertex identity; parentage is not converted to graph edges.
- [x] Projection tests and CI evidence.
- [ ] Owner review.

### MNE-03 — Typed exploration domain
- [x] Append-only, revision-checked VERTEX_ADDED / EDGE_ADDED events.
- [x] Event ID idempotency, SHA-256 chain, contiguous revisions and snapshot integrity.
- [x] Bounded deterministic typed breadth-first traversal.
- [x] Exploratory-only vertex creation; no canonical PIM mutation or dispatch authority.
- [ ] Conflict/quarantine lifecycle mutations (deferred to a separate safe slice).
- [ ] Owner review.

### MNE-04 — Proposal lifecycle
- [x] Append-only DRAFT proposal creation and explicit lifecycle transitions.
- [x] Goal/support/contradiction/constraint references and host-recorded PASS boundary assessment before review.
- [x] Host-verified decision references for final decisions; actor metadata is not authentication.
- [x] Accepted proposals remain distinct from canonical PIM mutation.
- [x] 12 focused lifecycle tests; exact-head CI included in the current core regression.
- [ ] Owner review.

### MNE-05 — Hybrid Tree / PNE / CIE / WHALE FLIGHT integration
- [x] Same-revision alignment monitor for canonical reference coverage and dependency parity.
- [x] External knowledge references remain separate from canonical PIM references.
- [x] Tree parentage remains canonical; graph dependencies remain a separate relation.
- [x] CIE canonical impact is isolated from exploratory MNE candidate paths.
- [x] PNE → WFE handoff includes the deterministic next-action recommendation, is revision/hash-bound and read-only; missing goal invariants/forbidden trade-offs fail closed.
- [x] Explicit C1-C7 constraint input; C6 requires a discriminating test.
- [x] 17 focused integration tests.
- [x] Code-candidate CI for the preceding adapter slice: 76/76 WHALE FLIGHT tests, 124/124 NEXUS Core tests, schema meta-validation and governance validator passed (run 46277231897). Final 17-test exact-head validation is tracked by PR CI.
- [ ] Documentation-inclusive exact-head CI.
- [ ] Owner review.

### MNE-06 — Acceptance and release
- [ ] Complete adversarial/property test review and close remaining defects.
- [ ] Verify exact-head CI after final documentation changes.
- [ ] Owner review and explicit acceptance.
- [ ] Keep PR Draft until owner explicitly approves; no automatic merge.

## Required gates

1. Unknown relation types, schema versions and endpoint kinds fail closed.
2. Stale PIM/network revisions block writes and consumer handoffs.
3. Exploratory edges never become canonical dependencies by implication.
4. Conflicting evidence remains visible.
5. Traversal is typed, deterministic and globally bounded per integration request.
6. Writes are append-only, idempotency-aware and revision-checked.
7. No direct tree/PIM mutation, task dispatch or experiment execution.
8. No false ALIGNED state after partial failure.
9. Every implementation/test/integration claim is backed by exact commit and CI evidence.

## Current boundaries

MNE-05 supplies pure, read-only adapter functions. It does not provide durable MNE event storage, authenticated RBAC, cross-store atomic transactions, a production PNE runtime, WFE provider invocation, proposal promotion, dispatch or experiment execution. The host must persist the MNE snapshot and complete event log atomically and authenticate all actors.

Percentages are stage estimates, not a claim of product completion.
