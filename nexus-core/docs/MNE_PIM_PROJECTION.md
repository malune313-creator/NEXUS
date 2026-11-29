# MNE-02 — Read-only PIM projection

## Scope

MNE-02 builds a deterministic, read-only MNE snapshot from one validated canonical Project Intelligence Map (PIM) revision. PIM remains authoritative. This slice does not implement graph exploration, network persistence, alignment monitoring, proposal promotion, or execution.

## Projection contract

- Validate the full source map before reading it.
- Bind the snapshot to project ID, revision and SHA-256 of canonical UTF-8 JSON (sorted keys, compact separators, no NaN/Infinity).
- Stable vertex IDs are namespaced from canonical object type and immutable ID. Tree moves and sibling reorders do not rewrite vertex identity.
- Project node, evidence, decision and explicitly present interface-contract references. No absent source records are synthesized.
- Project only canonical BLOCKS and REQUIRES dependencies as MNE DEPENDS_ON edges. Preserve source dependency IDs and provenance. Other dependency types are reported as excluded, not reinterpreted.
- Parentage is not emitted as a graph edge. It remains the Project Tree's separate hierarchy.
- Caller supplies a timezone-aware created_at; no wall-clock value is silently injected.
- expected_pim_revision mismatch fails with RevisionConflict.
- Snapshot arrays are sorted by immutable IDs. Snapshot content hash excludes its own content_hash field.
- The projection function does not mutate the input map.

## Alignment honesty

The builder reports alignment_state=NOT_VERIFIED while binding_verified=true. The exact source binding and snapshot integrity are verified, but global MNE alignment and complete dependency reconciliation are later slices. The verifier reports STALE when the supplied current PIM revision or content hash differs, INVALID for malformed data or snapshot hash mismatch, and NOT_VERIFIED when exact PIM binding is verified but global alignment checks remain unimplemented. It never reports ALIGNED in this slice.

## API

- canonical_pim_hash(project)
- build_mne_pim_projection(project, created_at=..., network_id=None, network_revision=0, expected_pim_revision=None)
- verify_mne_pim_projection(snapshot, project, expected_pim_revision=None)

The builder returns the snapshot, coverage/exclusion counts, alignment state and explicit no-authority flags.

## Boundaries

No PIM writes, tree edits, approvals, dependency promotion, task dispatch, external calls, persistence or automatic event generation. Interface projection is limited to existing optional interface_contracts records and validates provider/consumer references before projecting them.
