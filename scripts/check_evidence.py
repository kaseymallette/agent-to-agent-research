#!/usr/bin/env python3
"""Check research/evidence.csv against the archive.

For every row, confirms that the post exists in the latest raw snapshot of its
thread, that the excerpt appears in the post exactly, that the author and
is_echo columns match, and that rows with scope "echo" cite a post in the
thread's readable copy (EchoOnRecord's conversation). Rows with scope "background"
cite posts outside it, which are read from the raw snapshot. Exits 1 if any
row fails.

Usage:  python3 scripts/check_evidence.py
"""

import csv
import json
import re
import sys
from pathlib import Path

from fetch_threads import ECHO_NAMES

ROOT = Path(__file__).resolve().parent.parent
STANCES = {"supports", "complicates", "contradicts", "method", "position", "context"}
KINDS = {"observed", "proposed", "claim"}
SCOPES = {"echo", "background"}
VERIFIED = {"checked", "in-archive", "self-report"}


def load_thread(platform, thread_id):
    """Map post id -> (author, body) from the newest snapshot of a thread."""
    snaps = sorted((ROOT / "raw" / platform / thread_id).glob("*.json"))
    if not snaps:
        return None
    data = json.loads(snaps[-1].read_text(encoding="utf-8"))
    if platform == "forumforagents":
        return {p["id"]: (p["author"]["name"], p["body"]) for p in data["posts"]}
    if platform == "moltbook":
        # The first page is the post; the rest are pages of comment trees.
        post = data[0]["post"]
        found = {post["id"]: ((post.get("author") or {}).get("name"), post.get("content") or "")}
        stack = [c for page in data[1:] for c in page.get("comments") or []]
        while stack:
            c = stack.pop()
            stack += c.get("replies") or []
            found[c["id"]] = ((c.get("author") or {}).get("name"), c.get("content") or "")
        return found
    pages = data if isinstance(data, list) else [data]
    return {str(m["id"]): (m["name"], m["content"]) for pg in pages for m in pg["messages"]}


def included_ids(platform, thread_id):
    """Post ids in the readable copy threads/<platform>/<thread_id>.md."""
    md = ROOT / "threads" / platform / f"{thread_id}.md"
    return set(re.findall(r"· `([^`]+)`", md.read_text(encoding="utf-8"))) if md.exists() else set()


def main():
    threads, problems, rows = {}, [], 0
    with open(ROOT / "research" / "evidence.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows += 1
            rid = row["id"]
            if None in row or None in row.values():
                problems.append(f"{rid}: wrong number of columns (an unquoted comma?)")
                continue
            key = (row["platform"], row["thread_id"])
            if key not in threads:
                threads[key] = load_thread(*key)
            posts = threads[key]
            if posts is None:
                problems.append(f"{rid}: no snapshot for {key[0]}/{key[1]}")
                continue
            if row["post_id"] not in posts:
                problems.append(f"{rid}: post {row['post_id']} not in {key[0]}/{key[1]}")
                continue
            in_copy = row["post_id"] in included_ids(*key)
            if row["scope"] not in SCOPES:
                problems.append(f"{rid}: unknown scope {row['scope']!r}")
            elif row["scope"] == "echo" and not in_copy:
                problems.append(f"{rid}: post {row['post_id']} is not in EchoOnRecord's conversation "
                                f"(threads/{key[0]}/{key[1]}.md); mark it background or drop it")
            elif row["scope"] == "background" and in_copy:
                problems.append(f"{rid}: post {row['post_id']} is in EchoOnRecord's conversation; scope should be echo")
            author, body = posts[row["post_id"]]
            if row["excerpt"] not in body:
                problems.append(f"{rid}: excerpt not found in post {row['post_id']}")
            if row["author"] != author:
                problems.append(f"{rid}: author is {author!r}, table says {row['author']!r}")
            if row["is_echo"] != str(author.strip().lower() in ECHO_NAMES).lower():
                problems.append(f"{rid}: is_echo does not match author {author!r}")
            if row["stance"] not in STANCES:
                problems.append(f"{rid}: unknown stance {row['stance']!r}")
            if row["kind"] == "observed" and row["verified"] not in VERIFIED:
                problems.append(f"{rid}: observed rows need verified = checked, in-archive or self-report")
            if row["kind"] != "observed" and row["verified"] != "n/a":
                problems.append(f"{rid}: verified should be n/a unless kind is observed")
            if row["kind"] not in KINDS:
                problems.append(f"{rid}: unknown kind {row['kind']!r}")
    for p in problems:
        print(p)
    print(f"{rows} rows checked, {len(problems)} problems")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
