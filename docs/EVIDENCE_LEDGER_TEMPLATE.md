# NEXUS Evidence Ledger — Work Item Template

Create one ledger per non-trivial work item or maintain an equivalent structured record under the canonical project record.

## Ledger metadata
- Work item ID:
- Title:
- Parent project:
- Owner:
- Scope revision:
- Branch:
- Candidate commit:
- Created / updated (UTC):

## Evidence register

| Evidence ID | Claim / acceptance criterion | Type | Exact reference | Commit / environment | Result | Captured at (UTC) | Producer / reviewer | Limitations |
|---|---|---|---|---|---|---|---|---|
| EV-001 | | TEST_RUN / CI_RUN / REVIEW / BENCHMARK / SOURCE_INSPECTION / OPERATIONAL_DRILL / EXTERNAL_AUTHORITY | | | | | | |

## Traceability matrix

| Requirement ID | Implementation location | Verification / evidence IDs | Status | Remaining gap |
|---|---|---|---|---|
| REQ-001 | | | NOT_VERIFIED | |

## Evidence quality rules

1. Link evidence to the exact claim it supports.
2. Record the exact commit tested; evidence from an earlier commit does not automatically validate a later change.
3. Record command, environment, timestamp, and raw CI/test reference for executable checks.
4. State what the evidence does not prove.
5. Distinguish mocks/fixtures from live integration and local tests from production evidence.
6. Preserve negative, failed, and inconclusive results; do not erase them from the history.
7. External authorization references must be traceable to the authority and scope; a text string alone is not verification.
8. Revalidate evidence when its source, dependency, scope, environment, or validity period changes.
9. Do not infer acceptance from evidence; record the authorized decision separately.
10. If evidence cannot be obtained, mark the claim NOT_VERIFIED and record the blocker.

## Final evidence review
- [ ] Every mandatory acceptance criterion maps to one or more evidence records.
- [ ] Every evidence reference is reachable and corresponds to the stated commit/scope.
- [ ] Evidence limitations are explicit.
- [ ] Negative and inconclusive results are retained.
- [ ] Required independent reviewer has reviewed the evidence.
- [ ] Authorized owner decision is recorded separately.
