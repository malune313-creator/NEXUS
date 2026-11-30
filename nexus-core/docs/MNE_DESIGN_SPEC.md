# Mycelial Network Engine (MNE) — Technical Design Specification

**Document ID:** NXS-DES-MNE-001  
**Target:** NEXUS v4.6.0-candidate  
**Status:** Design baseline for owner review; implementation not started  
**Architecture parent:** NEXUS Hybrid Intelligence Architecture (NXS-ARCH-HIA-001)  
**Authority:** Additive, exploratory, non-executing subsystem

## 1. Purpose and non-goals

MNE is the typed relational exploration engine over the canonical Project Intelligence Map (PIM). It discovers, records, queries and validates cross-branch relationships without replacing the Project Tree or becoming a second source of project truth.

MNE MUST:
- preserve stable references to canonical PIM nodes and registered knowledge/evidence objects;
- distinguish facts, observations, assumptions, hypotheses, interpretations and candidate solutions;
- preserve provenance, uncertainty, contradiction and lifecycle;
- produce deterministic snapshots and typed traversal results;
- bind every snapshot and write to explicit PIM and network revisions;
- return proposals and impact candidates only.

MNE MUST NOT:
- own or shadow-edit canonical goal, scope, node parentage, owner, status, acceptance, decisions or dependencies;
- infer causality, dependency, approval, completion or truth from graph proximity, scores or path length;
- execute tasks, experiments, external actions or promotion;
- silently discard unknown, stale, contradictory or orphaned records.

The engine is not an AI model. A future reasoning provider may suggest candidate records, but all inputs are untrusted and must pass the same deterministic validators.

## 2. Authority and canonical ownership

| Information | Canonical owner | MNE behavior |
|---|---|---|
| Project goal, scope, invariants, lifecycle | PIM / Governance | Read-only context |
| Parent-child hierarchy | Project Tree Engine | Read-only projection |
| Approved prerequisite dependencies | Dependency Engine / PIM | Read-only; explicit reconciliation |
| Evidence source records | PIM evidence registry / evidence service | Reference and annotate; never overwrite |
| Exploratory hypotheses and relations | MNE | Owns versioned exploratory records |
| Proposal acceptance/rejection | Governance / authorized owner | MNE records decision reference |
| Work dispatch and external execution | Authorized runtime | No authority |

A tree parent relation, dependency, causal hypothesis, evidence relation and knowledge association are different semantics. MNE MUST NOT normalize them into one generic edge class.

## 3. Canonical MNE snapshot envelope

A serialized snapshot MUST contain these top-level fields:

| Field | Type | Rule |
|---|---|---|
| `schema_version` | string | Exact supported version, initially `1.0.0` |
| `project_id` | string | Must equal PIM project ID |
| `network_id` | string | Stable network identity within project |
| `network_revision` | integer | Non-negative monotonic revision |
| `pim_revision` | integer | Exact canonical PIM revision used |
| `pim_content_hash` | string | SHA-256 of canonical PIM serialization |
| `created_at` | timestamp | RFC 3339 with timezone |
| `vertices` | array | Stable typed records |
| `edges` | array | Stable typed relationships |
| `proposals` | array | Candidate solution/change proposals |
| `conflicts` | array | Explicit unresolved conflicts |
| `quarantine` | array | Records withheld from trusted traversal |
| `event_head` | string or null | Last verified MNE event identifier/hash |
| `content_hash` | string | Hash over canonical snapshot excluding this field |

Canonical serialization uses UTF-8 JSON, sorted object keys, stable array ordering by immutable ID (and deterministic secondary keys), normalized timestamps, no NaN/Infinity, and no implicit locale-dependent ordering. Hash algorithm and canonicalization version are explicit metadata. Hashes detect accidental mutation; they are not signatures, trusted timestamps or external immutable anchors.

## 4. Vertex model

Each vertex has:
- `vertex_id`: immutable, globally unique within project/network;
- `kind`: `PIM_NODE_REF`, `EVIDENCE_REF`, `DECISION_REF`, `INTERFACE_REF`, `HYPOTHESIS`, `OBSERVATION`, `ASSUMPTION`, `CONSTRAINT`, `QUESTION`, `EXTERNAL_KNOWLEDGE_REF`, or `SOLUTION_CANDIDATE`;
- `canonical_ref`: required for reference kinds; points to a registered PIM object and is never a copied editable canonical record;
- `title` and optional `description`: descriptive content, not authoritative facts;
- `provenance`: source type, source reference/URI where permitted, author/actor reference, observed/recorded timestamps, extraction method and source hash where available;
- `epistemic_status`: `OBSERVED`, `ASSERTED`, `ASSUMED`, `HYPOTHESIS`, `INFERRED`, `VERIFIED`, `REFUTED`, or `UNKNOWN`;
- `confidence`: optional calibrated numeric value in [0,1], accompanied by method and assessor; absent means unknown, never default 1.0;
- `lifecycle`: `DRAFT`, `ACTIVE`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, `SUPERSEDED`, `EXPIRED`, or `QUARANTINED`;
- `validity`: optional valid-from, valid-until and review-after timestamps;
- `tags`: sorted, non-authoritative labels.

