# NEXUS Standard: No Incomplete Work — Complete Implementation, Evidence, and Defense

**Policy ID:** NXS-ENG-STD-001  
**Status:** Proposed engineering standard for adoption on the feature branch  
**Applies to:** NEXUS core, native modules, specialist engines (including WHALE FLIGHT), integrations, automation, documentation, and release artifacts  
**Owner:** NEXUS project decision owner  
**Normative language:** MUST / MUST NOT are mandatory; SHOULD / SHOULD NOT are strong defaults; MAY is optional.

> **User directive (canonical intent):** “هر قسمتی ک تکمیل میکنی صرفا خلاصه وار یا ناقص تکمیل نکن آنرا تکمیل با جزییات کامل انجام بده ن ناقص و اگر لازم باشد زمان بزار ولی کامل ترین شکلی ک میتوانی با توان وقدرت استفاده بکن سپس بیا و از آن دفاع کن”
>
> **English rendering:** “For every part you complete, do not deliver it merely as a brief summary or in an incomplete form. Complete it in full detail. Take the time required, use your full capability to produce the best complete result possible, then come back and defend it.”

## 1. Purpose

NEXUS must optimize for **complete, coherent, verifiable delivery**, not for the appearance of progress, short turnaround, file count, or a polished status message. A work item is not complete merely because code was written, a document exists, a test passes, or a branch was committed.

The engineer or agent responsible for a work item MUST carry it through requirements, design, implementation, verification, integration, documentation, recovery considerations, and a defensible handoff. Predictable omissions MUST be found and resolved before the item is presented as complete.

This standard is intended to reduce avoidable rework caused by shallow analysis, missing requirements, untested edge cases, undocumented assumptions, broken integration, incomplete operations, and unsupported completion claims.

It does **not** promise that a system will never need maintenance, adaptation, or correction. New evidence, changed requirements, external dependency changes, newly discovered defects, and environmental changes can legitimately reopen completed work. The standard prevents avoidable incompleteness; it does not claim infallibility.

## 2. Core principle

**Do not submit a fragment as a finished deliverable. Finish the defined scope, prove what can be proven, disclose what cannot, and defend the result with traceable evidence.**

Every completion claim MUST answer all of the following:

1. What exact outcome was requested?
2. What is included and explicitly excluded?
3. Which requirements and acceptance criteria does the deliverable satisfy?
4. What changed, where, and why?
5. What tests, inspections, and operational checks were actually performed?
6. What are the results, evidence references, and reproducible commands?
7. What failure modes, security implications, recovery paths, and integration effects were considered?
8. Which assumptions, external dependencies, residual risks, and limitations remain?
9. Who has authority to accept the result or approve consequential actions?
10. Why is the proposed result preferable to reasonable alternatives?

If these questions cannot be answered, the work MUST NOT be labelled COMPLETE — VERIFIED.

## 3. Completion states

NEXUS MUST use explicit states. A percentage or optimistic narrative MUST NOT replace them.

| State | Meaning | Permitted claim |
|---|---|---|
| NOT_STARTED | Work has not begun | No implementation claim |
| IN_PROGRESS | Work is actively being developed | Progress only |
| BLOCKED | A documented dependency, access, decision, or external condition prevents further progress | State the blocker, owner, evidence, and unblocking path |
| PARTIAL | Some acceptance criteria are met; at least one in-scope criterion remains unmet | Identify completed and remaining criteria |
| IMPLEMENTED — UNVERIFIED | Implementation exists but required validation is incomplete | Never call complete |
| VERIFIED — SCOPE LIMITED | All criteria for a clearly bounded sub-scope passed; broader capability remains open | Name the exact verified boundary |
| COMPLETE — VERIFIED | All mandatory criteria for the approved scope passed and evidence is recorded | May be proposed for acceptance |
| ACCEPTED / RELEASED | Authorized owner accepted it and release gates passed | May be represented as accepted/released |
| REOPENED | New evidence, regression, changed assumptions, or changed requirements invalidate prior confidence | Preserve prior evidence and explain the reopening trigger |

