# NEXUS Hybrid Intelligence Architecture
## Hierarchical Control + Mycelial Exploration

**Architecture ID:** NXS-ARCH-HIA-001  
**Target:** NEXUS v4.6.0-candidate  
**Status:** Proposed architecture / documentation baseline; implementation not yet started  
**Decision class:** Additive architecture extension  
**Normative language:** MUST / MUST NOT are mandatory; SHOULD / SHOULD NOT are strong defaults; MAY is optional.

## 1. Executive intent

NEXUS uses two complementary but permanently aligned structural views to solve complex project problems:

1. **Project Tree — Hierarchical Control:** the canonical hierarchy for project decomposition, ownership, lifecycle state, deliverables, milestones, and work tracking.
2. **Mycelial Problem-Solving Network (MPSN) — Relational Exploration:** a typed, evidence-aware network for discovering cross-branch and cross-domain relationships among problems, constraints, assumptions, knowledge, hypotheses, experiments, evidence, and candidate solutions.

These are not competing project maps, independent sources of truth, or alternative project-management systems. They are complementary views over one canonical, versioned **Project Intelligence Map (PIM)**.

**Alignment is a first-class architectural invariant, not a best-effort synchronization feature.** The tree preserves control and accountability; the network expands the search space for understanding and solutions. Both must remain consistent with the same approved goal, scope, constraints, identities, evidence, decisions, and project revision.

## 2. The governing principle: one project, two aligned structures

- PIM remains the sole canonical record for project identity, approved goal contract, scope, baseline, stable IDs, lifecycle position, ownership, decisions, evidence, and revision history.
- Project Tree is the authoritative hierarchical decomposition view, materialized from canonical node parentage (currently `nodes[].parent_id`).
- MPSN is a typed relational overlay over canonical PIM entities and stable IDs. It MUST NOT create a competing project hierarchy or silently duplicate canonical facts.
- Dependency relations remain semantically distinct from tree parentage and from exploratory associations.
- A network relationship is not automatically a dependency, causal fact, approval, requirement, or execution instruction.
- Any accepted structural change is committed through the PIM's revision-checked, audited change path; neither view may bypass it.

Conceptual model:

```mermaid
flowchart TB
    PIM["Canonical Project Intelligence Map"]
    GOV["NEXUS Governance / Decision Authority"]
    TREE["Project Tree — Hierarchical Control"]
    NET["Mycelial Problem-Solving Network — Relational Exploration"]
    PNE["PNE — Position, checkpoints, reconciliation"]
    CIE["CIE — Change and impact analysis"]
    WFE["WHALE FLIGHT — Constraint and route proposals"]
    ORCH["Orchestrator / Authorized human execution"]
    PIM --> TREE
    PIM --> NET
    TREE <--> PNE
    NET <--> PNE
    TREE --> CIE
    NET --> CIE
    PNE <--> WFE
    CIE --> GOV
    WFE --> GOV
    GOV -->|"approved promotion only"| PIM
    PIM --> ORCH
    ORCH -->|"observed outcomes and evidence"| PIM
```

The diagram shows logical relationships, not proof that all adapters or runtime paths currently exist.

## 3. Structural responsibilities and boundaries

### 3.1 Project Tree — control structure

The tree answers:
- What are the approved project branches, workstreams, components, tasks, and deliverables?
- Where does each work item belong, who owns it, and what is its current state?
- What is the approved decomposition and what acceptance criteria govern each node?
- Which branch is active, blocked, verified, accepted, deferred, or retired?

Tree parentage means containment/decomposition only. It MUST NOT be used to infer prerequisite order, causality, evidence support, or interface relationships.

### 3.2 Mycelial Problem-Solving Network — exploration structure

MPSN answers:
- Which problems, constraints, assumptions, knowledge records, and evidence may be related across branches?
- Which cross-domain relationships deserve investigation?
- Which hypotheses or candidate solution paths could resolve a blocker?
- What evidence supports, contradicts, or weakens a proposed relationship?
- Which discoveries may affect multiple branches or system boundaries?

MPSN proposes relationships and candidate paths. It does not own project scope, assign work, approve risk, alter canonical hierarchy, authorize experiments, or execute actions.

### 3.3 Clear authority separation

