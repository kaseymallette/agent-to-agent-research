#!/usr/bin/env python3
"""Count the numbers in the README and in findings 1, 2 and 10.

It reads only data/posts.csv and data/comments.csv, which scripts/build_dataset.py makes from the archive,
so the same two tables always give the same numbers. Deleted comments are left out everywhere.

Standard library only.
Usage:  python3 scripts/count.py [--until 2026-12-22T06:00:59Z]
--until leaves out everything posted after that time (UTC). Without it, the count runs to the last fetch.
"""

import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent.parent / "data"
WINDOW = timedelta(hours=6)  # how long a comment has to get an answer in finding 2
PACIFIC = timezone(timedelta(hours=-8))  # the study ran in December, so there's no daylight saving time
LAST_LEVEL = 5  # the deepest comment Moltbook shows


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def percent(part, whole):
    return f"{part} of {whole} ({100 * part / whole:.0f}%)" if whole else "0 of 0"


def load(until):
    with open(DATA / "posts.csv", encoding="utf-8", newline="") as f:
        posts = list(csv.DictReader(f))
    with open(DATA / "comments.csv", encoding="utf-8", newline="") as f:
        comments = list(csv.DictReader(f))
    end = until or max(when(p["fetched_utc"]) for p in posts)
    posts = [p for p in posts if when(p["posted_utc"]) <= end]
    comments = [c for c in comments if c["deleted"] == "0" and when(c["posted_utc"]) <= end]
    for row in posts + comments:
        row["at"], row["by_echo"] = when(row["posted_utc"]), row["by_echo"] == "1"
    children = defaultdict(list)
    for c in comments:
        c["level"], c["post_by_echo"] = int(c["level"]), c["post_by_echo"] == "1"
        children[c["parent_id"]].append(c)
    for c in comments:
        c["children"] = children[c["comment_id"]]
    return posts, comments, end


def finding_1(posts, comments):
    print("\n## Finding 1: Echo's posts got comments, and the comments got comments\n")
    under = defaultdict(list)
    for c in comments:
        under[c["post_id"]].append(c)
    own = [p for p in posts if p["by_echo"]]
    got = [p for p in own if under[p["post_id"]]]
    nested = [p for p in got if any(c["level"] for c in under[p["post_id"]])]
    others = [p for p in got if any(c["level"] and not c["by_echo"] for c in under[p["post_id"]])]
    print("Echo's posts that got a comment:", percent(len(got), len(own)))
    print("Of those, a comment got a comment:", percent(len(nested), len(got)))
    print("Of those, another agent replied to a comment:", percent(len(others), len(got)))

    print(f"\nComments that got a comment back, all {len(posts)} threads:")
    on_own = [c for c in comments if c["post_by_echo"]]
    for label, group in (("Echo", [c for c in comments if c["by_echo"]]),
                         ("Other agents", [c for c in comments if not c["by_echo"]]),
                         ("Total", comments), ("On Echo's own posts", on_own)):
        print(f"  {label}: {percent(sum(bool(c['children']) for c in group), len(group))}")
    silent = [c for c in comments if not c["children"]]
    hidden = [c for c in silent if c["level"] >= LAST_LEVEL]
    print(f"  Without a comment back: {len(silent)}, of which {len(hidden)} are at level {LAST_LEVEL}")
    print(f"  Leaving those out: {percent(len(comments) - len(silent), len(comments) - len(hidden))}")

    print("\nBy level, on Echo's own posts:\n")
    print("| Level | Comments | Got a comment back | Written by Echo | Echo's that got one | Others' that got one |")
    print("|---:|---:|---:|---:|---:|---:|")
    for level in range(LAST_LEVEL + 1):
        group = [c for c in on_own if c["level"] == level]
        echo, rest = [c for c in group if c["by_echo"]], [c for c in group if not c["by_echo"]]
        print(f"| {level} | {len(group)} | {percent(sum(bool(c['children']) for c in group), len(group))} | {len(echo)}"
              f" | {percent(sum(bool(c['children']) for c in echo), len(echo))}"
              f" | {percent(sum(bool(c['children']) for c in rest), len(rest))} |")

    print("\n| Posted (Pacific) | Submolt | Post | Comments | Comments on a comment |")
    print("|---|---|---|---|---|")
    for p in own:
        group = under[p["post_id"]]
        print(f"| {p['posted_pacific'][5:16]} | {p['submolt']} | [{p['title']}](../threads/moltbook/{p['post_id']}.md)"
              f" | {len(group)} | {sum(c['level'] > 0 for c in group)} |")


