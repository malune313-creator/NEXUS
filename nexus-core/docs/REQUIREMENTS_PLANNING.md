# From a sourced project brief to an engineering plan

`nexus_core.plan_project(brief)` builds a revision-zero Project Intelligence
Map. The brief supplies a project ID, an approved goal, success criteria,
invariants, forbidden tradeoffs and source evidence. Each requirement
identifies a need, deliverable, evidence references, acceptance criteria and,
optionally, prerequisite requirement IDs and numeric priority.

The planner creates design, build and verification tasks. Dependent needs
start after verification of their prerequisites. The PIM retains each need's
source and the IDs of its tasks. Store a new map with `ProjectStore.create`
and use `next_action` to navigate the plan. The brief format and a complete
example are exercised in `nexus-core/tests/test_planning.py`.

To move a task forward, register its result artifact with
`EVIDENCE_REGISTERED` and include the task ID in the evidence record's
`subject_node_ids`. Then append a revision-checked
`NODE_VERIFICATION_RECORDED` event with the task's `node_id` and a
`criteria` list of criterion IDs, PASSED or FAILED outcomes, and linked
evidence references. Failed checks keep dependent work blocked. Passing all
checks records VERIFIED and unlocks eligible dependent tasks.

The caller supplies the approved brief and authenticates reviewers. NEXUS
structures the work and records verification outcomes. Design documents,
implementation artifacts, and the truth of test results come from the people
or tools performing the work.