| Capability | Owns | Must not |
|---|---|---|
| PIM | Canonical records, stable IDs, approved baseline, revision and audit history | Accept unreviewed exploratory output as fact |
| Project Tree Engine | Hierarchical decomposition and tree operations | Infer dependencies from parentage |
| MPSN | Typed cross-domain relationships, hypotheses and candidate paths | Become a second source of truth or mutate the tree directly |
| Dependency Engine | Explicit prerequisite/dependency semantics and cycle validation | Treat every network association as a dependency |
| PNE | Orientation, revision reconciliation, checkpoints and next-action recommendation | Execute work or silently change approved direction |
| CIE | Impact propagation and validation obligations across affected records | Approve a solution or execute tests |
| WFE | Constraint diagnosis, strategy exploration and bounded experiment proposals | Authorize or execute experiments or commit canonical writes |
| Governance / decision owner | Policy, permissions, risk, approval and consequential decisions | Delegate non-delegable duties |
| Orchestrator / runtime | Authorized assignment, coordination and execution tracking | Treat a proposal as authorization |

## 4. Typed relationship model

Every MPSN edge MUST have an explicit, versioned type. At minimum:

| Relation type | Meaning | Dependency semantics |
|---|---|---|
| `ASSOCIATED_WITH` | Potential knowledge or contextual relationship | None |
| `SHARES_CONSTRAINT` | Entities are affected by a common constraint | None |
| `HYPOTHESIZES_CAUSE` | A causal explanation proposed for investigation | None until independently established and modelled |
| `SUPPORTS` | Evidence supports a claim/hypothesis | None |
| `CONTRADICTS` | Evidence challenges a claim/hypothesis | None |
| `DERIVED_FROM` | Record was derived from another source/record | None |
| `CANDIDATE_SOLUTION_FOR` | Proposed route may address a problem | None |
| `AFFECTS` | A possible or evidenced impact relationship | None unless separately represented as an approved dependency/interface |
| `IMPLEMENTS` | A canonical work item is intended to realize an approved decision | Not a prerequisite by itself |
| `DEPENDS_ON` | Explicit prerequisite relation | Yes; must be reconciled with the canonical Dependency Engine |

The exact schema, allowed endpoint types, directionality, cardinality, confidence semantics, and lifecycle transitions MUST be defined before executable MPSN implementation. Unknown relation types MUST fail closed or be quarantined; they MUST NOT silently degrade to generic edges.

## 5. Alignment contract — mandatory invariants

### A. Shared identity and canonical references
- Every node/endpoint reference MUST resolve to a stable canonical PIM ID or to a separately typed, registered knowledge/evidence object.
- IDs MUST NOT be regenerated when a node moves, is reordered, or changes title.
- MPSN MUST NOT create shadow copies of canonical goal, scope, owner, status, approval, or evidence facts as independently editable truth.
- External knowledge objects MUST retain source, provenance, owner, and lifecycle metadata.

### B. Shared revision and snapshot
- Every network snapshot MUST identify the exact PIM revision and canonical content hash from which it was derived.
- Every edge mutation MUST carry an expected PIM revision (and network revision where applicable), actor identity supplied by an authenticated host, reason, timestamp, and idempotency/event ID.
- Stale writes MUST return a revision conflict; last-write-wins is prohibited.
- A network view built from an older PIM revision MUST be marked `STALE` and cannot be used for an approval or promotion until reconciled.

### C. Bidirectional change awareness, single-direction authority
- Material tree/PIM changes MUST trigger MPSN reference and relationship revalidation. Moved nodes retain identity; retired, superseded, or materially changed nodes trigger review of connected edges.
- New network discoveries MUST enter a proposal queue. They become canonical project work only through explicit governance review and an audited promotion transaction.
- Accepted promotions MUST update the canonical PIM/tree and preserve a back-reference to the originating network proposal and evidence.
- The network MUST NOT directly edit `parent_id`, reorder tree nodes, change owners/statuses, alter goal/scope, or create dependencies.

### D. Semantic separation
- Tree parentage, dependency edges, interface relations, causal hypotheses, knowledge associations, evidence support, and candidate-solution links MUST remain separate types.
- No algorithm may infer a hard dependency, causal fact, approval, or verified completion solely from graph proximity, path length, centrality, or edge count.
- A candidate relation becomes an authoritative dependency only after explicit validation, correct ownership, and canonical registration.

### E. Evidence and uncertainty
- Every material exploratory edge and candidate route SHOULD record source/provenance, rationale, author, timestamp, confidence or uncertainty, validation state, and expiry/review trigger.
- Facts, interpretations, assumptions, hypotheses, and recommendations MUST be distinguishable.
- Missing, stale, conflicting, or weak evidence MUST remain visible; it MUST NOT be silently upgraded.
- Contradictory evidence is retained and surfaced for review, not overwritten by a preferred narrative.

### F. Goal, scope and hard-boundary alignment
- All exploration MUST be evaluated against the same approved goal contract, success criteria, scope, non-goals, and hard invariants.
- MPSN and WFE MUST NOT optimize a local branch in a way that silently violates system-level goals or constraints.
- Legal, safety, security, privacy, authorization, and other approved hard boundaries cannot be bypassed by a graph path or optimization score.
- Any proposed goal/scope change requires the authorized decision owner and a recorded change request.

