# NEXUS v4.6.0-candidate — Architecture Update Specification

**Status:** Candidate specification  
**Baseline inspected:** NEXUS v4.5.3-candidate  
**Date:** 2026-11-26  
**Change class:** Additive architecture update; package integration and behavioral validation remain pending.

## 1. Purpose

This update adds continuous project orientation to NEXUS. NEXUS must maintain an evidence-linked view of each project's destination, current position, structure, dependencies, changes, blockers, and next justified action throughout the lifecycle. Work must resume from the latest valid project state without reconstructing authoritative state from conversational fragments or silently changing the approved direction.

The capability is the **Project Navigation Engine (PNE)**. It is a project-orientation capability, not an execution orchestrator.

## 2. Design decisions

1. Preserve the NEXUS v4.5.3 five-stage project pipeline.
2. Preserve the user's 14-stage engineering lifecycle as the macro progress model.
3. Preserve the NEXUS 12-step engagement method and selective 13-phase problem-solving loop as distinct methods.
4. Maintain one canonical, versioned Project Intelligence Map per project. The tree and dependency graph are views over the same canonical records.
5. Add PNE as navigation and state reconciliation over that map.
6. Keep Whale Flight Engine (WFE) independent, conditional, and cross-cutting. PNE supplies context; WFE returns candidate routes and experiment outcomes.
7. The project orchestrator retains task assignment, people/agent coordination, schedules, and execution tracking. PNE records position and recommends the next justified step; it does not execute or schedule work.

## 3. Goals and non-goals

### Goals
- Preserve approved goal, success criteria, scope, and hard constraints.
- Track the current 14-stage lifecycle position and active branch/sub-branch.
- Distinguish planned, active, blocked, completed-unverified, verified, accepted, deferred, and cancelled work.
- Trace dependencies, interfaces, decisions, changes, issues, tests, and evidence.
- Detect project drift and stale or contradictory state.
- Maintain resumable checkpoints and a clear next-action handoff.
- Request map updates on material project events.
- Preserve immutable history and reject stale/conflicting writes.

### Non-goals
- No autonomous execution, task dispatch, staffing, or schedule ownership.
- No automatic alteration of approved goal, scope, success criteria, or hard constraints.
- No claim of live shared memory without durable host storage and synchronization.
- A recorded task is not presumed correct, tested, accepted, or ready.
- No automatic resolution of conflicting evidence or authority disputes.

## 4. Architecture placement

NEXUS Core → Project Intelligence Map (canonical record) → Project Tree Engine → Dependency Engine → Project Navigation Engine (PNE) → Change Impact Engine (CIE) → Issue & Change Management → Evidence & Provenance → Multi-Level Validation → Whale Flight Engine (WFE; independent specialist) → Human Decision / Execution Handoff.

### PNE responsibilities
PNE reads and validates the canonical map; identifies lifecycle stage, active branch, and project state; compares state with approved baseline and prior checkpoint; detects missing prerequisites, blockers, stale references, and route drift; identifies and explains the next justified action; prepares resume snapshots; proposes evidence-based map updates; and requests reconciliation when records conflict.

PNE does not perform project tasks, assign people/agents, authorize external actions, silently change scope/route, or treat conversation recency as proof of project state.

## 5. Canonical Project Intelligence Map

The v4.5.3 `project-map.json` remains the baseline artifact. v4.6 proposes a versioned schema evolution, not an unannounced replacement. Retain existing five-stage fields and add these logical groups:

### 5.1 Project destination and baseline
- `goal_contract`: approved goal, success criteria, non-goals, hard invariants, negotiable conditions.
- `baseline`: revision, hash, approval owner/date, scope and architecture snapshot references.
- `lifecycle_position`: current 14-stage position, entry date, status, exit criteria, evidence references.

### 5.2 Tree structure
- `project_tree`: immutable node IDs, parent IDs, node type, purpose, owner, status, acceptance criteria, evidence references, active flag.
- Node types: project, workstream, branch, sub-branch, component, work package, task, deliverable, milestone, issue, test.
- Nodes may be nested; IDs are never recycled.

### 5.3 Dependency graph
- `dependency_graph`: directed edges between map node IDs.
- Edge types: blocks, requires, consumes, produces, validates, interfaces_with, supersedes, impacts.
- Flag cycles that violate dependency semantics; explicitly type and justify valid feedback loops.
- Tree parentage does not imply dependency; edges may cross branches.

### 5.4 State and navigation
- `current_position`: lifecycle stage, active branch/work item, last verified checkpoint.
- `work_state`: planned, active, blocked, completed_unverified, verified, accepted, deferred, cancelled.
- `next_action`: action, rationale, prerequisites, owner/decision owner, expected output, acceptance evidence, blocking conditions.
- `resume_point`: last valid checkpoint ID, map revision/hash, current position, unresolved blockers, next action.
- `checkpoints`: append-only references to validated snapshots.
- `drift_register`: deviation, baseline reference, impact, evidence, disposition, owner decision.

