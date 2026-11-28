# NEXUS Project Core 0.1.0

Executable first vertical slice for project intelligence.

Implemented: versioned project-map validation; stable IDs and evidence references; dependency graph and cycle checks; evidence-gated completion; deterministic PNE next-action recommendation; portable PNE checkpoint creation and resume/drift reconciliation; transactional immutable checkpoint persistence, loading, listing and integrity verification in SQLite ProjectStore; CIE direct/transitive impact analysis; explicit event transitions; timezone-aware audit events; optimistic revision checks; snapshot hashes and append-only hash-chained events.

PNE pure API: `create_checkpoint(...)` and `reconcile_checkpoint(...)`. Store API: `ProjectStore.create_checkpoint(...)`, `load_checkpoint(...)`, `list_checkpoints(...)`. Checkpoint creation is atomic against one project revision; checkpoint IDs are unique per project; database triggers reject updates/deletes; hashes and metadata are verified on load and during `verify`. Resume results are RESUME_SAFE, RESUME_WITH_REVALIDATION or RESUME_REQUIRES_REVIEW. All results keep dispatch disabled. See docs/PNE_CHECKPOINT_RESUME.md.

Boundaries: single-host local core only. SHA-256 hashes are not signatures or external immutable anchors and do not protect against privileged database rewriting. No authentication/RBAC, distributed consensus, encryption/key management, automatic dispatch, agent orchestration, or live execution. Evidence references are not proof of truth. Navigation outputs are recommendations. Impact outputs are obligations, not executed tests. CIE supports optional interface-contract propagation, deterministic regression-test selection, coverage-gap reporting and stale-evidence candidate identification without executing tests or mutating evidence. See docs/CIE_CHANGE_IMPACT.md.

Install with python -m pip install -e ./nexus-core. Run python -m unittest discover -s nexus-core/tests -v.