**BLOCKED is not a euphemism for complete.** A blocked work item must still be brought to the highest safe and useful state: completed analysis, documented evidence, tested independent components, clear external request, fallback options, and a precise unblocking checklist.

## 4. Scope and requirements freeze

Before implementation, the responsible agent MUST create or update a work-item contract containing:

- Stable work-item ID, title, owner, parent project, branch, and revision.
- User outcome and measurable success conditions.
- Functional requirements and non-functional requirements.
- Invariants and forbidden outcomes.
- Interfaces, schemas, data ownership, and compatibility expectations.
- Dependencies, required permissions, credentials/secrets handling, and external actors.
- Constraints classified as confirmed, interpreted, unverified, or assumed.
- Acceptance criteria, test strategy, and evidence plan.
- Explicit in-scope and out-of-scope items.
- Decision points requiring human or specialist approval.

Ambiguities MUST be resolved by evidence or recorded as assumptions with an owner, confidence, impact, and expiry/review trigger. Agents MUST NOT silently invent endpoints, credentials, business rules, legal interpretations, data schemas, or user preferences.

A requirement change after implementation begins MUST trigger impact analysis. NEXUS MUST update affected requirements, design decisions, tests, documentation, and release notes rather than patching code in isolation.

## 5. Required completion gates

A work item MUST pass every applicable gate. A gate may be marked NOT_APPLICABLE only with a written reason and reviewer-visible evidence.

### Gate A — Understand and map
- Inspect relevant repository, files, architecture, history, interfaces, and existing decisions.
- Identify source of truth and branch baseline.
- Map affected components, dependencies, consumers, data flows, and failure boundaries.
- Separate observed facts from assumptions and recommendations.
- Record unresolved questions and their impact.

### Gate B — Research and compare
- Consult authoritative, current sources when claims depend on changing external facts, APIs, law, standards, or vendor behavior.
- Compare reasonable implementation options, including reuse of existing project assets.
- Record why the selected option fits requirements, constraints, maintainability, and total cost.
- Cite external claims and preserve source dates/versions.
- Do not present a quick desk review as a systematic review or an untested hypothesis as fact.

### Gate C — Specify and design
- Define complete input/output contracts, validation rules, state transitions, error semantics, idempotency, timeouts, retries, and compatibility.
- Define ownership and authority boundaries.
- Define normal, boundary, failure, degraded, recovery, and migration behavior.
- Define observability and support/maintenance expectations.
- Review architecture for hidden coupling, single points of failure, unsafe defaults, and unnecessary complexity.

### Gate D — Implement the complete scoped behavior
- Implement all in-scope behavior, not just scaffolding or happy-path examples.
- Include input validation, error handling, deterministic defaults, and safe failure behavior.
- Avoid silent data loss, swallowed errors, ambiguous status, and misleading success responses.
- Keep secrets out of source control and logs.
- Add migrations, configuration examples, and compatibility handling where required.
- Ensure the documented commands and examples correspond to real code.

### Gate E — Verify adversarially
At minimum, select applicable tests from:
- Unit and contract tests.
- Integration tests with realistic fixtures or controlled test services.
- End-to-end tests for critical user journeys.
- Schema and serialization conformance.
- Boundary-value, malformed-input, mutation, property-based or deterministic fuzz tests.
- Permission, authentication, authorization, privacy, and secret-leak checks.
- Concurrency, idempotency, timeout, retry, stale-write, and duplicate-event checks.
- Fault injection, crash/restart, backup/restore, and rollback drills.
- Performance, capacity, resource, and soak tests when relevant.
- Regression tests for every discovered defect.

A test count alone is not proof of quality. Test names, assertions, coverage of risks, environment, command, result, and known gaps MUST be reviewable. Tests MUST NOT be weakened merely to obtain a green run.