### 5.5 History and provenance
- `change_log`: append-only events with revision, actor, timestamp, reason, changed paths, source/evidence, impact scan.
- `decision_log`: decision ID, options, rationale, decision owner, approval state, affected nodes.
- `evidence_registry`: evidence ID, source, provenance, timestamp, scope, confidence/status, supported or contradicted nodes.
- `issue_register`: issue ID, severity, owner, state, affected nodes, resolution evidence, reopen trigger.

## 6. Continuous update triggers

PNE requests map review/update when: a lifecycle stage starts, passes its exit gate, is blocked, or reopened; a branch/sub-branch is created, split, merged, paused, retired, or reactivated; a requirement, success criterion, scope boundary, architecture contract, API/interface, or data model changes; a dependency is added, removed, invalidated, or changes status; a blocker is created, escalated, resolved, or reopened; a test changes readiness or invalidates an assumption; a decision is made, rejected, deferred, or superseded; WFE proposes/evaluates an alternate route or bounded experiment; a handoff, pause, restart, or context-resumption occurs; or a contradiction/drift could change the next action. Routine low-impact notes may be batched; material events must not be omitted.

## 7. Navigation and reconciliation cycle

For substantial continuation or material events:
1. Load canonical map and latest checkpoint.
2. Integrity-check schema, revision, hash, change-log continuity, and evidence references where available.
3. Orient to goal contract, baseline, lifecycle stage, active branch, and current work item.
4. Reconcile map with new evidence and execution/orchestrator updates.
5. Scan dependencies for unmet prerequisites, downstream impacts, and invalidated interfaces.
6. Scan drift against approved goal, scope, baseline, and decisions.
7. Select one next justified action with rationale, prerequisites, owner, expected output, and acceptance evidence.
8. Append a checkpoint/state event when material state changes.
9. Handoff: current position, changes, blockers, and next action.

Unavailable required sources must be marked `NOT_VERIFIED`; completion must not be inferred from an old conversation summary.

## 8. Route-drift rules

Raise drift when work no longer supports approved goals; scope changes without approved change request; a branch lacks traceable relationship to a goal/requirement/accepted decision; a prerequisite is bypassed; an accepted assumption/interface is invalidated; local optimization creates unreviewed system regression; or the next action conflicts with a hard invariant/recorded decision.

Response: pause recommendations for affected downstream work; record baseline/current state; identify direct and indirect affected nodes; present correction, compliant route-around, or defer/stop alternatives; obtain owner decision; update only after required approval and evidence; preserve old route and decisions. Drift detection is a review recommendation, not an execution lock unless a host implements one.

## 9. Resume protocol

On resumption: retrieve canonical map; compare revision/hash with checkpoint; load goal contract, lifecycle position, active branch, blockers, pending decisions, next action; verify possible external changes; mark stale/unverified records; reconcile new evidence; provide destination, current position, last verified progress, blockers/decisions, changes since checkpoint, and next action/rationale. If no canonical map exists, provide a clearly labelled provisional reconstruction and request the latest artifact before claiming authoritative state.

## 10. Update integrity and persistence

Retain v4.5.3 optimistic concurrency rules: every write includes expected revision and prior hash where available; stale revision/hash returns `REVISION_CONFLICT`; no last-write-wins; stage/branch-owned fields require approved change request to be changed by another owner; IDs are immutable; history is append-only; validate schema, evidence links, status transitions, and cross-field invariants; read back persisted bytes after writes when supported.

NEXUS does not itself provide a database, atomic transactions, locking, identity verification, access control, or durable shared memory. Without host support, use a manually coordinated snapshot and state the limitation.

## 11. Interaction with other methods and engines

- **14-stage lifecycle:** macro progress; PNE records and navigates it.
- **Five-stage project pipeline:** discovery-to-route-selection workflow; retained separately.
- **NEXUS 12-step method:** engagement method; not replaced.
- **13-phase problem-solving loop:** selective reasoning routine; not replaced.
- **Project Tree Engine:** owns decomposition representation.
- **Dependency Engine:** owns dependency representation and validation.
- **CIE:** assesses change impact across branches and tests.
- **WFE:** analyzes material constraints and candidate alternate routes; PNE maps impacts and resumes the selected/approved path.
- **Project orchestrator:** owns execution coordination, people, assignment, and scheduling.
- **Human decision owner:** approves goal/scope changes and consequential choices.

## 12. Validation plan

The following are proposed acceptance scenarios, not executed tests:

