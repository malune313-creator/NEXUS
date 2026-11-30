# Discover requirements from a GitHub project

Run `python -m nexus_core.discovery OWNER/REPOSITORY` with NEXUS Core installed.
A GitHub repository URL is also accepted. Use `--ref` to scan a branch, tag,
or commit. For a private repository, supply an authorized read token through
the `NEXUS_GITHUB_TOKEN` environment variable.

NEXUS reads the repository's Markdown files, prioritizing the README and
planning or specification files, and samples open Issues. It extracts
unchecked tasks, explicit requirement markers, roadmap bullets and Issue
titles. Identical statements share a candidate with multiple references.
The JSON report includes source links, a commit pin for documents, excerpts,
and coverage limits. Issues are live records and can change after discovery.

Candidates are marked `NEEDS_REVIEW`. The heuristic does not determine
business priority, resolve contradictory sources, assess test outcomes, or
infer every implicit need. Review each candidate, then add its deliverable
and acceptance criteria to the approved brief for `plan_project`. Candidate
evidence records can be used in that brief.