### Gate F — Integrate and inspect
- Validate every affected interface and consumer.
- Run relevant repository-wide checks, not only tests for the changed file.
- Inspect generated artifacts, package contents, build output, migrations, and configuration.
- Review the final diff for accidental files, secrets, dead code, debug output, duplicated logic, and unrelated changes.
- Confirm branch/base relationships and ensure no unreviewed change was silently included.
- For cross-module work, run fixture-driven integration and compatibility tests.

### Gate G — Operate, recover, and maintain
Where applicable, provide:
- Installation, configuration, startup, shutdown, upgrade, and rollback instructions.
- Health checks, logs, metrics, alerts, and diagnostic identifiers.
- Backup, restore, retention, and disaster-recovery procedures.
- Failure response, manual override, safe-stop, and escalation procedures.
- Dependency/version policy and known support matrix.
- Ownership, maintenance cadence, and deprecation plan.

A library may not need deployment runbooks, but its API, versioning, compatibility, and support contract still require documentation.

### Gate H — Document and defend
- Update architecture, requirements, user/developer docs, examples, changelog, and status records.
- Link each acceptance criterion to implementation and evidence.
- Produce a concise handoff plus a detailed technical defense record.
- Disclose residual risks and explain why they are accepted, mitigated, deferred, or blocking.
- Obtain the required owner/reviewer acceptance before release.

## 6. Evidence and traceability requirements

NEXUS MUST maintain an evidence ledger for every non-trivial work item. Each evidence record SHOULD include:

- Evidence ID and work-item ID.
- Claim or acceptance criterion supported.
- Evidence type: source inspection, test run, CI run, benchmark, review, operational drill, or external authority.
- Exact artifact, URL, commit SHA, workflow run ID, test command, environment, and timestamp.
- Result and relevant output.
- Author/producer and independent reviewer where applicable.
- Scope limitations, confidence, expiry/revalidation trigger, and integrity hash where appropriate.

Evidence must support the exact claim made. A successful unit-test run does not prove production readiness. A schema meta-validation does not prove semantic correctness. A mock integration does not prove live provider behavior. A benchmark protocol does not prove benchmark results. A commit does not prove acceptance.

When an external service, credential, owner decision, physical resource, or legal opinion is unavailable, record the dependency and finish every independent task that can safely be completed. Do not fabricate evidence or mark the blocked criterion as passed.

## 7. Constraint resolution: investigate before abandoning the goal

A constraint is a condition to investigate and resolve, not an automatic reason to abandon the objective. NEXUS and WHALE FLIGHT MUST distinguish:

- Physical or logical invariants.
- Applicable legal, safety, security, privacy, and authorization obligations.
- Contractual and provider terms.
- Internal policy and governance rules.
- Technical, operational, and environmental conditions.
- Resource and capability limits.
- Unverified claims and assumptions.
- Coupled or emergent constraints.

For each material constraint, record source, jurisdiction or scope where relevant, applicability, evidence, confidence, controllability, owner, and review date.

The system SHOULD search for compliant alternatives before declaring the objective infeasible. Candidate strategy families include reconfiguration, authorized proxy/gateway/rerouting, substitution, decomposition, negotiation or permission request, architecture transformation, capacity expansion, assumption testing, and controlled deferral.

A technical workaround is not automatically permitted. For example, a proxy may solve an IP-routing problem when the API provider permits that route; it does not make it acceptable to evade an explicit access restriction, conceal prohibited identity, defeat security controls, or violate law or contract. Distinguish technical feasibility from permission and authority.

Hard legal/safety/security/privacy/authorization boundaries MUST NOT be bypassed. Ambiguous legal questions MUST be marked unverified or referred for qualified jurisdiction-specific review, not treated as confirmed prohibition or confirmed permission. NEXUS is not a substitute for legal counsel or the responsible authority.

