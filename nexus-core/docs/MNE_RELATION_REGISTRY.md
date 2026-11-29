# MNE relation registry and endpoint compatibility

Normative v1.0.0 endpoint-kind matrix. JSON Schema validates the portable
structural contract; nexus_core.mne_contract enforces cross-record semantics.

| Relation | Direction | Allowed source kinds | Allowed target kinds | Extra invariant |
|---|---|---|---|---|
| ASSOCIATED_WITH | UNDIRECTED | Any declared vertex kind | Any declared vertex kind | Context only; never authority |
| SHARES_CONSTRAINT | UNDIRECTED | PIM_NODE_REF, INTERFACE_REF, HYPOTHESIS, ASSUMPTION, OBSERVATION, CONSTRAINT | Same set | At least one endpoint is CONSTRAINT |
| HYPOTHESIZES_CAUSE | DIRECTED | HYPOTHESIS, OBSERVATION, ASSUMPTION, CONSTRAINT | PIM_NODE_REF, HYPOTHESIS, OBSERVATION | Hypothesis only; cycles do not prove causality |
| SUPPORTS | DIRECTED | EVIDENCE_REF, OBSERVATION, EXTERNAL_KNOWLEDGE_REF | HYPOTHESIS, ASSUMPTION, QUESTION, SOLUTION_CANDIDATE, PIM_NODE_REF | Evidence remains attributable |
| CONTRADICTS | DIRECTED | EVIDENCE_REF, OBSERVATION, EXTERNAL_KNOWLEDGE_REF | HYPOTHESIS, ASSUMPTION, QUESTION, SOLUTION_CANDIDATE, PIM_NODE_REF | Contradiction is retained |
| DERIVED_FROM | DIRECTED | Any declared vertex kind | Any declared vertex kind | Active provenance graph must be acyclic |
| CANDIDATE_SOLUTION_FOR | DIRECTED | SOLUTION_CANDIDATE | QUESTION, PIM_NODE_REF, CONSTRAINT | Proposal only |
| AFFECTS | DIRECTED | SOLUTION_CANDIDATE, HYPOTHESIS, OBSERVATION, ASSUMPTION, PIM_NODE_REF, DECISION_REF | PIM_NODE_REF, INTERFACE_REF, CONSTRAINT | Impact is not dependency |
| IMPLEMENTS | DIRECTED | PIM_NODE_REF | DECISION_REF | Informational; decision remains canonical |
| DEPENDS_ON | DIRECTED | PIM_NODE_REF | PIM_NODE_REF | Exploratory only; never used for scheduling |

## Contract-wide semantic invariants

- IDs are unique across vertex, edge and proposal records.
- Every edge endpoint resolves to a vertex in the same snapshot.
- Reference-kind vertices require canonical_ref; non-reference vertices cannot carry one.
- When the caller supplies the canonical reference set for the bound revision (including registered evidence/decision/interface refs), all canonical references must resolve.
- Confidence is optional; if present, it requires both method and assessor on vertices and edges.
- Relation directionality is fixed by registry and cannot be overridden.
- Self-edges are rejected.
- Proposal and conflict references must resolve to records in this snapshot.
- Active DERIVED_FROM edges must be acyclic. Exploratory causal cycles are allowed but remain hypotheses.
- The validator is read-only: it does not authenticate actors, approve proposals, write PIM dependencies or dispatch tasks.

Install and run from repository root:

    python -m pip install -e './nexus-core[test]'
    python -m unittest discover -s nexus-core/tests -v
