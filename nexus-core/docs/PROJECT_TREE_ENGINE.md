# Project Tree Engine

## Purpose
Materializes and safely edits the hierarchical view of the canonical Project Intelligence Map. The tree is a view over nodes[].parent_id; dependency edges remain a separate graph and must never be inferred from parentage.

## API
- build_project_tree(project): deterministic nested forest with revision.
- flatten_project_tree(project): preorder rows with depth and ancestry path.
- get_node_path(project, node_id): root-to-node path.
- get_descendants(project, node_id, include_self=False): deterministic descendant traversal.
- get_siblings(project, node_id): deterministic sibling ordering.
- summarize_project_tree(project): node/root/leaf/depth and status/type counts.
- create_node, move_node, reorder_node: copy-on-write transformations through audited events and expected-revision checks.

## Integrity and safety
Every read validates the canonical map first. Unknown parents, duplicate IDs, invalid statuses, dependency cycles and parent ancestry cycles are rejected by core validation. Tree edits append a change-log event, increment revision and revalidate the full map. Stale revisions fail with RevisionConflict; event replay is rejected. Node IDs are never rewritten.

There is intentionally no delete operation because deletion can orphan dependencies, evidence, decisions, checkpoints or audit references. Retire a node through an explicit status/owner workflow. Multiple roots are supported as a forest. Sibling order is presentation-only and does not change dependency semantics.

## Boundaries
This is a deterministic Python service/API, not a graphical UI, collaborative editor, permission system or task dispatcher. Caller-supplied actor is audit metadata, not authenticated identity. The host must enforce RBAC and owner approval and persist returned maps through ProjectStore. No automatic persistence or external execution occurs.


## Alignment with the proposed Mycelial Problem-Solving Network

The Project Tree is the canonical hierarchical control view over PIM node parentage. The proposed Mycelial Problem-Solving Network (MPSN) is a separate typed relational overlay, not a replacement tree and not a second source of truth.

Alignment requirements:
- MPSN references stable canonical node IDs and records the PIM revision/hash used to build its view.
- Tree moves/reorders preserve node identity; they do not imply dependency changes.
- Material PIM/tree changes trigger revalidation of connected MPSN relations.
- Exploratory associations, hypotheses, evidence links and candidate solutions never become dependencies merely through graph connectivity.
- MPSN cannot call tree mutation operations directly. Accepted discoveries must pass governance and a revision-checked, audited PIM change/promotion path.
- Stale or conflicted network state cannot be treated as aligned or used to authorize work.

The MPSN is not implemented. See [Hybrid Intelligence Architecture](../../docs/architecture/NEXUS_HYBRID_INTELLIGENCE_ARCHITECTURE.md) for the complete contract and acceptance criteria.


## Implemented MNE projection relationship

The read-only MNE projection derives stable reference vertex IDs from immutable PIM object IDs. A tree move or sibling reorder changes the PIM revision/content hash but does not rewrite those vertex IDs. The projection does not turn parentage into graph edges. Only canonical BLOCKS/REQUIRES dependency records are represented as DEPENDS_ON relations; other dependency types are explicitly excluded and reported. The projection is read-only and does not modify this tree or authorize execution. Its binding may be verified while global MNE alignment remains NOT_VERIFIED until the alignment monitor and full dependency reconciliation are implemented.