PIM reference vertices MUST resolve to a stable PIM ID at the bound revision. A title or display label is never a reference key. External knowledge objects require provenance and a registered owner/source policy.

## 5. Edge model and relation semantics

Every edge MUST declare:
- immutable `edge_id`;
- `source_vertex_id` and `target_vertex_id`;
- exact `relation_type` from the versioned registry below;
- `directionality` (`DIRECTED` or `UNDIRECTED`);
- `epistemic_status`, `lifecycle`, provenance, rationale and timestamps;
- optional confidence with method/assessor;
- optional `supersedes_edge_id`, never destructive replacement.

Initial relation registry:

| Relation | Direction | Meaning | Authority |
|---|---|---|---|
| `ASSOCIATED_WITH` | undirected | Contextual/knowledge association | Exploratory |
| `SHARES_CONSTRAINT` | undirected | Both entities relate to a registered constraint | Exploratory |
| `HYPOTHESIZES_CAUSE` | directed | Source is a proposed cause of target | Hypothesis only |
| `SUPPORTS` | directed | Source evidence/observation supports target claim | Evidence relation |
| `CONTRADICTS` | directed | Source challenges target claim | Conflict-aware |
| `DERIVED_FROM` | directed | Source record was derived from target source | Provenance |
| `CANDIDATE_SOLUTION_FOR` | directed | Source candidate may address target problem | Proposal only |
| `AFFECTS` | directed | Candidate or evidenced impact relation | Not a dependency |
| `IMPLEMENTS` | directed | Canonical work item is intended to realize an approved decision | Informational |
| `DEPENDS_ON` | directed | Explicit proposed or reconciled prerequisite | Requires separate canonical dependency approval |

Unknown relation types MUST be rejected or quarantined. No fallback to `ASSOCIATED_WITH` is allowed. The endpoint-kind compatibility matrix is part of the versioned registry; invalid endpoint pairs fail validation.

### Dependency promotion rule

An MNE `DEPENDS_ON` edge is exploratory until independently validated, authorized and registered in the PIM Dependency Engine. MNE never writes canonical dependencies. Graph algorithms MUST exclude exploratory `DEPENDS_ON` edges from executable scheduling and PNE prerequisite calculations. Only canonical dependency records have scheduling authority.

## 6. Proposal model

A proposal contains immutable `proposal_id`, target PIM references, candidate change/work description, originating vertex/edge IDs, supporting and contradicting evidence references, goal-fit assessment, hard-boundary assessment, CIE impact-plan reference/revision, WFE analysis reference where relevant, reversibility/cost/risk notes, requested decision owner, lifecycle and decision reference.

Lifecycle: `DRAFT` → `READY_FOR_REVIEW` → `ACCEPTED` / `REJECTED` / `DEFERRED` / `INCONCLUSIVE` / `WITHDRAWN`. Transitions require expected network revision, actor, reason, timestamp and unique event ID. `ACCEPTED` records a governance decision; it does not itself mutate PIM. A separate governed promotion transaction is outside the first MNE release.

## 7. Alignment and validation contract

Alignment states are `ALIGNED`, `STALE`, `CONFLICTED`, `INVALID`, `NOT_VERIFIED`.

A snapshot is `ALIGNED` only if all of the following hold:
1. project/network IDs match the host;
2. PIM revision and canonical content hash match the current PIM;
3. schema and relation registry versions are supported;
4. all required references resolve at the bound revision;
5. no invalid endpoint, untyped edge, hash mismatch or unresolved blocking conflict exists;
6. provenance and lifecycle requirements pass;
7. canonical dependency reconciliation passes.

A PIM revision/hash change makes the snapshot `STALE`; it is not automatically rewritten. Missing source/check capability yields `NOT_VERIFIED`, never ALIGNED. Malformed records yield `INVALID`. Contradictory evidence or semantically incompatible edits yield `CONFLICTED`. Invalid/stale/quarantined data cannot feed approvals or proposal promotion.

Revalidation produces a report and explicit actions (retain, mark stale, quarantine, supersede, request owner review). It does not invent missing endpoints or evidence.

## 8. Traversal and query semantics

