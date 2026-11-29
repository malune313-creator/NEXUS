# NEXUS Project Core 0.1.0

Executable project-intelligence core.

Implemented: versioned project-map validation; stable IDs and evidence references; dependency graph and cycle checks; evidence-gated completion; deterministic PNE next-action recommendation; PNE checkpoint creation, resume/drift reconciliation and immutable SQLite persistence; CIE direct/transitive impact analysis; explicit event transitions; timezone-aware audit events; optimistic revision checks; snapshot hashes and append-only hash-chained events; deterministic Project Tree Engine with forest materialization, traversal, summaries and audited create/move/reorder operations.

Project Tree API: build_project_tree, flatten_project_tree, get_node_path, get_descendants, get_siblings, summarize_project_tree, create_node, move_node, reorder_node. Tree parentage is distinct from dependency edges. Tree edits are immutable, revision-checked and audit-logged. Deletion is intentionally unsupported to avoid orphaning historical references. See docs/PROJECT_TREE_ENGINE.md.

Boundaries: single-host local core only. SHA-256 hashes are not signatures or external immutable anchors. No authentication/RBAC, distributed consensus, encryption/key management, automatic dispatch, agent orchestration, graphical UI or live execution. Evidence references are not proof of truth. CIE outputs obligations, not executed tests.

Map interchange: import_project_map and export_project_map provide canonical-v1 JSON interchange. Legacy migration requires an explicit version-matched adapter. No real historical v4.5.3 compatibility is claimed until the actual artifact is supplied and tested. See docs/MAP_MIGRATION.md.

Install with python -m pip install -e ./nexus-core. Run python -m unittest discover -s nexus-core/tests -v.
