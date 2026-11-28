# WHALE FLIGHT — Research Findings and Design Implications

**Research snapshot:** 2026-11-28  
**Status:** Desk research; not a systematic review.

## 1. TRIZ and inventive problem solving

Chechurin and Borgianni's review of highly cited TRIZ publications describes a broad body of applications, while also noting that TRIZ development did not follow typical patterns of scientific validation. This is a reason to treat TRIZ as a serious comparator but not to assume that any method's claims are validated merely because the method is widely discussed.

Design implication for WFE:
- Keep contradiction-oriented exploration as an optional specialist technique, not a replacement for WF-1…WF-6.
- Compare route diversity and feasibility against a TRIZ-informed condition.
- Do not claim originality or superiority based on the whale metaphor or the six-stage structure.

Source: Chechurin & Borgianni (2016), *Understanding TRIZ through the review of top cited publications*, Computers in Industry. https://doi.org/10.1016/j.compind.2016.06.002

## 2. Evaluation of designed artifacts

FEDS frames evaluation design around why, when, how, and what to evaluate. It distinguishes formative from summative evaluation and artificial from naturalistic evaluation.

Design implication for WFE:
- Use formative offline tests during engineering.
- Use controlled benchmark cases before any claims about decision quality.
- Use naturalistic case studies only after safe, bounded deployment and appropriate approval.
- Define the evaluated property before selecting a metric.

Source: Venable, Pries-Heje & Baskerville, *FEDS: A Framework for Evaluation in Design Science Research*. https://doi.org/10.1057/ejis.2014.36

## 3. Evaluation program design and proportionality

MEDS (published online 12 February 2026) proposes a four-step evaluation program: set evaluation goals, choose strategy, select properties, and plan individual evaluation episodes. It emphasizes safety, ethics, utility, rigor, efficiency, and uncertainty/risk reduction.

Design implication for WFE:
- Do not attempt a huge benchmark before the workflow and record contracts stabilize.
- Evaluate one property at a time where possible.
- Keep safety and ethics as non-compensatory requirements.
- Use a staged sequence: schema/component checks → workflow checks → integration → comparative evaluation.

Source: Baskerville, Pries-Heje & Venable (2026), *MEDS: Methodology for Evaluation in Design Science*. https://doi.org/10.1080/0960085X.2026.2627280

## 4. Empirical standards for engineering artifacts

The ACM SIGSOFT empirical standards describe design-science work as inventing and evaluating technological artifacts, and call for adequate artifact description, relevance justification, conceptual evaluation, and empirical evaluation through an appropriate method such as case study, controlled experiment, simulation, or benchmark.

Design implication for WFE:
- Maintain a precise artifact description and explicit non-goals.
- Use the proposed WF-DB1 benchmark only after preregistering cases, rubrics, comparators, and stopping rules.
- Report limitations, negative findings, and inconclusive results.

Source: ACM SIGSOFT Empirical Standards, Engineering Research / Design Science. https://thiagobarradas.github.io/empirical-standards-survey-single-page/

## 5. Synthesis

The current WFE design should be treated as a candidate integration of established ideas:
- systems/constraint mapping;
- assumption testing;
- goal/invariant preservation;
- multi-route exploration;
- bounded experimentation;
- explicit recovery and learning;
- governance-aware handoff.

The strongest differentiating hypothesis is not that any individual element is new. It is that WFE's combined, traceable contract may make constraint adaptation more decision-ready and recoverable across multiple domains. WF-DB1 is designed to test this hypothesis. No conclusion is available yet.
