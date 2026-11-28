# NEXUS Project Core 0.1.0

Executable first vertical slice for project intelligence.

Implemented: versioned project-map validation; stable IDs and evidence references; dependency graph and cycle checks; evidence-gated completion; deterministic PNE next-action recommendation; portable PNE checkpoint creation and resume/drift reconciliation; CIE direct/transitive impact analysis; explicit event transitions; timezone-aware audit events; optimistic revision checks; SQLite local persistence; snapshot hashes and append-only hash-chained events.

PNE checkpoint API: `create_checkpoint(...)` and `reconcile_checkpoint(...)` are pure deterministic functions. Resume results are classified as RESUME_SAFE, RESUME_WITH_REVALIDATION or RESUME_REQUIRES_REVIEW. All results keep dispatch disabled. See docs/PNE_CHECKPOINT_RESUME.md.

Boundaries: single-host local core only. Checkpoints are not yet persisted through a dedicated event/store API. No authentication/RBAC, distributed consensus, encryption/key management, external immutable audit anchor, automatic dispatch, agent orchestration, or live execution. Evidence references are not proof of truth. Navigation outputs are recommendations. Impact outputs are obligations, not executed tests.

Install with python -m pip install -e ./nexus-core. Run python -m unittest discover -s nexus-core/tests -v.
