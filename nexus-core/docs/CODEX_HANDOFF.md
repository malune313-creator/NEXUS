# Run one NEXUS task with Codex

Install NEXUS Core and an authenticated Codex CLI on the execution host.
Create a separate clean Git worktree for the selected repository and commit.

```python
from nexus_core.codex_handoff import build_codex_handoff, run_codex_handoff

handoff = build_codex_handoff(project_map, base_commit=commit_sha)
result = run_codex_handoff(project_map, handoff, worktree_path)
```

The handoff binds the next actionable task and its acceptance criteria to
the project revision and Git commit. The runner checks the project and
worktree before invoking Codex in workspace-write mode. The result includes
the agent's reported checks and Git's observed worktree status. Codex edits
the worktree for review and is instructed to leave publication to the caller.

Review the diff and independently verify the checks. Register the verified
artifacts through the normal NEXUS evidence and verification events. The
runner submits one task per explicit call and returns NEEDS_REVIEW. It does
not advance the project map or start another task.
