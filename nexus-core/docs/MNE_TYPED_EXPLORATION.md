# MNE-03 — Typed exploration domain

## Scope

MNE-03 adds deterministic domain operations for creating exploratory vertices/edges and querying a bounded typed network. It is an in-memory domain API; the host remains responsible for durable atomic persistence, authentication, authorization and request transport.

## Revisioned event operations

Public API: `apply_mne_event(snapshot, event, event_log=(), expected_pim_revision=..., expected_network_revision=...)`.

Supported append-only event types:

- `VERTEX_ADDED`: creates only exploratory kinds (HYPOTHESIS, OBSERVATION, ASSUMPTION, CONSTRAINT, QUESTION, SOLUTION_CANDIDATE). Canonical PIM reference vertices are projection-owned.
- `EDGE_ADDED`: adds an edge only when its relation registry, directionality, endpoints and schema are valid.

Each event requires unique event ID, expected PIM/network revisions, actor reference, reason, timezone-aware timestamp and exact payload. Successful application increments the network revision by one, appends an event record with a SHA-256 predecessor chain, updates event_head and recalculates the snapshot content hash. The entire candidate snapshot is validated before it is returned. Inputs are not mutated.

Exact duplicate event replay is idempotent. Reusing an event ID with different content fails. Event logs must be supplied for non-zero network revisions; chain integrity, contiguous revisions, project/network identity and PIM binding are checked. The caller must atomically persist both returned snapshot and event log; no persistence adapter or transaction coordinator is included.

MNE cannot create canonical PIM reference vertices or claim VERIFIED epistemic status for newly created exploratory records. Events cannot change PIM, parentage, canonical dependencies, proposal decisions or execution state. Actor references are metadata, not authenticated identity.

## Bounded typed traversal

Public API: `traverse_mne(snapshot, start_vertex_id=..., relation_types=..., direction=..., max_depth=..., max_expansions=..., max_results=..., include_lifecycles=("ACTIVE",))`.

- A non-empty explicit relation filter, explicit direction and positive depth/expansion/result budgets are mandatory.
- Breadth-first traversal is deterministic; adjacency is ordered by relation type, target ID and edge ID.
- Directed relations respect OUTGOING/INCOMING/BOTH; undirected relations are traversable from either endpoint.
- The first deterministic shortest path to each vertex is returned, with full vertex/edge/relation path.
- Cycles do not cause unbounded traversal. Depth, expansion and result budgets cap work; truncation is explicit.
- The query returns source revisions and `NOT_VERIFIED`; it never upgrades alignment, proves causality, or grants dependency/approval/dispatch authority.

## Integrity and failure behavior

Both operations validate the complete MNE schema/semantic contract and independently verify snapshot content_hash before use. Event application rejects stale PIM/network revisions, malformed event envelopes, duplicate/conflicting IDs, broken hash chains, invalid endpoints, invalid relation kinds and any resulting invalid snapshot. Traversal rejects invalid/tampered snapshots, unknown start vertices, unknown relation types and absent/invalid budgets.

## Deferred

No database persistence, multi-writer concurrency, authenticated RBAC, event-log recovery service, proposal lifecycle, conflict/quarantine mutations, alignment monitor, automatic PIM refresh, graph ranking, UI, PNE/CIE/WFE integration, task dispatch or external execution.