### G. Deterministic and auditable behavior
- Canonical serialization, stable ordering, typed traversal, deterministic query semantics, and explicit cycle policy MUST be specified.
- Exploratory ranking MAY be probabilistic, but its inputs, model/provider, version, uncertainty, and rationale MUST be recorded. Ranking never grants authority.
- All canonical mutations and accepted promotions MUST be append-only audited events with revision checks.
- Deletion MUST NOT silently orphan references; use retirement/tombstone and explicit reference reconciliation.

## 6. Alignment lifecycle

1. **Orient:** PNE loads the canonical PIM, approved goal contract, current tree, network snapshot, revisions, and latest valid checkpoint.
2. **Validate alignment:** verify hashes/revisions, endpoint identity, typed relations, provenance, evidence freshness, and unresolved conflicts.
3. **Map the problem:** record the problem/blocker against the correct canonical node(s), preserving the tree as the work-control location.
4. **Explore:** MPSN discovers or receives candidate cross-domain relations, hypotheses, and routes; all are explicitly proposals.
5. **Challenge constraints:** WFE may analyze relevant constraints and return candidate strategies/experiments with provenance and unresolved risks.
6. **Impact scan:** CIE resolves affected canonical nodes, interfaces, dependencies, tests and evidence; it reports obligations but does not execute tests or mutate evidence.
7. **Governance review:** validate goal fit, evidence, safety, legality, security, privacy, permissions, cost, reversibility, system-wide impact, and owner authority.
8. **Promote or reject:** accepted proposals are converted into concrete canonical change requests/work items; rejected, deferred, and inconclusive proposals remain auditable.
9. **Commit and reconcile:** apply approved PIM/tree changes with expected revision and append-only events; rebuild/revalidate the affected network view.
10. **Checkpoint and learn:** PNE records the reconciled state and next justified action; observed outcomes update evidence and may reopen prior hypotheses.

## 7. Alignment states and conflict handling

The implementation MUST distinguish at least:
- `ALIGNED`: network and tree views reference the same current canonical revision and all required integrity checks pass.
- `STALE`: network snapshot is behind the canonical PIM revision; revalidation is required.
- `CONFLICTED`: incompatible edits, evidence, ownership, or relation semantics require reconciliation.
- `INVALID`: schema, reference, provenance, or invariant violation; affected operations are blocked.
- `NOT_VERIFIED`: required source or check is unavailable.

No state may be inferred as ALIGNED merely because IDs happen to resolve. Unknown or orphaned endpoints, untyped edges, hash mismatches, invalid relation semantics, or unresolved ownership conflicts prevent ALIGNED status. The host may quarantine affected edges while preserving the rest of a valid snapshot; it must not silently discard them.

## 8. PNE, CIE and WFE integration

- **PNE** reads both views against one PIM revision, reports alignment state, detects stale snapshots, preserves checkpoints, and recommends the next justified action. It does not synchronize by blind overwrite.
- **CIE** begins from canonical changed nodes/interfaces and may traverse registered MPSN relations to discover additional *candidate impact scopes*. It must label these separately from proven dependency/interface propagation. It emits review/test obligations and coverage gaps; it does not run tests.
- **WFE** receives a read-only, revision-bound problem context and returns proposals. Its output is stored as specialist evidence/proposal, never as a canonical tree mutation or approval.
- **Governance** decides whether a candidate route can be promoted. Human approval remains required for consequential decisions.
- **Orchestrator/runtime** acts only on canonical approved work with explicit authorization. Exploratory edges are never executable instructions.

## 9. Failure, recovery and security requirements

- On revision mismatch, pause promotion and reload/reconcile; never merge stale state silently.
- On partial promotion failure, use an atomic transaction or a recoverable staged protocol; never leave a half-updated tree/network pair represented as aligned.
- On lost network data, rebuild only from retained canonical/provenanced source records; do not invent relationships.
- On corrupted or unverifiable network snapshots, quarantine and restore from a verified backup/event history; retain the last known-good revision.
- Enforce authenticated identity, least privilege, project-level authorization, tenant isolation where applicable, secret protection, and audit integrity in the host. An actor string in an event is not authentication.
- Treat model/provider-generated relationships as untrusted proposals. Validate schema, references, permissions, evidence, and policy independently.
- No autonomous external execution, experiment authorization, production mutation, or irreversible action is introduced by this architecture.

## 10. Required acceptance tests before implementation can be called integrated

