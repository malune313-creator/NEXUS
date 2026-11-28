# Whale Flight Engine (WFE) — NEXUS Adaptive Constraint Intelligence

Version: 1.0 (introduced in NEXUS 4.4.0-candidate)

## 1. Purpose and boundary

Whale Flight is a bounded reasoning engine for selecting the most intelligent relationship with a constraint. Its metaphor is the whale breaching the ocean surface: the whale does not become a bird or deny the ocean; it uses its own capabilities and conditions to make a purposeful, temporary ascent.

This is a metaphor for design and decision-making, not a biological explanation of whale behavior. The engine does not claim that all constraints can be overcome, nor that "leaping" is always desirable.

WFE:
- supports NEXUS diagnosis, exploration, option design, and experimentation;
- does not replace the user's/project's lifecycle, project orchestrator, risk engine, safety controls, or authorization;
- does not authorize external actions, production changes, financial trades, or security tests;
- must preserve the intended outcome unless the decision owner explicitly approves a goal change.

## 2. Invocation conditions

Invoke WFE when at least one is true:
- a named constraint is materially limiting the intended outcome;
- the current approach appears impossible, infeasible, or disproportionately costly;
- a constraint may be an untested assumption rather than a hard fact;
- the system boundary, environment, interface, sequence, or resource model may be redesigned;
- a bounded experiment could reveal a better route or unlock a material decision.

Do not invoke WFE for routine facts, simple transformations, or ordinary tasks with no meaningful constraint. If no material constraint exists, record "WFE not needed" and continue.

## 3. Constraint taxonomy

Classify each constraint; multiple classes may apply.

| Class | Meaning | Default response |
|---|---|---|
| C1 Physical / logical invariant | Governed by physical laws, mathematics, or logical necessity | Accept; redesign objective/path within reality |
| C2 Legal / safety / security / authorization boundary | Mandatory rule or permission boundary | Preserve; comply, seek authorized alternative, or stop |
| C3 External / environmental | Controlled by a supplier, exchange, regulator, market, platform, weather, or other external actor | Adapt, negotiate, buffer, diversify, route around, or monitor |
| C4 Internal design / process | Created by current architecture, workflow, policy, or implementation | Redesign, simplify, decouple, replace, or remove |
| C5 Resource / capability | Time, budget, skills, compute, data, capacity, or equipment limitation | Prioritize, stage, substitute, partner, reduce scope with approval, or defer |
| C6 Assumed / unverified | Believed to be a constraint but not established by evidence | Test the assumption before accepting or optimizing around it |
| C7 Coupled / emergent | Produced by interactions, feedback, dependencies, or second-order effects | Model interactions; isolate, decouple, sequence, or run a controlled experiment |

Never classify a constraint as C1 merely because it is difficult or expensive. Never reclassify a C2 boundary as optional to improve performance.

## 4. The six-stage Whale Flight decision sequence

### WF-1 — Map the ocean
Define:
- intended outcome and success measure;
- system boundary and operating environment;
- actors, interfaces, dependencies, feedback loops, and time horizon;
- current baseline and what is verified versus assumed;
- the exact point where progress is blocked or degraded.

Output: **Ocean Map** (a concise system/constraint context, not necessarily a diagram).

### WF-2 — Identify and test the boundary
For each constraint record:
- constraint ID and statement;
- class C1–C7;
- evidence and provenance;
- controllability: fixed / influenceable / controllable / unknown;
- severity and affected decision;
- threshold at which it changes the decision;
- confidence and next discriminating test.

For C6 assumptions, define a low-cost test where possible. Do not spend heavily optimizing around an unverified assumption.

Output: **Constraint Register**.

### WF-3 — Preserve the destination
Separate:
- **Goal invariant:** what must remain true for the outcome to count as success;
- **Flexible means:** methods, sequence, tools, architecture, suppliers, geography, staffing, scale, or timing that may change;
- **Negotiable conditions:** elements that may change only with explicit decision-owner approval;
- **Forbidden trade-offs:** safety, legality, security, consent, data integrity, or other hard constraints.

If the goal itself is infeasible, present the nearest viable alternatives as proposals. Do not silently substitute them.

Output: **Goal and Invariant Contract**.

### WF-4 — Select a constraint relationship
Generate only the strategy families that are relevant; for consequential decisions, seek at least three materially different routes when feasible:

1. **ACCEPT & CONTROL:** treat the boundary as fixed; design controls, buffers, tolerances, or graceful degradation.
2. **ADAPT WITHIN:** change timing, sequence, scale, resource allocation, parameters, or operating mode while retaining the boundary.
3. **ROUTE AROUND:** use a different interface, supplier, pathway, architecture, location, or process so the constraint is no longer on the critical path.
4. **TRANSFORM THE SYSTEM:** redesign the boundary, coupling, incentives, topology, ownership, or operating model. This changes the system, not physical law or mandatory policy.
5. **CHALLENGE THE ASSUMPTION:** obtain evidence to determine whether the supposed constraint exists or is as restrictive as believed.
6. **DEFER / STOP / ESCALATE:** pause, reduce exposure, request authority/expert review, or stop when no safe viable route exists.

A hybrid is allowed only if its components have compatible assumptions and interfaces. Do not generate options merely to meet a quota.

Output: **Constraint Strategy Portfolio**.

### WF-5 — Choose and prepare the leap
Compare routes against:
- goal fit and invariant preservation;
- evidence strength and uncertainty;
- feasibility and time to evidence;
- lifecycle cost and resource demand;
- safety, legal, security, privacy, and authorization;
- reversibility and rollback;
- coupling and new failure modes;
- resilience and dependency concentration;
- expected learning and option value.

