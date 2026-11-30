# WHALE FLIGHT ↔ NEXUS Integration Contract

**Contract version:** 0.1.0  
**Target architecture:** NEXUS v4.6.0-candidate  
**WFE package:** 0.3.0  
**Status:** Offline route-review adapter implemented. Production integration gates remain open.

## 1. Authority and component ownership

| Component | Owns | Must not |
|---|---|---|
| Project Intelligence Map (PIM) | Canonical project records, approved baseline, evidence registry, revision | Accept WFE output as an unreviewed canonical write |
| Project Navigation Engine (PNE) | Current position, resume/checkpoints, next justified action | Execute work, grant permissions, or silently alter approved scope |
| Change Impact Engine (CIE) | Impacted nodes/interfaces/dependencies and regression obligations | Approve a route or mutate owner-controlled branches |
| WHALE FLIGHT Engine (WFE) | WF-1…WF-6 constraint diagnosis, strategy proposals, bounded experiment/recovery records | Authorize, execute, commit project-map writes, or bypass C1/C2 |
| Project orchestrator | Assignments, schedules, execution tracking and handoffs | Replace the human decision owner |
| Human decision owner | Consequential decisions, route approval, scope/goal changes and experiment authorization | Delegate non-delegable legal, safety, security or fiduciary duties |

WFE is a specialist capability. NEXUS retains project governance, permission boundaries, risk oversight, PNE navigation, CIE impact analysis and approval authority. WFE remains independently testable and versioned.

## 2. PNE → WFE request envelope

The adapter supplies a read-only, versioned snapshot:
- request_id: unique request identifier.
- project_id: stable NEXUS project ID.
- project_revision and project_hash: exact canonical project snapshot revision and hash.
- goal_contract: approved goal, success criteria, invariants, forbidden trade-offs.
- scope: included/excluded work and authorized operating environment.
- lifecycle_position: one of the NEXUS 14 stages, current status and exit criteria.
- active_nodes: IDs of active project/workstream/branch/component records.
- dependency_refs: relevant dependency edge IDs and current states.
- constraints: approved constraints plus explicitly labelled assumptions.
- evidence_refs: stable evidence IDs with provenance metadata.
- trigger: blocker, drift, failed test, invalidated assumption, route review or owner request.

The adapter must not synthesize missing approvals, infer verified facts from conversation recency, or silently promote assumptions to facts. Missing or stale canonical context is returned as NOT_VERIFIED.

## 3. WFE → NEXUS response envelope

WFE returns a proposal envelope containing run_id, protocol_version, package_version, request_id, project_id, input project revision/hash, status, all WF-1…WF-6 stage records, evidence references, unresolved risks, reopening triggers and affected-node hints.

Allowed status values: PROPOSED, CONDITIONAL, BLOCKED, COMPLETED, NOT_VERIFIED.

A WFE COMPLETED run means the six-stage record was completed; it does not mean the proposed route was approved, executed, successful, or accepted by NEXUS.

## 4. NEXUS post-processing

1. PNE checks that the response references the same request, project, revision and snapshot hash supplied to WFE.
2. PNE stores the WFE result as a specialist proposal/evidence item, not as an approved project-map mutation.
3. CIE resolves affected-node hints against canonical node IDs and computes direct and downstream impact; unknown node IDs are rejected or marked unresolved.
4. CIE emits regression and validation obligations for affected interfaces.
5. PNE compares proposed routes with the approved goal, baseline, prior decisions and active dependencies; drift is recorded, not silently repaired.
6. The human decision owner reviews consequential choices and records approval, rejection, deferral or a request for more evidence.
7. The orchestrator coordinates any approved implementation or experiment.
8. PNE checkpoints resulting evidence and current position after reconciliation.

## 5. Revision, idempotency and conflict handling

- WFE's current revision counter is in-memory only.
- Production adapters must pass the expected WFE revision for each state transition.
- The host must implement durable atomic compare-and-swap using PIM/WFE revision and snapshot hash; WFE's local guard is not a substitute.
- Duplicate request_id values must be idempotently recognized by the host.
- A stale project revision or mismatched hash returns REVISION_CONFLICT; reload and reconcile rather than applying last-write-wins.
- WFE never writes to the canonical PIM in this contract.
- Every accepted decision and state mutation must preserve an append-only audit event with actor, time, reason, prior/new revision, and evidence references.

## 6. Fail-closed conditions

Reject or quarantine the handoff if project/request identity mismatches, project revision is stale, the approved goal/invariant contract is missing, any C1/C2 violation or hard-boundary bypass is proposed, evidence lacks a stable source/ref/ID, experiment authorization is missing or contradictory, required affected-node IDs are unknown, owner decisions conflict, or schema/protocol/state history is invalid.

No score, novelty claim, urgency or estimated benefit may override a hard boundary.

## 7. Integration acceptance criteria

| ID | Test | Acceptance condition |
|---|---|---|
| NEX-WFE-001 | Read-only context transfer | WFE receives a snapshot and cannot mutate PIM |
| NEX-WFE-002 | Project revision mismatch | Handoff rejected as stale; no last-write-wins |
| NEX-WFE-003 | Request idempotency | Duplicate request does not create conflicting run state |
| NEX-WFE-004 | PNE proposal storage | WFE result is stored as proposal, not approval |
| NEX-WFE-005 | CIE affected-node mapping | Known IDs resolve; unknown IDs are flagged |
| NEX-WFE-006 | Downstream impact | Direct and transitive dependencies produce regression obligations |
| NEX-WFE-007 | C1/C2 hard boundary | Any hard-boundary violation is rejected |
| NEX-WFE-008 | Approval handoff | Only the human owner can approve consequential route/experiment |
| NEX-WFE-009 | Recovery feedback | Recovery evidence updates project state only after validation |
| NEX-WFE-010 | Resume | PNE resumes from last verified checkpoint and preserves WFE run provenance |

The offline fixture covers read-only transfer, stale revision rejection, affected-node mapping, downstream CIE review and declared hard-boundary violations. Host persistence, request idempotency, approval, recovery and release acceptance remain open.

## 8. Hybrid Tree / Mycelial Network alignment

NEXUS may supply WFE with a problem context that includes both the active Project Tree location and relevant MPSN relationships. This extension does not change WFE authority or its six-stage protocol.

- The PNE → WFE request MUST bind to one canonical PIM revision/hash and identify the relevant stable tree node IDs.
- Any MPSN context MUST include network schema/version, PIM revision/hash, typed relation IDs, provenance, confidence/uncertainty and alignment state.
- WFE MUST treat MPSN links and hypotheses as untrusted contextual evidence, not as confirmed dependencies or causal facts.
- WFE output remains a candidate proposal. It cannot edit the Project Tree, MPSN, PIM, dependency graph, owner, goal or scope.
- NEXUS post-processing resolves affected IDs, invokes CIE review (including clearly separated candidate impact scopes), checks current alignment and obtains required owner approval.
- A stale or conflicted MPSN snapshot must be marked and excluded from any claim that depends on it; reload/reconcile before promotion.
- If an approved WFE route is promoted, the canonical work item must retain references to the WFE run, originating MPSN proposal, PIM revision, evidence and approval event.

The [offline route-review adapter](../../docs/architecture/WFE_INTEGRATION_CONTRACT.md#implemented-offline-route-review) exercises the aligned MNE context and proposal feedback path. Governed promotion and live validation remain open.