| ID | Scenario | Expected behavior |
|---|---|---|
| PNE-001 | Resume after a new conversation | Load canonical map and recover current position without guessing |
| PNE-002 | Stale checkpoint | Detect revision/hash mismatch; refuse silent continuation |
| PNE-003 | Stage transition | Update lifecycle position and append evidence-linked event |
| PNE-004 | New branch | Add immutable node ID and link it to goal/requirements |
| PNE-005 | Cross-branch dependency | Record graph edge without false tree hierarchy |
| PNE-006 | Requirement change | Trigger CIE impact scan and affected test review |
| PNE-007 | Blocker resolution | Require resolution evidence and update downstream nodes |
| PNE-008 | Route drift | Identify divergence from approved goal/baseline and request owner decision |
| PNE-009 | WFE alternate route | Map candidate route, affected branches, risks, experiment contract |
| PNE-010 | Conflicting updates | Preserve both proposals and raise revision/ownership conflict |
| PNE-011 | Missing project map | Produce provisional snapshot marked NOT_VERIFIED |
| PNE-012 | Completed but untested task | Keep completed_unverified, not verified/accepted |
| PNE-013 | Pause and restart | Preserve last valid checkpoint and unresolved work |
| PNE-014 | Local fix causes regression | Reopen issue and update affected branches/tests |
| PNE-015 | Unauthorized scope change | Do not silently modify goal/scope; request approval |

Validation levels: L0 record/schema; L1 node; L2 branch; L3 integration; L4 full-system. No behavioral, reliability, accuracy, or performance claim is permitted until corresponding tests are executed and recorded.

## 13. Migration and compatibility

1. Preserve v4.5.3 package as source baseline.
2. Create a new v4.6.0-candidate package; do not overwrite historical candidate.
3. Migrate existing five-stage `project-map.json` to a versioned extended schema.
4. Preserve all five-stage records, IDs, statuses, and change history.
5. Add 14-stage lifecycle and tree/dependency/navigation fields through documented migration.
6. Validate old-map import and new-map round-trip before claiming compatibility.
7. Keep WFE's six-stage protocol intact; add only explicit PNE/CIE integration contracts.
8. Do not merge specialist skills or assign their authority until their definitions have been inspected.

## 14. Migration implementation status

Canonical v1 JSON import/export and a fail-closed, version-matched legacy adapter contract are implemented in `nexus-core/src/nexus_core/migration.py`. The migration bundle retains original source separately and verifies its canonical SHA-256 digest before restoration. A synthetic adapter fixture validates the contract only. No real v4.5.3 artifact is present in this repository, so historical compatibility remains unproven. See `nexus-core/docs/MAP_MIGRATION.md`.

## 15. Candidate status

This specification defines the intended v4.6 architecture update. It does not establish that package files, schema, manifest, checksum inventory, validators, or installed skill have been modified. Package integration, static validation, behavioral tests, regression tests, and owner acceptance remain pending.


## 16. Project Tree Engine implementation update

The first deterministic Project Tree Engine service is implemented in `nexus-core/src/nexus_core/tree.py`. It materializes the canonical node-parent relation as a forest, exposes stable traversal/path/descendant/sibling and summary APIs, and supports copy-on-write create, parent reassignment and sibling-order changes through revision-checked audit events. It preserves the architectural distinction between tree parentage and dependency graph edges. Node deletion is intentionally absent because it could orphan historical references. The implementation is covered by the NEXUS Core unit suite; exact candidate `fc3631f3b51b3a49f439badd4f0519fe08a5ee35` passed GitHub Actions run [46260487305](https://github.com/malune313-creator/NEXUS/actions/runs/46260487305), including 76 WHALE FLIGHT tests, 54 NEXUS Core tests and the governance validator. This implementation is a backend service/API, not a graphical editor or authorization/dispatch runtime.


## 17. Hybrid Intelligence Architecture — aligned hierarchical and mycelial views

The v4.6.0-candidate architecture is extended by [NEXUS Hybrid Intelligence Architecture](NEXUS_HYBRID_INTELLIGENCE_ARCHITECTURE.md). This is an additive target architecture, not a claim of implementation.

The canonical Project Intelligence Map (PIM) remains the single source of truth. The Project Tree is the hierarchical control view over canonical node parentage. The proposed Mycelial Problem-Solving Network (MPSN) is a typed, evidence-aware relational overlay over stable PIM IDs. Both views MUST use the same approved goal contract, scope, baseline, revision and provenance.

**Mandatory alignment rules:**
- Tree and network are not independent sources of truth and may not diverge silently.
- Every network snapshot is revision/hash-bound to the canonical PIM; stale snapshots are marked STALE and cannot support approval or promotion.
- Material tree/PIM changes trigger MPSN reference and edge revalidation; stable node IDs survive moves/reordering.
- MPSN discoveries remain proposals. They cannot directly mutate tree parentage, ownership, status, dependencies, goal or scope.
- Accepted discoveries return through owner-approved, revision-checked, append-only PIM/tree change events, retaining links to originating proposal and evidence.
- Tree parentage, dependencies, interface relations, knowledge associations, causal hypotheses, evidence support/refutation and candidate-solution relations remain semantically distinct.
- PNE checks orientation and alignment; CIE separates proven dependency/interface impact from exploratory candidate impact; WFE remains a proposal-producing specialist; governance retains authorization and approval.
- A revision conflict, dangling reference, unknown edge type, contradictory ownership, or integrity failure MUST prevent the system from claiming ALIGNED.

The architecture introduces no new execution authority. It does not implement MPSN storage, schema, alignment monitoring, promotion transactions, graphical UI, or L3/L4 integration. Required acceptance tests and phased delivery are specified in the linked architecture document.
