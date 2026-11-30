import base64
import unittest
from unittest.mock import patch
from urllib.error import URLError

from nexus_core.discovery import discover_github_project


class GitHubDiscoveryTests(unittest.TestCase):
    def setUp(self):
        document = """# Overview
- [x] Already done
- [ ] Add offline replay
```markdown
- [ ] Example only
```
## Next increments — ordered, not yet implemented
1. Archive raw input
## Other
- Ignore this note
"""
        self.responses = {
            "/repos/acme/example": {"full_name": "Acme/Example", "default_branch": "main"},
            "/repos/acme/example/commits/main": {"sha": "commit", "commit": {"tree": {"sha": "tree"}}},
            "/repos/acme/example/git/trees/tree?recursive=1": {"tree": [
                {"type": "blob", "path": "docs/notes.md", "sha": "notes"},
                {"type": "blob", "path": "README.md", "sha": "readme"},
            ]},
            "/repos/acme/example/git/blobs/readme": {
                "encoding": "base64", "content": base64.b64encode(document.encode()).decode(),
            },
            "/repos/acme/example/git/blobs/notes": URLError("missing"),
            "/repos/acme/example/issues?state=open&per_page=100&sort=created&direction=desc": [
                {"number": 2, "title": "Add Offline Replay"},
                {"number": 3, "title": "Pull request", "pull_request": {}},
            ],
        }

    def discover(self, **options):
        def read(path):
            result = self.responses[path]
            if isinstance(result, Exception):
                raise result
            return result
        with patch("nexus_core.discovery._github_reader", return_value=read):
            return discover_github_project("https://github.com/acme/example.git", **options)

    def test_extracts_only_open_signals_and_combines_sources(self):
        report = self.discover()
        self.assertEqual(report["commit_sha"], "commit")
        self.assertEqual(report["coverage"]["documents_read"], 1)
        self.assertEqual(report["coverage"]["issues_read"], 1)
        self.assertIn("docs/notes.md", report["coverage"]["limitations"][0])
        candidates = report["requirements"]
        self.assertEqual([item["need"] for item in candidates], ["Add offline replay", "Archive raw input"])
        self.assertTrue(all(item["status"] == "NEEDS_REVIEW" for item in candidates))
        self.assertEqual(len(candidates[0]["evidence_refs"]), 2)
        self.assertIn("/blob/commit/README.md#L3", report["evidence"][0]["source"])
        self.assertEqual(len(report["sources"]), 2)

    def test_reports_coverage_limits(self):
        report = self.discover(max_documents=1, max_issues=0)
        self.assertIn("Document limit", report["coverage"]["limitations"][0])
        self.assertEqual(report["coverage"]["issues_read"], 0)

    def test_rejects_non_github_urls(self):
        with patch("nexus_core.discovery._github_reader") as reader:
            with self.assertRaises(ValueError):
                discover_github_project("https://example.com/acme/example")
            reader.assert_not_called()
