# MNE Delivery Plan — NEXUS 14-Stage Lifecycle

**Status:** Active delivery plan; design baseline drafted, implementation not started  
**Branch:** `feature/whale-flight-core`  
**Parent architecture:** `NXS-ARCH-HIA-001`  
**Design spec:** `MNE_DESIGN_SPEC.md`

## Delivery rule

The project-level 14-stage lifecycle governs the full MNE workstream. Within each stage, use the smaller branch funnel (define → research → design → build → test → integrate → accept/release). A funnel is not a substitute for a lifecycle stage. No stage is marked complete without its exit evidence. No merge to `main` without explicit owner approval.

## 14-stage execution tracker

| # | NEXUS lifecycle stage | MNE work | Exit evidence | Status |
|---:|---|---|---|---|
| 1 | System Mapping | Map PIM, Tree, Dependency Engine, PNE, CIE, WFE, Store and Governance boundaries | Component/interface map and authority matrix | IN PROGRESS |
| 2 | Research | Review graph semantics, provenance, revisioning, canonicalization and safe traversal requirements | Decision log with trade-offs and risks | PLANNED |
| 3 | Exploration | Compare graph representations, event models, cycle policies and query budgets | Alternatives and rejected options | PLANNED |
| 4 | Evaluation | Evaluate determinism, safety, complexity, compatibility and testability | Scored evaluation and selected baseline | PLANNED |
| 5 | Requirements & Specification | Finalize entity/edge registry, endpoint matrix, state transitions and APIs | Approved versioned contract | IMPLEMENTED BASELINE — OWNER REVIEW REQUIRED |
| 6 | Modeling | Define typed schemas, canonical serialization, revision/hash envelope and event model | Schema fixtures and model invariants | PARTIAL — SCHEMA + CONTRACT VALIDATOR IMPLEMENTED |
| 7 | Architecture Design | Define package boundaries, adapters, read-only projection and integration contracts | ADR and interface contracts | PLANNED |
| 8 | Engineering | Implement pure domain engine and immutable operations | Code + unit tests | NOT STARTED |
| 9 | Validation | Schema, property, deterministic, negative and adversarial tests | Reproducible test evidence | NOT STARTED |
| 10 | Problem Diagnosis & Resolution | Resolve defects and rerun affected branch plus regression | Defect ledger and rerun evidence | NOT STARTED |
| 11 | Integration & System Testing | Integrate Tree/PIM projection, PNE/CIE read-only consumers | Exact-head CI and integration evidence | NOT STARTED |
| 12 | Optimization | Profile traversal, serialization and memory; tune explicit budgets | Benchmarks and regression-safe changes | NOT STARTED |
| 13 | Completion & Release | Owner acceptance, docs/status/PR evidence, release gate | Signed/recorded acceptance; no automatic merge | NOT STARTED |
| 14 | Monitoring & Maintenance | Integrity checks, stale-snapshot monitoring, recovery and compatibility policy | Operational runbook and maintenance cadence | NOT STARTED |

## Component work breakdown

### MNE-01 — Domain contract and schemas
- [x] Authority boundary and non-goals documented.
- [x] Snapshot, vertex, edge, proposal and conflict concepts specified.
- [x] Relation registry and dependency separation specified.
- [x] Alignment states and revision contract specified.
- [ ] Finalize endpoint-kind compatibility matrix.
- [ ] Add machine-readable JSON Schemas and schema fixtures.

### MNE-02 — Read-only PIM projection
- [ ] Build stable PIM reference vertices from a validated PIM revision.
- [ ] Preserve canonical node IDs and evidence references.
- [ ] Produce deterministic snapshot envelope and content hash.
- [ ] Verify stale/hash mismatch behavior.
- [ ] No writes to PIM.

### MNE-03 — Typed exploration domain
- [ ] Add vertex/edge validation and relation registry.
- [ ] Add append-only revisioned events and idempotency.
- [ ] Add conflict/quarantine lifecycle.
- [ ] Add bounded deterministic typed traversal.
- [ ] Enforce provenance and cycle rules.

### MNE-04 — Proposal lifecycle
- [ ] Add proposal records and transitions.
- [ ] Require support/contradiction references and goal/hard-boundary checks.
- [ ] Keep accepted proposal distinct from canonical PIM mutation.
- [ ] Do not implement promotion in this slice.

### MNE-05 — Read-only integration
- [ ] PNE consumes aligned revision-bound view only.
- [ ] CIE reports exploratory candidate impact separately from canonical dependency/interface impact.
- [ ] Tree moves preserve IDs and trigger revalidation.
- [ ] WFE receives read-only context and returns proposals only.

### MNE-06 — Acceptance and release
- [ ] Unit/schema/property/adversarial tests.
- [ ] Exact-commit GitHub Actions pass.
- [ ] Update implementation status and PR body with exact evidence.
- [ ] Owner review; PR remains draft until explicitly accepted.

## Required gates

1. Unknown relation types, schema versions and endpoint kinds fail closed.
2. Stale PIM/network revisions block writes and approval use.
3. Exploratory edges never become canonical dependencies by implication.
4. Conflicting evidence remains visible.
5. Traversal is typed, bounded and deterministic.
6. Writes are append-only, idempotency-aware and revision-checked.
7. No direct tree/PIM mutation, task dispatch or experiment execution.
8. No false ALIGNED state after partial failure.
9. Every claim of implementation/test/integration is backed by exact commit and CI evidence.

## Current honest progress

- Architecture mapping: prior HIA document exists.
- MNE technical design: first design baseline drafted in this delivery slice.
- Implementation: 0%.
- MNE tests: 0%.
- Integration: 0%.
- Release acceptance: not started.

Percentages are stage estimates, not a claim of product completion.
