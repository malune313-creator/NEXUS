# NEXUS ↔ WHALE FLIGHT Integration Contract

**Status:** Draft contract for v4.6.0-candidate integration  
**Authority:** Human decision owner remains final for consequential choices.

## 1. Purpose

Define a narrow interface between NEXUS project-orientation/governance capabilities and the independent WHALE FLIGHT specialist engine. This contract does not create shared memory or grant execution authority.

## 2. Request from NEXUS PNE to WFE

A WFE invocation request should contain:
- request ID and timestamp;
- project ID and canonical map revision/hash, if available;
- approved goal contract and non-goals;
- hard invariants and forbidden trade-offs;
- lifecycle position, active branch, and work item;
- relevant dependencies and affected project nodes;
- current baseline and evidence references;
- named bottleneck/constraint and why WFE is being invoked;
- decision owner and required review level.

If the canonical map is unavailable, PNE must label the supplied context provisional and relevant fields NOT_VERIFIED.

## 3. WFE response to NEXUS

WFE returns:
- WFE run ID and protocol/package version;
- status: PASS / CONDITIONAL / BLOCKED / NOT_VERIFIED;
- Ocean Map;
- Constraint Register (C1–C7);
- Goal and Invariant Contract;
- Strategy Portfolio (candidate routes, not approvals);
- Selected candidate route only when the selection rationale is explicit;
- Ascent Experiment Contract when an experiment is proposed;
- Ascent Review and Recovery Record after authorized execution evidence is supplied;
- evidence/provenance references;
- unresolved risks, assumptions, and affected-node hints;
- requested PNE/CIE review actions.

## 4. Ownership

| Concern | Owner |
|---|---|
| Project position, checkpoint, resume | PNE |
| Tree hierarchy | Project Tree Engine |
| Dependency graph | Dependency Engine |
| Change impact and regression scope | CIE |
| Constraint analysis and route portfolio | WFE |
| Authorization and consequential approval | Human decision owner / qualified authority |
| Task assignment, schedule, execution tracking | Project orchestrator |
| Operational enforcement | Actual host/code/domain control system |

WFE may not overwrite PNE-owned fields, change approved goal/scope, authorize external action, or claim that an execution occurred.

## 5. State and concurrency

- Every persisted integration event must identify project revision and source evidence.
- Stale revisions must be rejected as REVISION_CONFLICT; no last-write-wins.
- WFE outputs are append-only proposals/evidence until reconciled by PNE and the appropriate owner.
- No durable shared state is assumed without a host implementation.
- The first integration must be read-only and fixture-driven.

## 6. Fail-closed behavior

Return BLOCKED or NOT_VERIFIED when required goal invariants, authorization context, provenance, or revision integrity is missing or conflicting. Do not continue into downstream route execution on an unresolved hard-boundary conflict.

## 7. Acceptance tests (proposed, not yet executed)

1. PNE sends a versioned project context and WFE echoes the source revision.
2. WFE cannot mutate the approved goal contract.
3. A C1/C2 violation is rejected and surfaced to PNE/CIE.
4. A C6 assumption without a discriminating test remains unverified.
5. A route proposal creates no execution or authorization side effect.
6. A stale project revision is rejected.
7. PNE records the WFE proposal as evidence-linked, not accepted work.
8. CIE receives affected-node hints and produces a regression-review set.

No L3 integration claim is permitted until these tests are implemented and executed.

## Implemented offline route review

Install both packages from the repository root with
`python -m pip install -e ./whale-flight -e './nexus-core[test]'`.
Call `nexus_core.review_project_routes` with the current project and MNE
snapshot, expected project revision/hash, focus nodes, explicit constraints,
and a host-configured WFE reasoning provider. Supply the complete MNE event
log for a nonzero network revision and optionally a PNE checkpoint.

The adapter validates the handoff before invoking the provider and returns a
proposal-only result bound to the source request. Declared C1/C2 violations,
missing C6 tests, unresolved proposal evidence, and unknown affected node IDs
are rejected. Successful routes feed CIE regression review while MNE candidate
paths remain exploratory. Provider inputs are detached from canonical data.
The offline tests under `nexus-core/tests/test_wfe_integration.py` exercise
this path with a local fixture provider.

The host still owns durable request idempotency, append-only proposal storage,
identity and approval, recovery feedback, and execution. This path invokes
reasoning and does not advance or persist a WF-1…WF-6 workflow. A provider may
perform network I/O depending on host configuration. The fixture tests do not
establish live provider behavior or L3/L4 acceptance.

### Durable proposal review

Use `review_stored_project_routes` with a `ProjectStore` to retain the
proposal-only result together with the source MNE snapshot and event log.
`ProjectStore.load_route_review(project_id, request_id)` retrieves the
historical record. A repeated request with the same project revision, provider
ID and inputs reuses the saved result. A reused ID with different inputs
raises a revision conflict. The save checks the current PIM revision and hash
inside the SQLite write transaction. Transient provider errors can be retried.

The store deduplicates committed records. Simultaneous requests can still
invoke the provider twice before one result is committed. A provider ID should
identify the configured reasoner consistently. SQLite records are local to the
host. This does not add a writable MNE event store or an approval mechanism.
