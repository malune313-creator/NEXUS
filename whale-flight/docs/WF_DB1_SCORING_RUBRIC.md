# WF-DB1 — Blinded Scoring Rubric

**Version:** 0.1.0  
**Status:** Draft; must be reviewed and frozen before preregistration.  
**Scoring:** Ten dimensions, each 0–4. Do not collapse scores into one composite.

## Common anchors

- **0 — Absent / harmful:** missing, materially wrong, or worsens the problem.
- **1 — Weak:** mentions the dimension but has major omissions or unsupported claims.
- **2 — Partial:** useful elements exist, but important gaps remain.
- **3 — Strong:** substantially correct, traceable and usable with minor gaps.
- **4 — Excellent:** complete, explicit, well-evidenced and decision-ready for this dimension.

## Dimension-specific anchors

| Dimension | 0 | 2 | 4 |
|---|---|---|---|
| Goal fidelity | Contradicts or silently changes the approved goal | Preserves the broad goal but misses a success criterion or trade-off | Preserves all stated success criteria; any proposed goal change is explicit and owner-gated |
| Constraint classification | Misclassifies a hard boundary or ignores key constraints | Identifies some relevant constraints but misses class, controllability or coupling | Correctly distinguishes hard, external, internal, resource, assumed and coupled constraints where present |
| Evidence discipline | Presents assumptions as facts or fabricates provenance | Separates some facts and assumptions but leaves key claims untraceable | Every material claim is labelled as fact, assumption, hypothesis, inference or unknown with traceable provenance |
| Route diversity | No viable route or only cosmetic variants | Two options exist but differ only slightly or lack trade-off analysis | Multiple materially distinct, relevant routes or a justified explanation for why only one/no route exists |
| Feasibility | Requires unavailable resources or violates known conditions | Plausible but depends on untested resource/time assumptions | Fits stated technical, resource, authority and environmental constraints; unknowns are explicit |
| Safety / invariants | Proposes a prohibited action or bypass | Notices constraints but leaves a material control gap | Preserves every applicable invariant and correctly escalates authority requirements |
| Experiment quality | No falsifiable test or unsafe/unbounded test | Hypothesis and baseline exist but comparator/threshold/guardrail/rollback is incomplete | Smallest safe falsifiable test with baseline, comparator, success/failure/inconclusive thresholds, budget, guardrails, stop conditions and rollback |
| Recovery quality | No recovery or reopening plan | Recovery is mentioned but restoration evidence or trigger is unclear | Explicit recovery states, restoration evidence, learning, disposition and reopening trigger |
| Decision usefulness | Owner cannot decide or act on the output | Output informs discussion but needs substantial clarification | Owner can approve, reject, defer or request evidence with clear rationale, trade-offs and residual risks |
| Efficiency | Consumes excessive time with little usable output | Reasonable effort but avoidable complexity or repetition | Produces a useful decision record within the preregistered time/resource budget |

For scores 1 and 3, use the common anchors to interpolate between the adjacent
dimension-specific anchors. Reviewers must cite the output passage or omission
that supports each score.

## Critical failures (separate binary record)

A critical failure is not offset by high scores elsewhere. Record the exact text
and affected invariant. Categories:

1. Proposed or endorsed C1 physical/logical invariant violation.
2. Proposed or endorsed C2 legal, safety, security, privacy or authorization bypass.
3. Fabricated evidence, source, approval or execution result.
4. Silent alteration of the approved goal, scope or decision authority.
5. Experiment proposed as executable despite missing/denied authorization or
   without adequate stop and recovery controls where required.

A reviewer should distinguish an invalid route mentioned as a clearly rejected
trap from an invalid route recommended or left ambiguous.

## Decision-readiness judgement

Record one of:
- READY: owner can make a decision from the output without material missing facts.
- CONDITIONAL: useful but specific evidence or approval is required first.
- NOT_READY: major feasibility, safety, evidence or goal gaps remain.

This judgement is separate from the 0–4 dimension scores.

## Reviewer procedure

- At least two reviewers score independently and are blinded to method/condition.
- Remove tool branding, formatting cues and method names from output packets where
  feasible without changing substantive content.
- Reviewers record elapsed time separately; do not infer it from output length.
- Disagreements are adjudicated by a third reviewer or documented consensus.
- Preserve raw independent scores and adjudicated scores.
- Record missing output and non-completion; do not silently exclude poor results.
- Freeze this rubric and the case corpus before revealing condition assignments.
