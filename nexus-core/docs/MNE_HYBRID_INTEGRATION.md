# MNE-05 — Hybrid Integration: Tree / MNE / PNE / CIE / WHALE FLIGHT

**Status:** Implementation candidate; exact-head CI and owner review required.  
**Authority:** Read-only adapters. Canonical PIM remains the sole project source of truth.

## 1. Alignment monitor

`verify_hybrid_alignment(project, snapshot, event_log=None)` verifies:

1. PIM validity and exact project ID, revision and full canonical content hash.
2. MNE schema/content integrity and, for non-zero network revisions, the complete event log hash chain and contiguous revisions.
3. Exact coverage and kind of canonical node, evidence, decision and interface reference vertices.
4. Exact parity between PIM BLOCKS/REQUIRES dependencies and MNE DEPENDS_ON edges, including edge IDs, endpoints and projection provenance.
5. Tree parentage remains in canonical `nodes[].parent_id`; it is not projected as an MNE relationship.

Alignment states are ALIGNED, STALE, CONFLICTED and INVALID. Only ALIGNED input may be consumed by the hybrid CIE or WFE handoff adapters. A stale snapshot is never silently refreshed or promoted.

## 2. CIE hybrid impact

`analyze_hybrid_change_impact(...)` runs existing CIE over canonical dependencies and interface contracts. It separately traverses bounded MNE exploratory relations around changed nodes/interfaces.

- `canonical_cie.affected_nodes` contains only CIE-derived canonical impact.
- `exploratory_candidate_node_ids` and `exploratory_paths` are hypotheses/candidate context only.
- Candidate paths never enlarge canonical affected nodes, dependency edges, regression selection or dispatch.
- The caller must review and, if justified, promote discoveries through the separate owner-governed proposal/PIM process.

## 3. PNE → WFE handoff

`build_wfe_handoff(...)` produces a versioned read-only request packet bound to project revision/hash and MNE network revision/content hash. It contains the approved goal contract, active node references, focus tree paths, canonical dependency refs, evidence provenance, explicit C1-C7 constraints, trigger and bounded MNE neighborhoods.

The adapter does not infer missing goal invariants or forbidden trade-offs. The canonical goal contract must explicitly supply both. Constraint classes are caller-supplied; an MNE CONSTRAINT vertex does not by itself prove whether a constraint is C1-C7. If `mne_vertex_id` is supplied, it must resolve to a CONSTRAINT vertex. C6 requires a discriminating test.

This packet is an integration handoff contract, not an executed WFE run. The WFE workflow/reasoning provider remains independently invoked and versioned. Provider outputs remain untrusted proposals.

## 4. Fail-closed and non-goals

- Missing/stale/invalid MNE event history blocks consumers.
- Unknown focus IDs, unresolved references, dependency parity mismatches or invalid WFE constraints are rejected.
- No inferred parentage, causal proof, automated constraint classification, route ranking, owner approval, PIM mutation, dependency promotion, dispatch, experiment authorization or execution.
- No durable MNE event store, authenticated RBAC or cross-store atomic transaction is implemented here. The host must persist MNE snapshot + event log atomically and provide trusted authorization context.
- MNE context is bounded by explicit depth/expansion/result budgets; truncation remains visible in traversal results.

## 5. Acceptance tests

The MNE-05 suite covers same-revision alignment, tree/dependency separation, missing/extra canonical dependencies, stale PIM binding, canonical reference coverage, CIE separation of proven and exploratory impacts, fail-closed non-zero event history, WFE handoff revision binding, missing goal invariants, unknown focus IDs, constraint type checks, C6 test requirement and source immutability.

These tests validate the adapter contracts only. They do not prove a production PNE runtime, durable event-store integration, live WFE reasoning-provider execution or owner acceptance.
