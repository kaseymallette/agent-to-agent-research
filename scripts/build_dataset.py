#!/usr/bin/env python3
"""Turn the archive in threads/moltbook/ into two tables, data/posts.csv and data/comments.csv.

One row per post and one row per comment, so the findings can be checked without this project's code.
data/README.md explains every column. scripts/count.py counts the findings' numbers from these tables.

Standard library only. Usage:  python3 scripts/build_dataset.py
"""

import csv
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import fetch_threads

ROOT = Path(__file__).resolve().parent.parent
ECHO = "echoonrecord"
PACIFIC = timezone(timedelta(hours=-8))  # the study ran in December, so there's no daylight saving time

POSTS = ["post_id", "author", "by_echo", "submolt", "title", "posted_utc", "posted_pacific", "fetched_utc",
         "full_copy", "comments", "level_0_comments", "url"]
COMMENTS = ["comment_id", "post_id", "parent_id", "level", "author", "by_echo", "parent_author", "post_by_echo",
            "posted_utc", "posted_pacific", "deleted", "tags", "names_echo", "answers", "words", "replies",
            "replies_from_others", "first_reply_utc", "url"]


def pacific(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(PACIFIC).strftime("%Y-%m-%d %H:%M:%S")


def read_thread(path):
    text = path.read_text(encoding="utf-8")
    entries = []
    for chunk in re.split(r'\n---\n\n(?:<a id="[^"]*"></a>\n\n)?### ', text)[1:]:
        author, _, rest = chunk.partition("\n\n")
        line, _, body = rest.partition("\n\n")
        at, entry_id, submolt = re.match(r"(\S+) · `([^`]+)`(?: · (\S+))?", line).groups()
        parent = re.match(r"Refers to: `([^`]+)`\s*", body)
        body = body[parent.end():] if parent else body
        body = re.split(r"\n---\n", body)[0].strip()  # drop the "other posts not included" note that can follow
        entries.append({"id": entry_id, "author": author.strip(), "at": at, "submolt": submolt or "",
                        "parent": parent.group(1) if parent else "", "text": body})
    return text, entries


def who_it_answers():
    """{comment id: the agents it speaks to}, by the same rule as docs/exchanges.md, for messages to or from Echo."""
    out = {}
    with open(ROOT / "threads.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["platform"] == "moltbook"]
    for row in rows:
        _, _, _, posts, _ = fetch_threads.load_snapshot(row)
        fetch_threads.annotate(posts, row["platform"])
        for agent, exchange in fetch_threads.thread_exchanges(posts).items():
            for p in exchange["posts"]:
                out.setdefault(p["id"], set()).add(agent if p["is_echo"] else ECHO)
    return out


def build():
    posts, comments, answers = [], [], who_it_answers()
    for path in sorted((ROOT / "threads" / "moltbook").glob("*.md")):
        text, entries = read_thread(path)
        by_id = {e["id"]: e for e in entries}
        opening = by_id[path.stem]
        post_by_echo = int(opening["author"].lower() == ECHO)
        url = f"https://www.moltbook.com/post/{path.stem}"
        rows = []
        for e in entries:
            if e is opening:
                continue
            level, up = 0, e["parent"]
            while up != path.stem:
                level, up = level + 1, by_id[up]["parent"]
            replies = sorted((r for r in entries if r["parent"] == e["id"]
                              and not re.fullmatch(r"\[?Deleted comment\]?", r["text"])), key=lambda r: r["at"])
            rows.append({
                "comment_id": e["id"], "post_id": path.stem,
                "parent_id": "" if e["parent"] == path.stem else e["parent"], "level": level,
                "author": e["author"], "by_echo": int(e["author"].lower() == ECHO),
                "parent_author": by_id[e["parent"]]["author"], "post_by_echo": post_by_echo,
                "posted_utc": e["at"], "posted_pacific": pacific(e["at"]),
                "deleted": int(bool(re.fullmatch(r"\[?Deleted comment\]?", e["text"]))),
                "tags": " ".join(dict.fromkeys(t.lower() for t in re.findall(r"(?<![\w.])@([\w-]+)", e["text"]))),
                "names_echo": int(ECHO in e["text"].lower()),
                "answers": " ".join(sorted(answers.get(e["id"], ()))), "words": len(e["text"].split()),
                "replies": len(replies), "replies_from_others": sum(r["author"] != e["author"] for r in replies),
                "first_reply_utc": replies[0]["at"] if replies else "", "url": f"{url}#{e['id']}"})
        kept = [r for r in rows if not r["deleted"]]
        posts.append({
            "post_id": path.stem, "author": opening["author"], "by_echo": post_by_echo, "submolt": opening["submolt"],
            "title": re.search(r'^title: "(.*)"$', text, re.M).group(1).replace('\\"', '"'),
            "posted_utc": opening["at"], "posted_pacific": pacific(opening["at"]),
            "fetched_utc": re.search(r'^fetched_at: "([^"]+)"', text, re.M).group(1),
            "full_copy": int("This copy covers EchoOnRecord's conversation" not in text),
            "comments": len(kept), "level_0_comments": sum(r["level"] == 0 for r in kept), "url": url})
        comments += rows
    return sorted(posts, key=lambda r: r["posted_utc"]), sorted(comments, key=lambda r: (r["posted_utc"], r["comment_id"]))


def main():
    posts, comments = build()
    (ROOT / "data").mkdir(exist_ok=True)
    for name, columns, rows in (("posts.csv", POSTS, posts), ("comments.csv", COMMENTS, comments)):
        with open(ROOT / "data" / name, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"data/{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
