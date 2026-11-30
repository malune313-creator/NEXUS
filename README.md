# NEXUS

**Repository status:** Architecture, deterministic project-core vertical slice, and specialist-engine foundation  
**Current architecture target:** NEXUS v4.6.0-candidate  
**Default branch:** main (left unchanged by this development stream)

NEXUS is an evidence-led project intelligence, engineering and governance framework. It maintains project orientation, dependency awareness, change-impact analysis, validation discipline and decision handoffs. It is not yet a deployed autonomous runtime or execution orchestrator.

## Executable NEXUS core

The first executable project-intelligence vertical slice is under [nexus-core/](nexus-core/):
- Versioned Project Intelligence Map semantic validation.
- Stable node, dependency, evidence, decision and checkpoint IDs.
- Dependency graph validation and cycle detection.
- Evidence-gated completion eligibility.
- Deterministic PNE next-action recommendations (recommendation only; no dispatch).
- CIE direct and transitive downstream impact analysis with regression obligations.
- Explicit event transitions, timezone-aware audit events and optimistic revision checks.
- SQLite single-host persistence, snapshot hashes and append-only hash-chained events.

Install and test instructions are in [NEXUS Project Core](nexus-core/README.md). This is not yet a distributed or deployed service: authentication/RBAC, encryption/key management, external immutable audit anchoring, multi-host concurrency, orchestrator/runtime, monitoring and full recovery operations remain unimplemented. Evidence references are not proof of evidence truth.

## Architecture map

- **Project Intelligence Map:** canonical, versioned project record.
- **Project Tree Engine:** deterministic project decomposition and hierarchy over canonical node parentage.
- **Mycelial Problem-Solving Network (MPSN):** proposed typed, evidence-aware cross-domain exploration overlay; not implemented yet.
- **Hybrid alignment rule:** both views are projections over the same canonical Project Intelligence Map (PIM), not separate sources of truth. The network cannot directly mutate the tree; accepted discoveries return through governed, revision-checked promotion.
- **Dependency Engine:** cross-branch dependency relations and cycle checks.
- **Project Navigation Engine (PNE):** current position, dependency-aware next-action recommendation.
- **Change Impact Engine (CIE):** affected nodes and regression obligations.
- **WHALE FLIGHT ENGINE (WFE):** independent, conditional specialist for constraint diagnosis, alternative-route design, bounded experiment contracts and recovery learning.
- **Human decision owner:** approves consequential decisions and goal/scope changes.
- **Project orchestrator:** coordinates people, assignments, schedules and execution tracking (not implemented as a runtime).

## No-incomplete-work standard

**هیچ کار ناقصی تحویل نده؛ کامل پیاده‌سازی کن، با شواهد اعتبارسنجی کن و از نتیجه دفاع کن.**

Every work item must be completed to its explicitly approved scope, verified against acceptance criteria, integrated, documented and handed over with traceable evidence. A scaffold, passing test count or commit is not proof of completion. Blockers and external dependencies must be disclosed.

The detailed policy and controls are defined in [NEXUS No-Incomplete-Work Standard](docs/NO_INCOMPLETE_WORK_STANDARD.md), [completion schema](schemas/completion-record.schema.json), [evidence ledger](docs/EVIDENCE_LEDGER_TEMPLATE.md), and [governance validator](scripts/validate_nexus_governance.py). Adoption into canonical main still requires owner review.

## WHALE FLIGHT

WFE is developed independently under [whale-flight/](whale-flight/). It preserves WF-1…WF-6 and C1–C7. It remains a FOUNDATION / PROTOTYPE, not a release-ready integrated runtime. It does not approve routes, authorize experiments, execute external actions or prove reasoning quality. See [WFE protocol](whale-flight/docs/PROTOCOL.md), [integration contract](whale-flight/docs/NEXUS_INTEGRATION_CONTRACT.md), [validation strategy](whale-flight/docs/VALIDATION_STRATEGY.md), and [benchmark protocol](whale-flight/docs/WFE_DISTINCTIVENESS_BENCHMARK.md).

## 14-stage engineering lifecycle

1. System Mapping
2. Research
3. Exploration
4. Evaluation
5. Requirements & Specification
6. Modeling
7. Architecture Design
8. Engineering
9. Validation
10. Problem Diagnosis & Resolution
11. Integration & System Testing
12. Optimization
13. Completion & Release
14. Monitoring & Maintenance

This lifecycle remains distinct from the five-stage project pipeline, 12-step engagement method and selective 13-phase problem-solving loop.

## Development policy

- Work in feature branches; do not silently modify main.
- Preserve source baselines and append evidence-linked history.
- Mark unverified state explicitly.
- Recommendations are not approvals; accepted records do not prove correctness.
- Legal, safety, security, privacy, authorization and financial controls are hard boundaries.
- Never claim tests or integrations that have not actually been run.


## Hybrid Intelligence Architecture — aligned tree + mycelial network

NEXUS now documents a proposed **Hierarchical Control + Mycelial Exploration** architecture. The Project Tree owns formal decomposition and accountability; the Mycelial Problem-Solving Network explores typed cross-branch relationships, hypotheses, evidence and candidate solution paths. Both must remain aligned to the same canonical PIM revision, goal contract, stable IDs and evidence provenance. Tree changes trigger network revalidation; network discoveries become canonical work only through an audited, owner-approved promotion path.

See [NEXUS Hybrid Intelligence Architecture](docs/architecture/NEXUS_HYBRID_INTELLIGENCE_ARCHITECTURE.md) for the normative alignment contract, relation taxonomy, lifecycle, acceptance tests and phased implementation plan. This is a documented target architecture, not an implemented network engine or end-to-end integration.