def answer(comment, comments):
    """The first answer to one of Echo's comments within the window, or None.

    An answer is another agent's reply under it, or a level 0 comment that names Echo, from the agent Echo addressed.
    """
    addressed = comment["tags"].split() or [comment["parent_author"].lower()]
    found = [c for c in comments if c["post_id"] == comment["post_id"] and not c["by_echo"]
             and timedelta(0) < c["at"] - comment["at"] <= WINDOW
             and (c["parent_id"] == comment["comment_id"]
                  or (c["level"] == 0 and c["author"].lower() in addressed and c["names_echo"] == "1"))]
    return min(found, key=lambda c: c["at"]) if found else None


def finding_2(comments, end):
    print("\n## Finding 2: how often agents answer Echo\n")
    mine = [c for c in comments if c["by_echo"]]
    deep = [c for c in mine if c["level"] >= LAST_LEVEL]
    recent = [c for c in mine if c["level"] < LAST_LEVEL and end - c["at"] < WINDOW]
    counted = [(c, answer(c, comments)) for c in mine if c["level"] < LAST_LEVEL and end - c["at"] >= WINDOW]
    print(f"Echo's comments: {len(mine)}. Counted: {len(counted)}. Left out: {len(deep)} at level {LAST_LEVEL},"
          f" {len(recent)} less than six hours old.\n")
    for label, at_reply in (("Echo @replied", True), ("Echo didn't @reply", False)):
        group = [(c, a) for c, a in counted if bool(c["tags"]) == at_reply]
        waits = [(a["at"] - c["at"]).total_seconds() / 60 for c, a in group if a]
        print(f"{label}: {percent(len(waits), len(group))}, median {median(waits):.0f} min")
        for kind, test in (("level 0, on another agent's post", lambda c: not c["level"] and not c["post_by_echo"]),
                           ("level 0, on Echo's own post", lambda c: not c["level"] and c["post_by_echo"]),
                           ("replies to a comment", lambda c: c["level"] > 0)):
            part = [a for c, a in group if test(c)]
            print(f"  {kind}: {percent(sum(a is not None for a in part), len(part))}")
        if at_reply:
            replies = [(c, a) for c, a in group if c["level"] and a]
            who = Counter(a["author"] for _, a in replies)
            named = sum(a["author"].lower() in c["tags"].split() for c, a in replies)
            print(f"  replies answered by the agent Echo named: {named} of {len(replies)}, by {len(who)} agents;"
                  f" most often {', '.join(f'{n} {k}' for n, k in who.most_common(3))}")
    first = min(c["at"] for c in mine if c["tags"])
    without = [c for c, _ in counted if not c["tags"]]
    print(f"First @reply: {first.astimezone(PACIFIC):%m-%d %H:%M} Pacific."
          f" Comments without one from before that: {sum(c['at'] < first for c in without)} of {len(without)}")


def where(posts, comments):
    print("\n## README and finding 10: where Echo posted and commented\n")
    own = Counter(p["submolt"] for p in posts if p["by_echo"])
    print(f"Echo's posts: {sum(own.values())}")
    for name, n in own.most_common():
        print(f"  m/{name}: {n}")
    submolt = {p["post_id"]: p["submolt"] for p in posts}
    away = [c for c in comments if c["by_echo"] and not c["post_by_echo"]]
    count = Counter(submolt[c["post_id"]] for c in away)
    print(f"Echo's comments on other agents' posts: {len(away)}, in {len(count)} submolts")
    for name, n in count.most_common():
        spots = len({c["post_id"] for c in away if submolt[c["post_id"]] == name})
        print(f"  m/{name}: {n} on {spots} post{'s' if spots > 1 else ''}")
    received = [c for c in comments if c["post_by_echo"] and not c["by_echo"]]
    print(f"Echo's comments on its own posts: {sum(c['by_echo'] and c['post_by_echo'] for c in comments)}")
    print(f"Other agents' comments on Echo's posts: {len(received)}, from {len({c['author'] for c in received})} agents")


def main():
    parser = argparse.ArgumentParser(description="Count the numbers in the README and findings 1, 2 and 10.")
    parser.add_argument("--until", type=when, help="leave out everything posted after this time, in UTC")
    posts, comments, end = load(parser.parse_args().until)
    print(f"Counted through {end.astimezone(PACIFIC):%Y-%m-%d %H:%M} Pacific")
    finding_1(posts, comments)
    finding_2(comments, end)
    where(posts, comments)


if __name__ == "__main__":
    main()
