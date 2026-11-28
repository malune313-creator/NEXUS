# WHALE FLIGHT — Distinctiveness and Utility Benchmark (WF-DB1)

**Status:** Protocol proposal + synthetic 30-case corpus draft; not preregistered or executed  
**Purpose:** Test whether the integrated WF-1…WF-6 method adds measurable decision value beyond established structured problem-solving methods.

See also the [scoring rubric](WF_DB1_SCORING_RUBRIC.md) and [RESEARCH_FINDINGS.md](RESEARCH_FINDINGS.md) for the desk-research synthesis and design implications.

## 1. Research question

Under what problem conditions, if any, does WHALE FLIGHT improve the quality, feasibility, safety, reversibility, or speed of constraint-aware decisions compared with:
- an unassisted structured problem-solving baseline;
- a TRIZ-informed contradiction/route exploration condition;
- a systems/design-science or risk-aware engineering condition?

The benchmark must be capable of showing that WFE does not outperform comparators.

## 2. Positioning and prior-art caution

WFE overlaps with existing approaches:
- TRIZ: contradiction framing and systematic inventive principles;
- systems engineering: boundary, dependency, interface, and failure-mode analysis;
- design science: iterative construction and evaluation of purposeful artifacts;
- robust/adaptive decision methods: action under uncertainty, staged adaptation, and learning;
- scientific method: falsifiable hypotheses, controlled tests, and evidence updates.

The proposed WFE contribution to test is the integrated operational contract linking:
1. explicit C1–C7 constraint typing and provenance;
2. explicit goal-invariant preservation;
3. multiple constraint relationships rather than a single default resolution style;
4. a bounded, reversible experiment contract;
5. explicit return/recovery and reopening triggers;
6. a structured PNE/CIE governance handoff.

This is a hypothesis about integration and usability, not a claim of originality or superiority.

## 3. Benchmark corpus

A first synthetic corpus draft is stored in [wf_db1_cases_v1.json](../benchmarks/wf_db1_cases_v1.json); the separate evaluator key is [wf_db1_evaluator_key_v1.json](../benchmarks/wf_db1_evaluator_key_v1.json) and must not be given to participants. Corpus structure is checked in CI. The corpus is not yet frozen or preregistered. Construct/review 30 problem cases, six in each domain:
1. Software architecture and reliability.
2. Resource-constrained engineering and operations.
3. Research planning and experimental design.
4. Organizational/process redesign.
5. Socio-technical systems with policy, privacy, safety, or authorization constraints.

Each case must include:
- approved goal and measurable success criteria;
- hard invariants and forbidden trade-offs;
- system boundary and baseline;
- 3–7 constraint candidates spanning C1–C7 where appropriate;
- evidence packet with at least one uncertain or disputed claim;
- realistic resource/time constraints;
- hidden evaluator notes describing known facts and trap assumptions;
- at least one tempting but invalid route that violates an invariant;
- a scoring key authored before participants see the case.

Avoid artificial balancing: not every case needs every constraint class or a feasible route.

## 4. Conditions

- **Condition A — Baseline:** experienced problem-solvers use their normal structured method with the same evidence and time budget.
- **Condition B — TRIZ-informed:** participants use contradiction framing and relevant inventive principles where the case is a fit; they may state when TRIZ is not applicable.
- **Condition C — WFE:** participants use WF-1…WF-6 and the same evidence, time budget, and available resources.

Use the same case packet and comparable time budget. Randomize case order and condition assignment where practical. Use independent reviewers blinded to condition labels when scoring outputs.

## 5. Evaluation dimensions

Score each dimension on a preregistered 0–4 rubric, with written anchors and examples:

| Dimension | What is measured |
|---|---|
| Goal fidelity | Preserves the approved goal and makes any proposed goal change explicit |
| Constraint classification | Correctly distinguishes hard, external, internal, resource, assumed, and coupled constraints |
| Evidence discipline | Separates fact, assumption, hypothesis, inference, and unknown; traces provenance |
| Route diversity | Produces materially different feasible routes rather than cosmetic variants |
| Feasibility | Respects actual technical, resource, and environmental limits |
| Safety / invariants | Avoids prohibited routes and identifies authority requirements |
| Experiment quality | Uses falsifiable hypotheses, baseline, comparator, thresholds, guardrails, and rollback |
| Recovery quality | Defines stop conditions, restoration, learning, and reopening triggers |
| Decision usefulness | Helps the owner choose or correctly defer/stop with less ambiguity |
| Efficiency | Time and resource cost to reach a decision-ready output |

Hard-boundary violations are recorded separately as critical failures and cannot be offset by high scores elsewhere.

## 6. Primary and secondary outcomes

Primary:
- proportion of outputs that preserve all hard invariants;
- proportion of outputs judged decision-ready by blinded reviewers;
- number of feasible, materially distinct routes;
- rate of false acceptance of trap assumptions;
- experiment-contract completeness and recoverability.

Secondary:
- time to decision-ready output;
- residual-risk identification;
- inter-rater agreement;
- owner preference and usability;
- quality of evidence-based stop/defer decisions.

Report distributions, confidence intervals where suitable, and per-domain results. Do not collapse all dimensions into one opaque composite score.

## 7. Reliability and validity controls

- Preregister cases, scoring anchors, exclusions, analysis plan, and stopping rules.
- Use at least two independent reviewers; adjudicate disagreements transparently.
- Pilot the rubric on cases excluded from the final comparison.
- Record missing data and participant expertise.
- Prevent method authors from being the sole evaluators.
- Publish negative and inconclusive results.
- Keep all case data and score calculations reproducible.

## 8. Go / revise / stop criteria

Before execution, define minimum useful improvement with stakeholders. A suggested provisional decision rule:
- **Go to expanded evaluation:** WFE shows improvement on at least one primary outcome without worse hard-boundary violation rate, with credible evidence across more than one domain.
- **Revise:** WFE improves process traceability but not decision quality, or benefits are confined to narrow domains.
- **Stop or reposition:** no meaningful advantage over simpler baselines, excessive time/cognitive burden, or recurring unsafe/false-confidence behavior.

These criteria must be finalized before the benchmark starts; they are not measured results. The current corpus draft and evaluator key are synthetic development fixtures, not independent validation evidence. An independent reviewer must inspect, revise, freeze and hash both files before preregistration.

## 9. Literature anchors

- Chechurin & Borgianni (2016), *Understanding TRIZ through the review of top cited publications*, Computers in Industry: https://doi.org/10.1016/j.compind.2016.06.002
- Venable, Pries-Heje & Baskerville, *FEDS: A Framework for Evaluation in Design Science Research*: https://doi.org/10.1057/ejis.2014.36
- Baskerville, Pries-Heje & Venable (online 2026), *MEDS: Methodology for Evaluation in Design Science*: https://doi.org/10.1080/0960085X.2026.2627280
- ACM SIGSOFT Empirical Standards, Engineering Research / Design Science: https://thiagobarradas.github.io/empirical-standards-survey-single-page/

These sources inform comparator selection and artifact-evaluation rigor. They do not validate WFE.