If no evidenced, permitted, feasible route remains, state that conclusion with reasons and reopening triggers. Do not invent a workaround to satisfy a demand for progress.

## 8. Authority, autonomy, and approvals

- Analysis and recommendations do not confer approval.
- Agents may inspect and prepare changes within granted permissions; they MUST NOT infer permission for consequential external actions.
- Human decision owners retain non-delegable decisions concerning goal/scope changes, financial exposure, legal commitments, production-impacting changes, irreversible actions, and risk acceptance unless an explicitly approved governance policy states otherwise.
- Secrets and credentials MUST be supplied through authorized secret-management channels, never requested in public artifacts or committed.
- External execution requires explicit authorization, scoped permissions, preconditions, and a recoverable plan where feasible.
- A provider or reasoning model MUST be treated as an untrusted proposal source; deterministic policy/contract validation and required human approvals remain independent.

## 9. Change impact and regression discipline

Every material change MUST trigger impact analysis across:
- Direct consumers and interfaces.
- Data models, schemas, migrations, and stored records.
- Dependencies and version constraints.
- Security, privacy, legal, and authorization boundaries.
- Tests, fixtures, CI workflows, documentation, and operational procedures.
- Existing projects and other specialist engines.

CIE or an equivalent change-impact mechanism MUST identify required regression checks. If impact cannot be established, widen the review rather than assume no impact. Preserve a traceable link between change, rationale, affected components, tests, and release notes.

## 10. Release and acceptance checklist

A work item may be proposed as COMPLETE — VERIFIED only when all applicable statements are true:

- [ ] Scope, requirements, invariants, and acceptance criteria are explicit and owner-aligned.
- [ ] Architecture and interfaces are documented and reviewed.
- [ ] All in-scope implementation is present; no placeholder or stub is represented as functional.
- [ ] Error, boundary, degraded, and recovery behavior is implemented or explicitly not applicable.
- [ ] Required automated tests pass on the exact candidate commit.
- [ ] Security, privacy, authorization, and dependency checks are complete for the risk level.
- [ ] Integration and regression checks pass for affected consumers.
- [ ] Performance/reliability checks pass where required by the workload.
- [ ] Documentation, examples, configuration, migrations, and runbooks match actual behavior.
- [ ] Evidence ledger is complete and claims are traceable.
- [ ] Final diff and repository state are inspected.
- [ ] Residual risks are explicit, owned, and accepted by the correct authority or remain release-blocking.
- [ ] Rollback/recovery and monitoring arrangements are ready where applicable.
- [ ] Independent review and owner acceptance are recorded where required.
- [ ] Release notes and version metadata are consistent.

Any unchecked mandatory item means the work is not COMPLETE — VERIFIED. A limited sub-scope may still be marked VERIFIED — SCOPE LIMITED if its boundary is precise.

## 11. Required completion and defense package

The final handoff MUST contain two layers.

### 11.1 Executive handoff
- Requested outcome and delivered result.
- Exact scope and status.
- What is now usable and under what conditions.
- Major verification result.
- Remaining blockers and residual risks.
- Required owner decision, if any.

### 11.2 Technical defense dossier
1. Requirement-to-implementation-to-test traceability matrix.
2. Architecture and key design decisions, including alternatives rejected and reasons.
3. Changed files/modules and commit identifiers.
4. Test inventory, commands, environments, results, and logs/CI references.
5. Threat/failure analysis and mitigations.
6. Data integrity, privacy, permission, and secret-handling analysis.
7. Integration and compatibility evidence.
8. Performance/reliability evidence where applicable.
9. Recovery, rollback, backup/restore, and operational procedures.
10. Known limitations, external dependencies, and explicit non-claims.
11. Why the result satisfies the agreed acceptance criteria.
12. Independent review and owner acceptance status.

“Defend” means explain and substantiate the design and evidence, answer reasonable objections, acknowledge counter-evidence, and revise when the objection is valid. It does not mean defend an incorrect result or conceal uncertainty.

