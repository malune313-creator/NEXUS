# WHALE FLIGHT — Validation Strategy

## Validation levels

- **L0 — Record/schema:** required fields, types, enum values, IDs, and serialization.
- **L1 — Component/node:** constraint classification, provenance handling, invariant checks, and stage-specific validation.
- **L2 — Branch/workflow:** valid WF-1…WF-6 transitions, retry/reopen behavior, and stop conditions.
- **L3 — Integration:** NEXUS PNE/CIE handoff, ownership boundaries, revision conflicts, and regression impact.
- **L4 — Full system:** independent end-to-end evaluation, usability, safety, resilience, and comparative performance.

## Initial acceptance criteria

1. A C1 or C2 hard boundary cannot be marked as bypassable or overridden by a route score.
2. A C6 constraint must expose a discriminating test or remain explicitly unverified.
3. Goal invariants and forbidden trade-offs are represented before route evaluation.
4. Strategy records preserve assumptions, evidence, risks, reversibility, and affected constraints.
5. An experiment contract includes falsifiable hypothesis, smallest safe test, baseline/comparator, explicit authorization state, thresholds, guardrails, rollback, stop conditions, and owner.
6. WF-6 requires actual result evidence and a recorded disposition.
7. Validation reports never imply external authorization or execution.
8. No candidate route is silently treated as approved.

## Test policy

Use offline deterministic unit tests first. Every test must state what it proves and what it does not prove. Mocks/fixtures do not prove live integrations. No reliability, accuracy, security, safety, performance, or superiority claim is permitted without corresponding measured evidence and a documented test scope.

## Benchmark plan

The proposed WFE Distinctiveness Benchmark is not yet executed. Before execution, preregister a representative set of problems, baseline methods, scoring rubric, blinded reviewers, and stopping criteria. Compare WFE with ordinary structured reasoning and relevant established methods. Report cases where WFE does not improve outcomes; do not assert uniqueness or superiority by design.

## Workflow and reasoning-provider checks

The WF-1…WF-6 state machine is side-effect-free and requires strictly sequential stage transitions. Its tests must cover:
- missing/out-of-order stages;
- C6 constraints without a discriminating test;
- unknown constraint references and duplicate IDs;
- C1/C2 route violations;
- route selection and decision-owner rationale;
- pending/denied/approved experiment authorization states;
- authorization-reference consistency between WF-5 and WF-6;
- baseline comparison, unexpected effects, rollback, and reopening triggers;
- no external execution or approval side effects.

The reasoning-provider boundary must be tested with malicious, malformed, incomplete, and overconfident candidate outputs. Provider output remains proposal-only, and deterministic hard-boundary checks must reject any C1/C2 violation.

The GitHub Actions workflow has been added, but a green run has not yet been observed. Authored tests must not be reported as passed until an actual run result is available.
