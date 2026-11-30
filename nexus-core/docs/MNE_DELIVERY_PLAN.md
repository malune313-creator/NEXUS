# MNE Delivery Plan — NEXUS 14-Stage Lifecycle

**Workstream:** Mycelial Network Engine (MNE)  
**Parent architecture:** `NXS-ARCH-HIA-001`  
**Branch:** `feature/whale-flight-core`  
**Latest adversarial code-test head:** `7c5e4b56782c89d947e25d9d41b5e3a552a5450f`  
**Latest exact-head CI:** [Run 46487201495](https://github.com/malune313-creator/NEXUS/actions/runs/46486780061) — successful on the adversarial code-test head  
**Release state:** Not accepted, not released, PR remains Draft

## Delivery rule

The project-level 14-stage lifecycle governs the full MNE workstream. Within each stage, use the branch funnel: define → research → design → build → test → integrate → accept/release. No stage is complete without exit evidence. No merge to `main` without explicit owner approval.

## 14-stage execution tracker

| # | Lifecycle stage | MNE work | Status |
|---:|---|---|---|
| 1 | System Mapping | Map PIM, Tree, Dependency Engine, PNE, CIE, WFE, Store and Governance boundaries | BASELINE DOCUMENTED |
| 2 | Research | Review graph semantics, provenance, revisioning, canonicalization and safe traversal | BASELINE DOCUMENTED; domain review remains open |
| 3 | Exploration | Compare graph representations, event models, cycle policies and query budgets | BASELINE DOCUMENTED |
| 4 | Evaluation | Evaluate determinism, safety, complexity, compatibility and testability | BASELINE DOCUMENTED; comparative performance evaluation not run |
| 5 | Requirements & Specification | Entity/edge registry, endpoint matrix, state transitions and APIs | IMPLEMENTED BASELINE; OWNER REVIEW REQUIRED |
| 6 | Modeling | Typed schemas, canonical serialization, revision/hash envelope and event model | IMPLEMENTED BASELINE; OWNER REVIEW REQUIRED |
| 7 | Architecture Design | Package boundaries, read-only projection, alignment and integration contracts | IMPLEMENTED |
| 8 | Engineering | Domain operations, proposal lifecycle and hybrid adapters | MNE-01…05 IMPLEMENTED |
| 9 | Validation | Schema, deterministic, negative and integration tests | ADVERSARIAL CODE-TEST CI PASSED; final docs-inclusive exact-head CI still required |
| 10 | Problem Diagnosis & Resolution | Resolve defects and rerun affected branch plus regression | ACTIVE; no known CI failure at verified head |
| 11 | Integration & System Testing | Tree/PIM projection, PNE/CIE read-only consumers and WFE handoff | ADAPTER CONTRACTS TESTED; host runtime and provider invocation incomplete |
| 12 | Optimization | Profile traversal, serialization and memory; tune explicit budgets | NOT STARTED |
| 13 | Completion & Release | Acceptance review, final evidence, owner approval and release gate | NOT STARTED |
| 14 | Monitoring & Maintenance | Integrity checks, stale-snapshot monitoring, recovery and compatibility policy | NOT STARTED |

## Component delivery

### MNE-01 — Domain contract and schemas
- [x] Authority boundary, snapshot/vertex/edge/proposal/conflict concepts.
- [x] Relation registry and endpoint-kind compatibility matrix.
- [x] JSON Schema Draft 2020-12 and executable semantic validation.
- [x] Contract tests and public API exports.
- [ ] Owner review and semantic contract freeze.

### MNE-02 — Read-only PIM projection
- [x] Stable PIM reference vertices for nodes, evidence, decisions and interface contracts.
- [x] Canonical BLOCKS/REQUIRES dependencies only; other dependency kinds explicitly excluded.
- [x] Deterministic snapshot, PIM revision/content hash, tamper and stale-binding checks.
- [x] Tree move/reorder preserves stable vertex identity; parentage is not converted to graph edges.
- [x] Focused tests and exact-head CI coverage.
- [ ] Owner review.

### MNE-03 — Typed exploration domain
- [x] Append-only, revision-checked VERTEX_ADDED / EDGE_ADDED events.
- [x] Event ID idempotency, SHA-256 chain, contiguous revisions and snapshot integrity.
- [x] Bounded deterministic typed breadth-first traversal.
- [x] Exploratory-only vertex creation; no canonical PIM mutation or dispatch authority.
- [ ] Conflict/quarantine lifecycle mutations (deferred to a separately specified slice).
- [ ] Owner review.

### MNE-04 — Proposal lifecycle
- [x] Append-only DRAFT proposal creation and explicit lifecycle transitions.
- [x] Goal/support/contradiction/constraint references and host-recorded PASS boundary assessment before review.
- [x] Host-verified decision references for final decisions; actor metadata is not authentication.
- [x] Accepted proposals remain distinct from canonical PIM mutation.
- [x] Focused lifecycle tests included in the NEXUS Core regression suite.
- [ ] Authenticated host authorization adapter and owner review.

### MNE-05 — Hybrid Tree / PNE / CIE / WHALE FLIGHT integration
- [x] Same-revision alignment monitor for canonical reference coverage and dependency parity.
- [x] External knowledge references remain separate from canonical PIM references.
- [x] Tree parentage remains canonical; graph dependencies remain a separate relation.
- [x] CIE canonical impact is isolated from MNE exploratory candidate paths.
- [x] PNE → WFE handoff includes deterministic next-action recommendation and is revision/hash-bound and read-only.
- [x] Missing goal invariants/forbidden trade-offs fail closed; C6 requires a discriminating test.
- [x] Focused integration tests.
- [x] Exact documentation-inclusive branch-head CI: run 46277522067, 76/76 WHALE FLIGHT tests, 132/132 NEXUS Core tests, schema meta-validation and governance validator all passed.
- [ ] Owner review.

### MNE-06 — Adversarial acceptance and release
- [ ] Complete structured adversarial review against every required gate below.
- [x] Add negative tests for truncated/reordered event logs, cross-project snapshots and snapshot-content tampering.
- [x] Require WFE constraint evidence to resolve to canonical PIM evidence or an MNE evidence/external-knowledge reference; reject unresolved and duplicate references.
- [x] Add regression coverage for corrupted PIM write rejection, project initialization at revision zero, deep tree traversal, canonical MNE vertex IDs, malformed snapshots, and detached WFE handoff data.
- [ ] Continue gap-based negative/property testing where the current suite does not prove an invariant.
- [ ] Review proposal decision immutability, authorization trust boundary and replay semantics.
- [ ] Review cross-project references, stale PIM/network state, tampering, truncation, reordering and event-log completeness.
- [ ] Review C1/C2 hard-boundary preservation and C6 assumption-test requirements at the WFE boundary.
- [ ] Reconcile code, schema, docs, CI workflow and public exports.
- [x] Adversarial code-test candidate passed CI (run 46486780061).
- [ ] Run exact-head CI after all MNE-06 code/documentation changes.
- [ ] Owner review and explicit acceptance.
- [ ] Keep PR Draft until owner explicitly approves; no automatic merge.

## Required gates

1. Unknown relation types, schema versions and endpoint kinds fail closed.
2. Stale PIM/network revisions block writes and consumer handoffs.
3. Exploratory edges never become canonical dependencies by implication.
4. Conflicting evidence remains visible; uncertainty is not silently converted to proof.
5. Traversal is typed, deterministic and globally bounded per integration request.
6. Writes are append-only, idempotency-aware and revision-checked.
7. No direct tree/PIM mutation, task dispatch or experiment execution from MNE.
8. No false ALIGNED state after partial failure or incomplete canonical coverage.
9. Every implementation/test/integration claim is backed by exact commit and CI evidence.
10. Actor identifiers and caller-supplied decision references are not authentication; trusted host authorization is required.
11. A successful CI run is not owner acceptance, production readiness or release approval.

## Current boundaries

MNE-05 supplies pure, read-only adapters. The local SQLite `ProjectStore`
can also persist MNE independently of WFE reviews. An append commits the
event and network snapshot in one transaction after checking the current
PIM revision and alignment. The host still authenticates actors and supplies
trusted decision references. Governed promotion, cross-service transactions,
production runtime, dispatch and experiment execution remain open.

### Local MNE persistence

1. Call `create_mne_network(project_id, created_at=..., expected_pim_revision=...)`
   to persist the canonical projection for the current PIM revision.
2. Call `append_mne_event` with expected PIM and network revisions. The
   store delegates to existing exploration and proposal rules. Replaying a
   previously applied identical event on the same PIM revision adds no row.
3. Call `load_mne_network(project_id, network_id, pim_revision=...)` for a
   verified snapshot and complete event log. Pass both to the hybrid review
   or stored WFE review.

When the PIM advances, the previous network remains available for audit and
cannot accept additional events. Creating a network for the new PIM revision
starts a fresh projection. Exploratory records are retained in the historical
network and require explicit reconciliation before they can be used on the
new revision. Hashes detect inconsistent records in this local store. A
privileged database operator can rewrite unanchored history.


The latest exact-head CI proves the repository's configured test and governance workflows pass on the recorded branch head. It does not constitute independent security review, benchmark evidence, owner acceptance, production deployment or release.

Percentages are stage estimates, not a claim of product completion.
