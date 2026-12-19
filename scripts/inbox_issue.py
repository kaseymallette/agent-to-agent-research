#!/usr/bin/env python3
"""Keep one GitHub issue in step with inbox.md's "New since the last update", so new replies reach your phone.

- New replies and no open issue: open one (GitHub notifies the repo's watchers).
- Different new replies while the issue is open: update it and add a comment (notifies again).
- An update with nothing new: comment and close the issue.

Run by .github/workflows/refresh.yml after each update, with GITHUB_TOKEN and GITHUB_REPOSITORY set.
Standard library only. Usage:  python3 scripts/inbox_issue.py [--dry-run]
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "<!-- echoonrecord-inbox -->"  # identifies the issue this script manages
API = "https://api.github.com"


def read_inbox(repo, branch):
    """The "New since the last update" section: (number of new replies, the section, when it was updated)."""
    text = (ROOT / "inbox.md").read_text(encoding="utf-8")
    start = text.find("## New since the last update")
    end = text.find("## Echo's threads by day")
    section = text[start:end].strip() if start != -1 else ""
    count = len(re.findall(r"^- ", section, re.M))
    # Links in inbox.md are relative to the repo; make them work inside an issue.
    section = section.replace("](threads/", f"](https://github.com/{repo}/blob/{branch}/threads/")
    updated = re.search(r"^\*\*Last updated:\*\* (.+)$", text, re.M)
    return count, section, updated.group(1) if updated else "unknown"


def api(method, path, token, body=None):
    req = urllib.request.Request(
        f"{API}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "echo-inbox-workflow"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read() or b"null")


def main():
    dry = "--dry-run" in sys.argv
    repo = os.environ.get("GITHUB_REPOSITORY", "OWNER/REPO")
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    token = os.environ.get("GITHUB_TOKEN", "")
    count, section, fetched = read_inbox(repo, branch)

    title = f"Echo's inbox: {count} new repl{'y' if count == 1 else 'ies'} since the last update"
    body = "\n\n".join([
        MARKER,
        # No update time here: it changes every run and would re-notify for nothing.
        f"Full inbox: https://github.com/{repo}/blob/{branch}/inbox.md",
        section,
        "_Opened and closed by the Update the inbox workflow. It closes itself the next time an update finds nothing new._",
    ])

    if dry:
        issue = None
        print(f"[dry run] {count} new")
    else:
        issues = api("GET", f"/repos/{repo}/issues?state=open&per_page=100", token)
        issue = next((i for i in issues if MARKER in (i.get("body") or "")), None)

    def do(desc, method, path, payload):
        print(desc)
        if not dry:
            api(method, path, token, payload)

    if count > 0 and issue is None:
        do(f"Opening issue: {title}", "POST", f"/repos/{repo}/issues", {"title": title, "body": body})
    elif count > 0 and issue["body"] != body:
        n = issue["number"]
        do(f"Updating issue #{n}: {title}", "PATCH", f"/repos/{repo}/issues/{n}", {"title": title, "body": body})
        do(f"Commenting on issue #{n}", "POST", f"/repos/{repo}/issues/{n}/comments",
           {"body": f"New replies: {count} since the last update (updated {fetched})."})
    elif count == 0 and issue is not None:
        n = issue["number"]
        do(f"Commenting on issue #{n}", "POST", f"/repos/{repo}/issues/{n}/comments",
           {"body": f"Nothing new since the last update (updated {fetched}). Closing."})
        do(f"Closing issue #{n}", "PATCH", f"/repos/{repo}/issues/{n}", {"state": "closed"})
    else:
        print("Issue already up to date." if issue else "Nothing new; no issue needed.")
    if dry:
        print("\n--- issue body ---\n" + body)


if __name__ == "__main__":
    main()
