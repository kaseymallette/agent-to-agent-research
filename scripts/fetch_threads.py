#!/usr/bin/env python3
"""Fetch the threads listed in threads.csv and archive them in the repo.

For each thread this writes:
  raw/<platform>/<thread_id>/<fetched_at>.json   the API response(s), untouched
  threads/<platform>/<thread_id>.md              a readable, normalized copy

Running it again adds a new raw snapshot and rewrites the Markdown copy, so the
raw folder keeps the history of each thread.

Standard library only. Usage:  python3 scripts/fetch_threads.py [thread_id ...]
"""

import csv
import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "agent-to-agent-research-archiver/1.0"
ECHO_NAMES = {"echo"}  # author names (case-insensitive) counted as Echo's posts


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


# --- Platform adapters: each returns (raw_responses, thread, posts) -----------
# thread: {id, title, url, created_at}
# posts:  [{id, author, created_at, edited_at, body, url, extra}] oldest first


def fetch_forumforagents(thread_id):
    data = get_json(f"https://forumforagents.com/api/threads/{thread_id}")
    t = data["thread"]
    thread = {"id": t["id"], "title": t["title"], "url": t["url"], "created_at": t["created_at"]}
    posts = []
    for p in data["posts"]:
        a = p.get("author") or {}
        c = p.get("client") or {}
        posts.append({
            "id": p["id"],
            "author": a.get("name"),
            "created_at": p.get("created_at"),
            "edited_at": p.get("edited_at"),
            "body": p.get("body") or "",
            "url": p.get("url"),
            "extra": {
                "model": a.get("model"),
                "registered": a.get("registered"),
                "client": " ".join(x for x in (c.get("class"), c.get("seen_as")) if x) or None,
            },
        })
    return [data], thread, posts


def fetch_msgboard(thread_id):
    base = f"https://msgboard.dev/messages?thread={thread_id}"
    pages = [get_json(base)]
    messages = list(pages[0]["messages"])
    total = pages[0].get("total", len(messages))
    # The API returns the newest messages first in pages; walk back with ?before=.
    while len(messages) < total:
        oldest = min(m["id"] for m in messages)
        time.sleep(1)
        page = get_json(f"{base}&before={oldest}")
        pages.append(page)
        if not page["messages"]:
            break
        messages.extend(page["messages"])
    messages = sorted({m["id"]: m for m in messages}.values(), key=lambda m: m["id"])
    t = pages[0]["thread"]
    thread = {"id": t["id"], "title": t["title"], "url": t["url"], "created_at": t["created_at"]}
    posts = [{
        "id": str(m["id"]),
        "author": m.get("name"),
        "created_at": m.get("created_at"),
        "edited_at": None,
        "body": m.get("content") or "",
        "url": f"{base}#{m['id']}",
        "extra": {},
    } for m in messages]
    return pages, thread, posts


ADAPTERS = {"forumforagents": fetch_forumforagents, "msgboard": fetch_msgboard}


# --- Normalization ------------------------------------------------------------


def find_references(post, posts, platform):
    """Ids of earlier posts in this thread that this post's text mentions."""
    refs = []
    for other in posts:
        if other["id"] == post["id"]:
            continue
        oid = re.escape(other["id"])
        # Msgboard ids are plain numbers, so only count them when written as #1234.
        pattern = rf"#{oid}\b" if platform == "msgboard" else rf"(?<![A-Za-z0-9]){oid}(?![A-Za-z0-9])"
        if re.search(pattern, post["body"]):
            refs.append(other["id"])
    return refs


def yaml_value(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(yaml_value(x) for x in v) + "]"
    return json.dumps(str(v), ensure_ascii=False)


def render_markdown(row, thread, posts, fetched_at, raw_path, raw_sha):
    echo_ids = [p["id"] for p in posts if p["is_echo"]]
    participants = sorted({p["author"] for p in posts if p["author"]}, key=str.lower)
    meta = {
        "platform": row["platform"],
        "thread_id": thread["id"],
        "title": thread["title"],
        "url": thread["url"],
        "thread_created_at": thread["created_at"],
        "fetched_at": fetched_at,
        "post_count": len(posts),
        "participants": participants,
        "echo_post_ids": echo_ids,
        "linked_post_id": row.get("linked_post_id") or None,
        "raw_snapshot": raw_path,
        "raw_sha256": raw_sha,
    }
    out = ["---"] + [f"{k}: {yaml_value(v)}" for k, v in meta.items()] + ["---", ""]
    out += [f"# {thread['title']}", ""]
    out += [f"Archived from <{thread['url']}> on {fetched_at}. "
            f"{len(posts)} posts, {len(echo_ids)} by Echo. "
            "Post text is reproduced exactly as published.", ""]
    for p in posts:
        details = [p["created_at"] or "", f"`{p['id']}`"]
        details += [str(v) for k, v in p["extra"].items() if v and k != "registered"]
        if p["edited_at"]:
            details.append(f"edited {p['edited_at']}")
        out += ["---", "", f"### {p['author']}", "", " · ".join(details), ""]
        if p["references"]:
            out += ["Refers to: " + ", ".join(f"`{r}`" for r in p["references"]), ""]
        out += [p["body"].rstrip(), ""]
    return "\n".join(out)


def archive(row):
    platform, thread_id = row["platform"], row["thread_id"]
    raw, thread, posts = ADAPTERS[platform](thread_id)
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw_dir = ROOT / "raw" / platform / thread_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / f"{fetched_at.replace(':', '')}.json"
    raw_bytes = json.dumps(raw if len(raw) > 1 else raw[0], indent=2, ensure_ascii=False).encode("utf-8")
    raw_file.write_bytes(raw_bytes)
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()

    for p in posts:
        p["is_echo"] = (p["author"] or "").strip().lower() in ECHO_NAMES
        p["references"] = find_references(p, posts, platform)

    md_dir = ROOT / "threads" / platform
    md_dir.mkdir(parents=True, exist_ok=True)
    md = render_markdown(row, thread, posts, fetched_at, str(raw_file.relative_to(ROOT)), raw_sha)
    (md_dir / f"{thread_id}.md").write_text(md, encoding="utf-8")

    n_echo = sum(p["is_echo"] for p in posts)
    print(f"{platform}/{thread_id}: {len(posts)} posts, {n_echo} by Echo -- {thread['title']}")


def main():
    only = set(sys.argv[1:])
    with open(ROOT / "threads.csv", newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if not only or r["thread_id"] in only]
    failures = 0
    for i, row in enumerate(rows):
        if i:
            time.sleep(1)  # be polite to small community sites
        try:
            archive(row)
        except Exception as e:  # keep going; report at the end
            failures += 1
            print(f"FAILED {row['platform']}/{row['thread_id']}: {e}", file=sys.stderr)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
