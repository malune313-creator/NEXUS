import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nexus_core.codex_handoff import build_codex_handoff, run_codex_handoff
from nexus_core.engine import RevisionConflict, ValidationError
from nexus_core.planning import plan_project


class CodexHandoffTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "repo"
        self.root.mkdir()
        self.worktree = Path(directory.name) / "work"
        self.git("init", "-q")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "commit", "-q", "--allow-empty", "-m", "baseline")
        self.git("worktree", "add", "-q", "-b", "nexus-task", str(self.worktree))
        self.project = plan_project({
            "project_id": "demo", "approved_goal": "Reproduce offline input",
            "success_criteria": ["Two runs match"], "invariants": ["Keep inputs unchanged"],
            "forbidden_tradeoffs": ["No network writes"],
            "evidence": [{"evidence_id": "plan", "source": "repo://requirements"}],
            "requirements": [{
                "requirement_id": "capture", "need": "Inputs cannot be reproduced",
                "deliverable": "Input archive", "evidence_refs": ["plan"],
                "acceptance_criteria": ["Archive checksum is reproducible"],
            }],
        })
        self.handoff = build_codex_handoff(self.project, base_commit=self.git("rev-parse", "HEAD"))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def test_submit_one_task_and_collect_worktree_evidence(self):
        real_run = subprocess.run

        def run(args, **kwargs):
            if args[0] != "codex":
                return real_run(args, **kwargs)
            self.assertEqual(kwargs["cwd"], self.worktree)
            self.assertIn("design:capture", kwargs["input"])
            self.assertIn("workspace-write", args)
            (self.worktree / "design.md").write_text("capture plan", encoding="utf-8")
            output = Path(args[args.index("--output-last-message") + 1])
            output.write_text(json.dumps({
                "summary": "Drafted design", "reported_checks": ["reviewed design"],
                "open_items": [],
            }), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0)

        with patch("nexus_core.codex_handoff.subprocess.run", side_effect=run):
            report = run_codex_handoff(self.project, self.handoff, self.worktree)
        self.assertEqual(report["status"], "NEEDS_REVIEW")
        self.assertEqual(report["worktree_status"], ["?? design.md"])
        self.assertEqual(self.project["revision"], 0)

    def test_rejects_stale_task_and_primary_checkout(self):
        self.project["revision"] += 1
        with self.assertRaises(RevisionConflict):
            run_codex_handoff(self.project, self.handoff, self.worktree)
        self.project["revision"] -= 1
        with self.assertRaisesRegex(ValidationError, "separate Git worktree"):
            run_codex_handoff(self.project, self.handoff, self.root)