| ID | Scenario | Required result |
|---|---|---|
| HIA-001 | Tree and network load same PIM revision | ALIGNED only after full integrity validation |
| HIA-002 | PIM revision advances | Network becomes STALE until reconciled |
| HIA-003 | Tree node moved/reordered | Stable IDs retained; network references remain valid; no false dependency inferred |
| HIA-004 | Node retired/superseded | Connected edges are reviewed/quarantined; no silent orphaning |
| HIA-005 | Unknown endpoint or relation type | Reject/quarantine; never report ALIGNED |
| HIA-006 | Exploratory association crosses branches | No dependency is created by implication |
| HIA-007 | Candidate solution promoted | Owner approval, evidence, CIE obligations and audited PIM/tree event required |
| HIA-008 | Stale concurrent promotion | Revision conflict; no last-write-wins |
| HIA-009 | Contradictory evidence | Both records retained and conflict surfaced |
| HIA-010 | WFE proposal | Stored as proposal; cannot mutate tree or authorize execution |
| HIA-011 | CIE network traversal | Candidate impacts separated from proven dependency/interface impacts |
| HIA-012 | Partial failure during promotion | Atomic rollback or explicit recoverable pending state; never false ALIGNED |
| HIA-013 | Unauthorized actor | Write denied by host authorization |
| HIA-014 | Goal/scope/hard-boundary conflict | Promotion blocked pending authorized decision |
| HIA-015 | Checkpoint/resume | PNE restores the same PIM revision and reports network alignment/drift |
| HIA-016 | Deterministic rebuild | Same canonical inputs produce stable serialization and traversal results |

These are proposed acceptance criteria, not executed tests.

## 11. Phased delivery plan

1. **Specification and alignment contract:** approve entity/edge taxonomy, schema, authority, revision and promotion semantics.
2. **Data-model design:** define versioned node/edge schemas, provenance, confidence, lifecycle, alignment state and canonical serialization.
3. **Read-only projection:** build deterministic network views from PIM without writes; verify referential and revision integrity.
4. **Exploration operations:** add typed edge/hypothesis/route proposals with append-only event history and no direct tree mutation.
5. **PNE/CIE integration:** revision reconciliation, alignment reporting, candidate-impact propagation and clear separation from dependency impact.
6. **Governed promotion:** atomic, revision-checked proposal-to-work-item workflow with owner approval and audit trail.
7. **WFE integration:** revision-bound context and proposal envelopes; no execution authority.
8. **Adversarial validation:** run HIA acceptance tests, regression, failure injection, concurrency, migration, security and recovery checks.
9. **Owner review and release:** only after evidence-led completion gates; main remains unchanged until explicit approval.

Do not skip the read-only projection and alignment checks to build a flashy visualization first.

## 12. Current implementation status and non-claims

As of this specification:
- Project Tree Engine exists as a deterministic Python backend API over canonical node parentage.
- PIM validation, dependency graph checks, PNE checkpoint foundations, CIE impact planning, and WFE foundations exist within their documented scopes.
- No Mycelial Problem-Solving Network engine, network schema, edge store, alignment monitor, proposal-promotion transaction, or graphical network/tree interface is implemented by this document.
- No executable end-to-end integration between MPSN, Project Tree, PNE, CIE, WFE, governance, and runtime is claimed.
- Existing limitations for authentication/RBAC, distributed persistence, external audit anchoring, orchestrator/runtime, security review and L3/L4 validation remain.

This document establishes an intended architecture and acceptance contract only. Implementation status must change only when code, tests, exact-commit CI evidence, documentation and owner review support the claim.

## 13. Decision record

The architectural decision is to adopt **one canonical Project Intelligence Map with two permanently aligned views: hierarchical control and mycelial relational exploration**. The views are complementary, not peers competing for authority. Canonical state and governance remain above both. Exploratory discoveries become project work only through a validated, approved, revision-checked promotion path.


## 14. MNE technical design baseline

The architecture is now decomposed into an implementation-ready design workstream:

- [MNE technical design specification](../../nexus-core/docs/MNE_DESIGN_SPEC.md)
- [MNE delivery plan](../../nexus-core/docs/MNE_DELIVERY_PLAN.md)
- [MNE snapshot schema v1.0.0](../../nexus-core/schemas/mne-snapshot.schema.json)

The selected engine is a typed, provenance-aware, revision-bound relational overlay. It preserves the Project Tree as canonical hierarchy, distinguishes exploratory relations from approved dependencies, requires deterministic bounded traversal, retains contradictory evidence, and treats all discoveries as proposals. First implementation slice is a read-only PIM projection. The schema and specification are design artifacts only; no MNE executable implementation or test evidence is claimed.
