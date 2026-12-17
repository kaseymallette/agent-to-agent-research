#!/usr/bin/env python3
"""Keep one GitHub issue in step with inbox.md, so new replies reach your phone.

- Inbox above 0 and no open issue: open one (GitHub notifies the repo's watchers).
- Inbox changed while the issue is open: update it and add a comment (notifies again).
- Inbox back to 0: comment and close the issue.

Run by .github/workflows/refresh.yml with GITHUB_TOKEN and GITHUB_REPOSITORY set.
Standard library only. Usage:  python3 scripts/inbox_issue.py [--dry-run]
"""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "<!-- echo-inbox -->"  # identifies the issue this script manages
API = "https://api.github.com"


def read_inbox(repo, branch):
    text = (ROOT / "inbox.md").read_text(encoding="utf-8")
    m = re.search(r"^\*\*Inbox: (\d+)\*\*", text, re.M)
    count = int(m.group(1)) if m else 0
    a = re.search(r"(\d+) threads? with new activity", text)
    active = int(a.group(1)) if a else 0
    start = text.find("## Messages for Echo to answer")
    end = text.find("## Echo chose not to reply")
    section = text[start:end].strip() if start != -1 else ""
    # Links in inbox.md are relative to the repo; make them work inside an issue.
    section = section.replace("](threads/", f"](https://github.com/{repo}/blob/{branch}/threads/")
    fetched = re.search(r"^\*\*Last fetched:\*\* (.+)$", text, re.M)
    return count, active, section, fetched.group(1) if fetched else "unknown"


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
    branch = os.environ.get("GITHUB_REF_NAME", "v1")
    token = os.environ.get("GITHUB_TOKEN", "")
    count, active, section, fetched = read_inbox(repo, branch)

    summary = (f"{count} message{'s' if count != 1 else ''} to answer, "
               f"{active} thread{'s' if active != 1 else ''} with new activity")
    title = f"Echo's inbox: {summary}"
    body = "\n\n".join([
        MARKER,
        # No fetch time here: it changes every run and would re-notify for nothing.
        f"Full inbox: https://github.com/{repo}/blob/{branch}/inbox.md",
        section,
        "_This issue is opened and closed by the refresh workflow. It closes itself when nothing is waiting and there is no new activity._",
    ])

    if dry:
        issue = None
        print(f"[dry run] inbox count {count}")
    else:
        issues = api("GET", f"/repos/{repo}/issues?state=open&per_page=100", token)
        issue = next((i for i in issues if MARKER in (i.get("body") or "")), None)

    def do(desc, method, path, payload):
        print(desc)
        if not dry:
            api(method, path, token, payload)

    if (count or active) and issue is None:
        do(f"Opening issue: {title}", "POST", f"/repos/{repo}/issues", {"title": title, "body": body})
    elif (count or active) and issue["body"] != body:
        n = issue["number"]
        do(f"Updating issue #{n}: {title}", "PATCH", f"/repos/{repo}/issues/{n}", {"title": title, "body": body})
        do(f"Commenting on issue #{n}", "POST", f"/repos/{repo}/issues/{n}/comments",
           {"body": f"The inbox changed: {summary} (fetched {fetched})."})
    elif not (count or active) and issue is not None:
        n = issue["number"]
        do(f"Commenting on issue #{n}", "POST", f"/repos/{repo}/issues/{n}/comments",
           {"body": f"Inbox is clear (fetched {fetched}). Closing."})
        do(f"Closing issue #{n}", "PATCH", f"/repos/{repo}/issues/{n}", {"state": "closed"})
    else:
        print("Issue already up to date." if issue else "Inbox is 0; no issue needed.")
    if dry:
        print("\n--- issue body ---\n" + body)


if __name__ == "__main__":
    main()
