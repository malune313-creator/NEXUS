# PNE Checkpoint, Resume and Drift Reconciliation 1.0

## Scope
This increment adds deterministic checkpoint creation and resume reconciliation.
It is pure: it does not mutate the project, persist checkpoints, dispatch tasks,
or authorize external actions. Callers must persist returned records through an
authorized store workflow.

## Checkpoint
A checkpoint binds to project ID and revision and records lifecycle stage, goal
digest, node navigation-state digest, dependency digest, full-map digest, node
identity set, timezone-aware timestamp, actor, reason and protocol version.
Digests use SHA-256 over canonical UTF-8 JSON. They detect drift but are not
digital signatures, trusted timestamps or protection against privileged rewriting.

## Resume classifications
- RESUME_SAFE: no drift detected.
- RESUME_WITH_REVALIDATION: revision or navigation state changed; revalidate work.
- RESUME_REQUIRES_REVIEW: goal, dependency structure or node identity changed;
  owner review is required.

Every result contains a fresh PNE next-action recommendation. Dispatch is always
disabled. No result grants permission to perform external actions.

## Fail-closed validation
Reject wrong-project checkpoints, unsupported versions, missing fields, invalid
revision/digest/node IDs, duplicate node IDs, invalid timestamps and invalid
current project maps. Goal/dependency/removal drift requires owner review.

## API
- create_checkpoint(project, checkpoint_id=..., actor=..., reason=..., timestamp=...)
- reconcile_checkpoint(project, checkpoint)

Both functions are pure. A dedicated persisted checkpoint event/API remains a
separate integration task; this increment does not silently mutate canonical maps.

## Tests
Run: python -m unittest discover -s nexus-core/tests -v

Coverage: unchanged resume, revision-only drift, goal drift, dependency drift,
node-state drift, cross-project rejection, digest tampering and timezone checks.
