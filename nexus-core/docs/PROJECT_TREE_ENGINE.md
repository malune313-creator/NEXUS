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