MNE supports deterministic queries:
- one-hop neighbors filtered by relation, direction, epistemic status and lifecycle;
- bounded multi-hop paths with explicit allowed relation types and maximum depth;
- cross-branch candidate discovery from canonical PIM node references;
- evidence neighborhood for a claim/hypothesis, returning both support and contradiction;
- candidate-solution retrieval for a problem;
- constraint overlap and shared-blocker discovery.

Every query MUST specify relation filters and maximum depth; implicit unbounded traversal is prohibited. Results include the path, edge types, provenance references, uncertainty, PIM/network revisions and alignment state. Traversal order is deterministic (relation type, target ID, edge ID). Cycles are allowed for exploratory relations, but each path query tracks visited vertices and has a hard depth/expansion budget. A cycle is not a causal loop or dependency cycle unless the canonical dependency validator independently establishes that fact.

## 9. Revisioned operations and event model

Initial operations are read-only projection, add vertex, add edge, update lifecycle, record conflict, quarantine/unquarantine with reason, add proposal, and transition proposal. All writes:
- require `expected_pim_revision` and `expected_network_revision`;
- require authenticated host actor context (the core accepts an actor reference but does not authenticate it);
- require reason, timezone-aware timestamp, unique event ID and idempotency handling;
- are copy-on-write or transactional;
- append an immutable event with prior/new revision and content hash;
- reject stale revisions; last-write-wins is forbidden;
- validate the entire resulting snapshot before commit.

The first implementation is a deterministic in-memory/domain engine plus canonical serialization and tests. Persistence adapter is a later gated slice; no assumption of distributed transactions is made.

## 10. Cycle and semantic policy

- Exploratory association, support, contradiction and candidate links may form cycles.
- Provenance `DERIVED_FROM` cycles are invalid.
- Hypothesis causal cycles are allowed as competing hypotheses but must be labeled as unverified; they cannot become causal facts by traversal.
- Canonical dependency cycles are rejected by the existing PIM validator; MNE cannot override this.
- `DEPENDS_ON` proposal cycles are reported as candidate conflicts and cannot be promoted without resolution.
- Parentage remains exclusively in Project Tree.

## 11. Security, privacy and resource limits

MNE core performs deterministic validation, not authentication. The host MUST enforce project authorization, least privilege, privacy/secret redaction and source access policies. External/provider content is untrusted. Queries require explicit depth and result budgets. Large graphs need pagination and cancellation at the host layer. Sensitive source content should be referenced rather than copied. Audit hashes are not a substitute for signatures or external anchoring.

## 12. Acceptance criteria for the first implementation slice

- MNE snapshot schema validates and rejects unknown versions/fields where strict mode is selected.
- Stable IDs and canonical PIM references survive tree moves/reorders.
- Snapshot hash and deterministic serialization are reproducible.
- Revision mismatch produces STALE/RevisionConflict and cannot mutate state.
- Unknown relations and invalid endpoint-kind pairs are rejected/quarantined.
- Contradictory evidence is retained and surfaced.
- Typed bounded traversal is deterministic and cannot imply dependencies.
- Provenance cycles are rejected; exploratory cycles do not crash traversal.
- Event replay, duplicate IDs, orphan references and malformed timestamps are rejected.
- Every write is append-only, revision-checked and validates before commit.
- No operation can edit PIM/tree or execute work.
- Rebuild from identical inputs yields identical canonical output.

## 13. Deferred scope

Not in first implementation: graph database, distributed persistence, graphical visualization, AI ranking, autonomous experiments, runtime dispatch, automatic dependency promotion, multi-user collaboration, authenticated RBAC, cryptographic signatures, external audit anchoring, production operations and L3/L4 integration.

## 14. Design decision

Adopt MNE as a typed, provenance-aware, revision-bound relational overlay in the same canonical PIM governance boundary as Project Tree. It is exploratory by default; canonical project control remains hierarchical and authoritative. All transitions from discovery to work require explicit governance.


## 15. v1.0.0 endpoint compatibility and executable contract

The normative relation-to-endpoint matrix is maintained in [MNE_RELATION_REGISTRY.md](MNE_RELATION_REGISTRY.md). The implementation in `nexus_core.mne_contract` performs JSON Schema validation plus cross-record semantic checks.

The v1.0.0 contract fixes relation directionality and endpoint kinds; requires canonical references for reference-kind vertices; optionally resolves those references against the exact host-supplied PIM reference set; rejects duplicate IDs, dangling endpoints, self-edges, invalid proposal/conflict references and active provenance cycles; and requires confidence methodology metadata when confidence is supplied.

The validator is read-only. It does not authenticate actors, accept proposals, mutate PIM/tree/dependencies, or dispatch work. JSON Schema and semantic validation are both required: the portable schema alone cannot express all cross-record invariants.