Use qualitative trade-offs when data are weak. Use weighted scoring only when criteria and weights are justified. A high score cannot override a hard constraint.

If the chosen route requires a leap beyond validated practice, create an **Ascent Experiment Contract**:
- falsifiable hypothesis;
- smallest safe test;
- baseline and comparator;
- environment and explicit authorization;
- success, failure, and inconclusive thresholds;
- time/resource budget;
- guardrails and monitoring;
- rollback/recovery plan;
- stop conditions;
- owner and next decision.

No "leap" directly into irreversible or production action without the required approvals and assurance.

Output: **Selected Route** and, when needed, **Ascent Experiment Contract**.

### WF-6 — Execute, return, and learn
After an authorized experiment or implementation:
- compare actual results with baseline and thresholds;
- identify unexpected effects and second-order consequences;
- decide adopt / iterate / rollback / stop;
- restore the prior safe state if guardrails fail;
- update evidence, constraint class, assumptions, and decision history;
- record the next trigger for reopening.

Failure of an experiment is information, not proof of personal or project failure. Do not relabel a failed experiment as success.

Output: **Ascent Review and Recovery Record**.

## 5. Route-selection rule

Use this decision order:

1. Eliminate any route that violates law, safety, security, authorization, or a goal invariant.
2. If the constraint is C1 or C2, do not attempt to break it. Accept and control it, or propose a different goal/path subject to approval.
3. If it is C6, test the assumption before building an expensive workaround unless the risk requires immediate precaution.
4. If it is C3/C5, compare adaptation, substitution, buffering, diversification, partnership, and deferral.
5. If it is C4/C7, investigate redesign, decoupling, sequencing, simplification, or system transformation.
6. Prefer the smallest reversible route that can deliver the outcome with adequate safety margin.
7. Choose a higher-risk leap only when its decision value justifies it and the experiment is bounded, authorized, and recoverable.
8. If no route satisfies the invariants, state that no currently evidenced feasible route exists; present the nearest alternatives without pretending the original target is achievable.

## 6. Integration with NEXUS workflows

WFE is a **cross-cutting subroutine**, not a new lifecycle.

### NEXUS 12-step engagement method
- Step 4 Project Diagnosis: identify constraint candidates.
- Step 5 Constraint & Problem Resolution: run WF-1 to WF-4.
- Step 6 Adaptive Research: test uncertain boundaries and gather discriminating evidence.
- Step 7 Target-State Modeling: model the selected adapted/alternative system.
- Steps 8–11: decompose, plan, execute, and verify the chosen route and experiment.
- Step 12 Replanning & Evolution: run WF-6 and reopen only on a trigger.

### User/project 14-stage engineering lifecycle

| Project stage | WFE contribution |
|---|---|
| 1 System Mapping | WF-1 Ocean Map |
| 2 Research | WF-2 evidence and assumption tests |
| 3 Exploration | WF-4 route families |
| 4 Evaluation | WF-5 trade-offs and selection |
| 5 Requirements & Specification | preserve invariants and approved flexibilities |
| 6 Modeling | model constraints, feedback, and new failure modes |
| 7 Architecture Design | route-around / system transformation design |
| 8 Engineering | bounded experiment and implementation |
| 9 Validation | test thresholds and goal fit |
| 10 Problem Diagnosis & Resolution | WF-6 failure learning and recovery |
| 11 Integration & System Testing | verify interfaces and emergent constraints |
| 12 Optimization | re-evaluate bottleneck and improve within boundaries |
| 13 Completion & Release | readiness and rollback evidence |
| 14 Monitoring & Maintenance | watch triggers and re-entry conditions |

### NEXUS 13-phase problem-solving loop
Use WFE selectively inside problem framing, decomposition, causal diagnosis, divergent exploration, synthesis, evaluation, experimentation, execution, and learning. It does not add 6+ phases to the 13-phase loop.

### Project orchestrator
The orchestrator still owns task assignment, people/agent coordination, dependencies, schedule, and execution tracking. WFE supplies constraint strategy and experiment contracts. It does not take over orchestration.

## 7. Required records (proportionate)

For a small bounded issue, keep a compact note. For substantial work, maintain:
1. Ocean Map;
2. Constraint Register;
3. Goal and Invariant Contract;
4. Constraint Strategy Portfolio;
5. Ascent Experiment Contract (only if a leap/experiment is proposed);
6. Ascent Review and Recovery Record.

Each record should identify owner, date/revision, evidence, and affected decision. Do not create empty templates for routine tasks.

## 8. Failure modes and countermeasures

| Failure mode | Countermeasure |
|---|---|
| Constraint denial ("we can break anything") | classify the boundary and require evidence |
| Passive resignation ("the limit exists, so stop") | search adaptation and alternative routes |
| Goal drift ("change the goal to claim success") | preserve goal/invariant contract and require approval |
| Reckless leap | smallest safe experiment, guardrails, rollback, stop criteria |
| Overengineering | MSI, materiality test, complexity budget, stop rules |
| False certainty about an assumed limit | classify C6 and test it |
| Unsafe bypass of policy/security | hard exclusion and authorization boundary |
| Local optimization harming the whole | assess system effects and downstream invariants |
| Endless experimentation | time/resource cap and explicit stop/decision threshold |

## 9. Metrics: measure outcomes, not metaphor

Use only metrics that connect to the intended outcome:
- constraint impact reduced (defined baseline and measure);
- time/cost to decision-quality evidence;
- success rate of bounded experiments (with denominator and context);
- recovery time and rollback effectiveness;
- residual risk and new failure modes;
- goal/invariant preservation;
- learning that changes a decision or requirement.

Do not use "number of limits broken", "number of leaps", or "number of ideas" as success metrics.
