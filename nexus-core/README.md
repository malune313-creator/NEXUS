# NEXUS Project Core 0.1.0

Executable first vertical slice for project intelligence.

Implemented: versioned project-map validation; stable IDs and evidence references; dependency graph and cycle checks; evidence-gated completion; deterministic PNE next-action recommendation; CIE direct/transitive impact analysis; explicit event transitions; timezone-aware audit events; optimistic revision checks; SQLite local persistence; snapshot hashes and append-only hash-chained events.

Boundaries: single-host local core only. No authentication/RBAC, distributed consensus, encryption/key management, external immutable audit anchor, automatic dispatch, agent orchestration, or live execution. Evidence references are not proof of truth. Navigation outputs are recommendations. Impact outputs are obligations, not executed tests.

Install with python -m pip install -e ./nexus-core. Run python -m unittest discover -s nexus-core/tests -v.
