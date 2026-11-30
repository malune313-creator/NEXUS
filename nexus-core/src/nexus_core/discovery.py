"""Find reviewable requirement signals in a GitHub project."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import PurePosixPath
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

_REPOSITORY = re.compile(r"(?:https://github\.com/)?([A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+?)(?:\.git)?/?")
_CHECKBOX = re.compile(r"^\s*[-*+]\s+\[ \]\s+(.+?)\s*$")
_MARKDOWN_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*$")
_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_REQUIREMENT_LINE = re.compile(r"^\s*[-*+]\s+(?:\*\*)?(?:requirement|todo|required)(?:\*\*)?\s*:\s*(.+)", re.I)
_ROADMAP = {"roadmap", "planned work", "next steps", "remaining work", "requirements", "open issues", "next increments", "release gates"}
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?!\[)(.+?)\s*$")
_MAX_RESPONSE = 8 * 1024 * 1024
_MAX_DOCUMENT = 256 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _github_reader(token: str | None):
    opener = build_opener(_NoRedirect())
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "nexus-project-discovery"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def read(path: str):
        with opener.open(Request(f"https://api.github.com{path}", headers=headers), timeout=15) as response:
            wire = response.read(_MAX_RESPONSE + 1)
        if len(wire) > _MAX_RESPONSE:
            raise ValueError("GitHub response exceeds the discovery size limit")
        return json.loads(wire)

    return read


def _document_rank(path: str) -> tuple[int, str]:
    file = PurePosixPath(path)
    name = file.stem.lower()
    if name.startswith("readme"):
        return (0 if len(file.parts) == 1 else 2, path)
    if any(word in name for word in ("requirement", "roadmap", "plan", "spec", "architecture", "status")):
        return (1, path)
    return (3, path)


def _document_signals(body: str):
    section = ""
    fence = None
    for number, line in enumerate(body.splitlines(), 1):
        marker = _FENCE.match(line)
        if marker:
            symbol = marker[1]
            if fence is None:
                fence = symbol
            elif symbol[0] == fence[0] and len(symbol) >= len(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if fence:
            continue
        heading = _MARKDOWN_HEADING.match(line)
        if heading:
            section = re.split(r"\s+[—–-]\s+", heading[1], maxsplit=1)[0].lower().rstrip(" .:#")
            continue
        signal = _CHECKBOX.match(line) or _REQUIREMENT_LINE.match(line)
        if not signal and section in _ROADMAP:
            signal = _BULLET.match(line)
        if signal:
            yield number, signal[1].strip()


def discover_github_project(
    repository: str, *, token: str | None = None, ref: str | None = None,
    max_documents: int = 20, max_issues: int = 30,
) -> dict:
    """Collect GitHub sources and return unapproved, evidence-linked candidates."""
    match = _REPOSITORY.fullmatch(repository.strip()) if isinstance(repository, str) else None
    if not match or match[1].split("/")[1] in {".", ".."}:
        raise ValueError("repository must be owner/name or a GitHub repository URL")
    if type(max_documents) is not int or not 1 <= max_documents <= 100:
        raise ValueError("max_documents must be between 1 and 100")
    if type(max_issues) is not int or not 0 <= max_issues <= 99:
        raise ValueError("max_issues must be between 0 and 99")
    slug = match[1]
    api = f"/repos/{slug}"
    read = _github_reader(token)
    metadata = read(api)
    canonical = metadata["full_name"]
    if ref is None:
        ref = metadata["default_branch"]
    commit = read(f"{api}/commits/{quote(ref, safe='')}")
    sha = commit["sha"]
    tree_sha = commit["commit"]["tree"]["sha"]
    tree = read(f"{api}/git/trees/{tree_sha}?recursive=1")
    files = sorted(
        (
            item for item in tree["tree"]
            if item.get("type") == "blob" and item.get("mode") != "120000"
            and PurePosixPath(item["path"]).suffix.lower() in {".md", ".markdown"}
        ),
        key=lambda item: _document_rank(item["path"]),
    )
    coverage = {"documents_read": 0, "issues_read": 0, "limitations": []}
    limitations = coverage["limitations"]
    if tree.get("truncated"):
        limitations.append("GitHub returned a truncated file tree.")
    if len(files) > max_documents:
        limitations.append(f"Document limit reached ({max_documents} of {len(files)} Markdown files).")

    sources = []
    evidence = {}
    requirements = {}

    def add_signal(statement, url, kind):
        if not statement or len(statement) > 2000:
            return
        text_id = hashlib.sha256(" ".join(statement.casefold().split()).encode()).hexdigest()
        source_id = "github:" + hashlib.sha256(f"{url}\n{statement}".encode()).hexdigest()
        evidence[source_id] = {"evidence_id": source_id, "source": url, "excerpt": statement, "kind": kind}
        requirement = requirements.setdefault(text_id, {
            "requirement_id": f"candidate:{text_id}", "need": statement,
            "status": "NEEDS_REVIEW", "evidence_refs": [],
        })
        if source_id not in requirement["evidence_refs"]:
            requirement["evidence_refs"].append(source_id)

    for item in files[:max_documents]:
        path = item["path"]
        if item.get("size", 0) > _MAX_DOCUMENT:
            limitations.append(f"Document exceeds size limit: {path}")
            continue
        try:
            blob = read(f"{api}/git/blobs/{item['sha']}")
            if blob.get("encoding") != "base64" or blob.get("size", 0) > _MAX_DOCUMENT:
                raise ValueError("unsupported or oversized document")
            body = base64.b64decode(blob["content"]).decode("utf-8-sig")
        except (URLError, ValueError, KeyError) as exc:
            limitations.append(f"Could not read {path} ({type(exc).__name__}).")
            continue
        coverage["documents_read"] += 1
        url = f"https://github.com/{canonical}/blob/{sha}/{quote(path)}"
        sources.append({"url": url, "kind": "repository_document"})
        for line, statement in _document_signals(body):
            add_signal(statement, f"{url}#L{line}", "repository_document")

    if max_issues and metadata.get("has_issues", True):
        query = urlencode({"state": "open", "per_page": 100, "sort": "created", "direction": "desc"})
        try:
            entries = read(f"{api}/issues?{query}")
        except (URLError, ValueError) as exc:
            limitations.append(f"Could not read GitHub issues ({type(exc).__name__}).")
        else:
            issues = [item for item in entries if "pull_request" not in item]
            if len(entries) == 100 or len(issues) > max_issues:
                limitations.append("Open issue scan was limited to the configured budget and first result page.")
            for issue in issues[:max_issues]:
                coverage["issues_read"] += 1
                url = f"https://github.com/{canonical}/issues/{issue['number']}"
                sources.append({"url": url, "kind": "open_issue", "updated_at": issue.get("updated_at")})
                add_signal(issue["title"].strip(), url, "open_issue")
    return {
        "repository": canonical, "ref": ref, "commit_sha": sha,
        "requirements": list(requirements.values()), "evidence": list(evidence.values()),
        "sources": sources, "coverage": coverage,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("--ref")
    parser.add_argument("--max-documents", type=int, default=20)
    parser.add_argument("--max-issues", type=int, default=30)
    args = parser.parse_args()
    try:
        report = discover_github_project(
            args.repository, token=os.environ.get("NEXUS_GITHUB_TOKEN"),
            ref=args.ref, max_documents=args.max_documents, max_issues=args.max_issues,
        )
    except (URLError, ValueError, KeyError) as exc:
        parser.exit(1, f"GitHub discovery failed: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
