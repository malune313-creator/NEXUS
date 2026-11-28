# WHALE FLIGHT — Architecture

## 1. Architectural role

WFE is a separately specified and validated specialist engine. NEXUS governs project-wide policy, permissions, risk boundaries, change impact, and lifecycle navigation. WFE owns its internal constraint-analysis method and produces structured candidate routes and experiment/recovery records. A WFE recommendation is not approval.

## 2. Component boundaries

| Component | Responsibility | Must not do |
|---|---|---|
| WFE Core | WF-1…WF-6 workflow and record contracts | Claim authority or execute external actions |
| Evidence & Provenance | Track source, timestamp, scope, confidence, and evidence status | Treat a source label as proof |
| Constraint Classifier | Represent C1…C7 and controllability | Reclassify mandatory C2 boundaries as optional |
| Strategy Portfolio | Represent relevant route families and trade-offs | Fabricate options to meet a quota |
| Experiment Contract | Define falsifiable, bounded, recoverable tests | Start a test or imply authorization |
| Review & Recovery | Compare outcomes, capture learning and recovery | Relabel failure as success |
| NEXUS PNE/CIE adapter | Exchange project context, impacts, checkpoints, and regression needs | Mutate NEXUS-owned state or approve route |
| Human decision owner | Approve consequential choices and goal/scope changes | Delegate non-delegable legal/safety obligations |

## 3. Data flow

1. NEXUS PNE supplies approved goal/invariants, current project position, affected branches, dependencies, and evidence references.
2. WFE creates the Ocean Map and Constraint Register.
3. WFE records the Goal and Invariant Contract.
4. WFE prepares a strategy portfolio with traceable assumptions, evidence, risks, and trade-offs.
5. Where appropriate, WFE prepares an Ascent Experiment Contract.
6. The human decision owner reviews and approves any consequential experiment or route.
7. After separately authorized execution, WFE records the Ascent Review and Recovery Record.
8. WFE returns candidate route, evidence, unresolved risks, experiment/recovery record, and change-impact hints.
9. NEXUS PNE/CIE maps impacts and required regression checks; the orchestrator coordinates execution.

## 4. Six-stage engine contract

| Stage | Required input | Output | Gate |
|---|---|---|---|
| WF-1 | Goal, scope, context, baseline, known system | Ocean Map | Goal/context sufficiently stated; unknowns explicit |
| WF-2 | Ocean Map, evidence sources | Constraint Register | Classification and provenance recorded; C6 tests identified |
| WF-3 | Goal and scope authority | Goal and Invariant Contract | Invariants and forbidden trade-offs explicit |
| WF-4 | Constraint Register + invariant contract | Strategy Portfolio | Only materially relevant strategies; no hard-boundary bypass |
| WF-5 | Portfolio + decision criteria | Selected candidate / Experiment Contract | Reversibility, guardrails, authorization and rollback specified |
| WF-6 | Authorized execution evidence | Review & Recovery Record | Actuals compared to baseline; adopt/iterate/rollback/stop recorded |

A gate failure returns the work to the relevant earlier stage or records BLOCKED / NOT_VERIFIED. It does not silently skip a stage.

## 5. Safety and authority

- C1 physical/logical invariants and C2 legal/safety/security/authorization boundaries are hard exclusions.
- A route cannot become eligible by scoring highly if it violates an invariant.
- No live API calls, production writes, financial trades, security tests, or irreversible actions are initiated by WFE.
- Experiment authorization must be explicit and external to the WFE validator.
- Prefer the smallest reversible experiment with sufficient safety margin.
- When no evidenced feasible route exists, report that honestly.

## 6. Deterministic software vs. reasoning

The foundation validator is deterministic: it validates record shape, provenance fields, classifications, and declared hard-boundary violations. It does not decide whether a creative route is genuinely novel, whether evidence is true, or which route is best. Those remain explicit reasoning and human-review tasks until independently specified and benchmarked.

## 7. NEXUS integration contract

**Input from PNE:** project ID/revision, goal contract, lifecycle position, active branch/work item, affected nodes, dependency references, approved constraints, and evidence references.

**Output to PNE/CIE:** WFE run ID, protocol revision, Ocean Map, Constraint Register, invariant contract, strategy portfolio, selected candidate (if any), experiment contract (if any), review/recovery record (if any), evidence references, affected-node hints, unresolved risks, and status.

PNE owns navigation and checkpoints; CIE owns impact analysis; the orchestrator owns assignments and execution tracking; human owners approve consequential choices. No shared state is assumed unless a durable host supplies it.

## 8. Explicit non-goals for this increment

No autonomous agent orchestration, no capability installation engine, no USSE novelty claims, no automatic research crawling, no exchange connectivity, no trading, no live experiment execution, and no claims of superiority over TRIZ or other methods.

## 9. Pluggable reasoning boundary

WFE exposes a model-agnostic `ReasoningProvider` protocol. A provider may be model-based, rule-based, or human-assisted. The core prepares a structured request containing the Ocean Map, approved goal, constraint register, strategy-family prompts, and non-bypassable C1/C2 boundaries. Provider output is treated as untrusted candidate material and passes deterministic proposal validation before it can enter WF-4.

No concrete provider implementation is bundled or configured. The core exposes an explicit invocation wrapper for a caller-supplied provider; the wrapper treats its output as untrusted, validates it, and returns proposal-only results. Depending on the supplied adapter, invocation may use external services, so the caller must configure and authorize that provider separately. Provider identity and uncertainty must be recorded. A provider cannot approve, authorize, rank by hidden criteria, or execute a route.

The deterministic exploration scaffold maps C1–C7 classes to relevant strategy families and contextual questions. It expands the search prompt space; it does not claim to generate novel or optimal solutions.
