# MNE Delivery Plan — NEXUS 14-Stage Lifecycle

**Status:** Active delivery plan; MNE-01 through MNE-05 implemented; MNE-05 exact-head CI and owner review pending  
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
| 7 | Architecture Design | Define package boundaries, adapters, read-only projection and integration contracts | ADR and interface contracts | MNE-02 projection boundary implemented |
| 8 | Engineering | Implement pure domain engine and immutable operations | Code + unit tests | PARTIAL — MNE-02 read-only projection |
| 9 | Validation | Schema, property, deterministic, negative and adversarial tests | Reproducible test evidence | CODE AND DOCUMENTATION-HEAD CI PASSED; OWNER REVIEW PENDING |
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
- [x] Finalize endpoint-kind compatibility matrix.
- [x] Add machine-readable JSON Schema and executable semantic validation.

### MNE-02 — Read-only PIM projection
- [x] Build stable PIM reference vertices from a validated PIM revision.
- [x] Preserve canonical node IDs and evidence references; project decisions and present interface contracts.
- [x] Project canonical BLOCKS/REQUIRES dependencies only; report excluded dependency types.
- [x] Produce deterministic snapshot envelope and content hash.
- [x] Verify stale revision and content-hash mismatch behavior.
- [x] Prove tree move/reorder preserves vertex identity and source PIM is not mutated.
- [x] Code-candidate CI: 76 WHALE FLIGHT tests, 82 NEXUS Core tests (14 projection tests), governance validator passed.
- [x] Exact documentation-head CI: 76 WHALE FLIGHT tests, 82 NEXUS Core tests (14 projection tests), governance validator passed.
- [ ] Owner review.

### MNE-03 — Typed exploration domain
- [x] Reuse MNE-01 strict vertex/edge schema and relation registry for all writes and queries.
- [x] Add append-only, revision-checked VERTEX_ADDED / EDGE_ADDED domain events.
- [x] Add event ID idempotency, hash-chain verification and contiguous revision checks.
- [ ] Conflict/quarantine lifecycle mutations (deferred to a separate safe slice).
- [x] Add bounded deterministic breadth-first typed traversal with explicit relation/direction/depth/expansion/result filters.
- [x] Enforce exploratory-only vertex creation, non-VERIFIED claims, provenance cycle rules and snapshot hash integrity.
- [x] Exact-head CI: 76 WHALE FLIGHT tests, 96 NEXUS Core tests (including 14 MNE-03 tests), governance validator passed.
- [ ] Owner review.

### MNE-05 — Hybrid integration
- [x] Revision-bound alignment monitor and canonical dependency reconciliation.
- [x] CIE canonical impact kept distinct from exploratory MNE paths.
- [x] PNE → WFE context packet, revision/hash bound and read-only.
- [x] 13 focused integration tests.
- [ ] Exact-head CI and owner review.

### MNE-04 — Proposal lifecycle
- [x] Add append-only DRAFT proposal creation and explicit lifecycle transitions.
- [x] Require goal references, supporting evidence, explicit contradiction/constraint lists and a host-recorded PASS hard-boundary assessment before review.
- [x] Require host-verified decision references for ACCEPTED / REJECTED / DEFERRED / INCONCLUSIVE outcomes.
- [x] Preserve contradictions and keep accepted proposals distinct from canonical PIM mutation.
- [x] Add revision checks, event hash-chain/idempotency reuse, contract validation and focused lifecycle tests.
- [ ] Exact-head CI and owner review.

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
- MNE-01: contract/schema validator implemented; owner review pending.
- MNE-02: read-only PIM projection implemented; code-candidate CI passed; exact documentation-head CI pending.
- MNE-03: typed exploration operations and bounded traversal implemented; exact-head CI passed. Conflict/quarantine lifecycle deferred.
- MNE-04: append-only proposal lifecycle implemented and code-candidate CI passed (run 46269465032). Proposal decisions require host-verified authorization references; no PIM promotion. Documentation-inclusive exact-head CI passed on `ef05cfb3aa6920eda9e311628ddafbc1ebada527` (run 46269538158); owner review remains pending.
- PNE/CIE/WFE integration: not started.
- Release acceptance: not started.

Percentages are stage estimates, not a claim of product completion.


## MNE-04 code-candidate validation

Code candidate `a88dfeace1059b6d3b1e3599a8c69c2df6117d84` passed GitHub Actions run [46269465032](https://github.com/malune313-creator/NEXUS/actions/runs/46269465032): WHALE FLIGHT 76/76, NEXUS Core 108/108 (including 12 proposal lifecycle tests), Draft 2020-12 schema meta-validation, and governance validator (9/9 invalid completion claims rejected). The run completed successfully. Documentation-inclusive exact-head CI remains required.


### MNE-04 documentation-inclusive validation

Documentation-inclusive branch head `ef05cfb3aa6920eda9e311628ddafbc1ebada527` passed GitHub Actions run [46269538158](https://github.com/malune313-creator/NEXUS/actions/runs/46269538158): 76/76 WHALE FLIGHT tests, 108/108 NEXUS Core tests, Draft 2020-12 schema meta-validation and governance validator (9/9 invalid completion claims rejected). All workflow steps completed successfully.


## MNE-05 implementation boundaries

MNE-05 adds read-only adapters only. It does not provide durable MNE persistence, authenticated RBAC, cross-store atomic commits, WFE provider execution, proposal promotion, dispatch or experiment execution. See `MNE_HYBRID_INTEGRATION.md` for the normative adapter contract.
