# NEXUS

**Repository status:** Architecture and specialist-engine foundation  
**Current architecture target:** NEXUS v4.6.0-candidate  
**Default branch:** main (left unchanged by this development stream)

NEXUS is an evidence-led project methodology and governance framework. It maintains project orientation, change-impact awareness, validation discipline, and decision handoffs. It is not itself an autonomous runtime, execution orchestrator, policy authority, or risk engine.

## Architecture map

- **Project Intelligence Map:** canonical, versioned project record (migration and durable persistence must be validated).
- **Project Tree Engine:** project decomposition and hierarchy.
- **Dependency Engine:** cross-branch dependency relations.
- **Project Navigation Engine (PNE):** current position, checkpoints, resume, and next justified action.
- **Change Impact Engine (CIE):** affected branches, interfaces, and regression checks.
- **WHALE FLIGHT ENGINE (WFE):** independent, conditional specialist for constraint diagnosis, alternative-route design, bounded experiment contracts, and recovery learning.
- **Human decision owner:** approves consequential decisions and goal/scope changes.
- **Project orchestrator:** coordinates people, assignments, schedules, and execution tracking.

## NEXUS engineering standard — no incomplete work

**هیچ کار ناقصی تحویل نده؛ کامل پیاده‌سازی کن، با شواهد اعتبارسنجی کن و از نتیجه دفاع کن.**

Every work item must be completed to its explicitly approved scope, verified against acceptance criteria, integrated, documented, and handed over with traceable evidence. A scaffold, passing test count, commit, or concise status summary is not proof of completion. Blockers and external dependencies must be disclosed; they must not be disguised as completion. This standard reduces avoidable rework but does not promise that future maintenance or legitimate changes will never be needed.

The detailed policy, completion states, mandatory gates, evidence ledger, constraint-resolution rules, approval boundaries, release checklist, and defense dossier are defined in [NEXUS No-Incomplete-Work Standard](docs/NO_INCOMPLETE_WORK_STANDARD.md). The working controls are supported by:
- [Machine-readable completion record schema](schemas/completion-record.schema.json)
- [Evidence ledger template](docs/EVIDENCE_LEDGER_TEMPLATE.md)
- [Pull request completion and defense template](.github/PULL_REQUEST_TEMPLATE.md)
- [CI validator for completion claims](scripts/validate_nexus_governance.py)

The standard and its enforcement are proposed on this feature branch and require owner review/adoption before becoming an accepted governance baseline. CI checks schema conformance and rejects several false-completion cases; it does not replace human review or prove the truth of submitted evidence.

## WHALE FLIGHT

The WFE implementation is being developed independently under [whale-flight/](whale-flight/). It preserves the six-stage WF-1…WF-6 protocol and C1–C7 constraint taxonomy.

The current independent prototype is packaged as WHALE FLIGHT 0.3.0. Its latest recorded CI run passes 76/76 tests, including Draft 2020-12 schema conformance, provider-boundary checks, benchmark-corpus integrity and SQLite persistence tests. The prototype includes transactional revision checks, append-only hash-chained events, concurrent-writer protection and verified local backups. This is not yet a release-ready or integrated runtime. It does not autonomously approve routes, authorize experiments, execute external actions, or prove reasoning quality. See:
- [WFE protocol](whale-flight/docs/PROTOCOL.md)
- [NEXUS PNE/CIE integration contract](whale-flight/docs/NEXUS_INTEGRATION_CONTRACT.md)
- [WFE local persistence contract](whale-flight/docs/PERSISTENCE.md)
- [WFE architecture and NEXUS handoff](whale-flight/docs/ARCHITECTURE.md)
- [14-stage delivery plan](whale-flight/docs/14_STAGE_DELIVERY_PLAN.md)
- [Validation strategy](whale-flight/docs/VALIDATION_STRATEGY.md)
- [WFE distinctiveness benchmark](whale-flight/docs/WFE_DISTINCTIVENESS_BENCHMARK.md)
- [WF-DB1 blinded scoring rubric](whale-flight/docs/WF_DB1_SCORING_RUBRIC.md)
- [WFE research findings](whale-flight/docs/RESEARCH_FINDINGS.md)
- [WFE workflow state model](whale-flight/docs/STATE_MODEL.md)

## Engineering governance

Use the 14-stage engineering lifecycle for macro project progress:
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

Keep this lifecycle distinct from the NEXUS five-stage project pipeline, 12-step engagement method, and selective 13-phase problem-solving loop.

## Development policy

- Work in feature branches; do not silently modify main.
- Preserve source baselines and append evidence-linked history.
- Mark unverified state explicitly.
- A completed record is not proof of correctness, testing, acceptance, or readiness.
- Recommendations are not approvals.
- Legal, safety, security, privacy, authorization, and financial controls are hard boundaries.
- Never claim tests or integrations that have not actually been run.
- Apply the [No-Incomplete-Work Standard](docs/NO_INCOMPLETE_WORK_STANDARD.md) to every work item and specialist module.