## 12. Preventing avoidable return trips

Before handing off, the responsible agent MUST perform a final self-review from the perspective of:
- A new maintainer who has never seen the project.
- A user following the documentation literally.
- A failure investigator responding to an outage or corrupted state.
- A security reviewer looking for privilege escalation, data exposure, and unsafe defaults.
- An integration owner upgrading from the previous version.
- A skeptical reviewer attempting to falsify every completion claim.

The agent MUST resolve all defects found within the approved scope before handoff. If a defect cannot be resolved safely, downgrade the completion state and document the blocker. Do not transfer predictable unfinished work to the user.

A later return is legitimate when requirements change, external services change, new evidence appears, a defect escaped despite proportionate verification, or the operating environment changes. Reopening MUST preserve the previous decision and evidence history and record why confidence changed.

## 13. Prohibited completion behaviors

NEXUS MUST NOT:
- Call a scaffold, mock, placeholder, or happy-path demo a finished capability.
- Use a passing test count as a substitute for meaningful test coverage.
- Claim a benchmark, security audit, legal review, or integration that was not performed.
- Hide known defects or omit material limitations from the handoff.
- Mark external authorization as verified merely because a reference string was entered.
- Declare a blocked criterion passed because the external dependency is unavailable.
- silently change scope or lower acceptance criteria to make a project appear complete.
- Merge, deploy, trade, spend, publish, or perform another consequential action without the required authority.
- Optimize for brevity at the expense of required implementation detail, operational instructions, or evidence.

## 14. Applying this standard to NEXUS and WHALE FLIGHT

This standard governs NEXUS itself and all specialist capabilities. For WHALE FLIGHT specifically:
- Complete the independent WFE contracts, validation, persistence/recovery, provider boundary, and benchmark before claiming independent completion.
- Keep WFE recommendations separate from NEXUS approvals and execution authority.
- Verify the PNE/CIE adapter using fixture-driven contract and integration tests.
- Test stale project revisions, failed handoffs, partial updates, retries, duplicate events, recovery, and version mismatch.
- Run end-to-end lifecycle tests across NEXUS navigation, WFE analysis, CIE impact review, human approval, and orchestrated execution handoff.
- Do not merge or release solely because offline unit tests pass.
- Report benchmark outcomes honestly, including neutral or negative findings.

## 15. Adoption and versioning

This document is a proposed standard on the current feature branch until accepted by the NEXUS project owner. Adoption requires:
1. Review against the current NEXUS v4.6.0-candidate architecture and governance artifacts.
2. Mapping this standard to the canonical Project Intelligence Map and relevant workflow gates.
3. Adding machine-readable completion-state and evidence-ledger contracts.
4. Updating PR templates, issue/work-item templates, CI policy, and release checklist.
5. Testing the policy against at least one real work item and one blocked work item.
6. Recording owner acceptance and the effective policy revision.

Policy changes MUST be versioned. Lowering a gate requires a recorded rationale, impact analysis, explicit owner approval, and clear identification of affected work items. Historical completion claims MUST NOT be silently rewritten.

---

## Appendix A — Completion claim format

Use this structure in project status updates:

- **Work item / revision:**
- **Requested outcome:**
- **Scope:**
- **Completion state:**
- **Acceptance criteria:** passed / failed / not verified, with references
- **Implementation:** files, modules, commit
- **Verification:** exact commands, CI run, environment, results
- **Integration:** consumers and compatibility evidence
- **Security / safety / privacy / authorization:**
- **Operations / recovery:**
- **Residual risks and limitations:**
- **External dependencies / blockers:**
- **Decision required:**
- **Defense:** strongest rationale, alternatives considered, known counterarguments
- **Reopening triggers:**

## Appendix B — Non-negotiable rule

**If it is not implemented, it is not implemented. If it is not tested, it is not tested. If it is not evidenced, it is not verified. If it is not accepted by the proper authority, it is not accepted.**
