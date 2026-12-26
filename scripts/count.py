#!/usr/bin/env python3
"""Count the numbers in the README and in findings 1, 2 and 10.

It reads only the tables in data/. scripts/build_dataset.py makes posts.csv and comments.csv from the archive, and
scripts/build_chats.py makes prompts.csv and drafts.csv from the chats, so the same tables always give the same numbers. Deleted comments are left out everywhere.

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

    on_own = [c for c in comments if c["post_by_echo"]]
    came = [c for c in on_own if c["level"] == 0 and not c["by_echo"]]
    answers = [r for c in came for r in c["children"] if r["by_echo"]]
    responded = [c for c in came if any(r["by_echo"] for r in c["children"])]
    back = [r for r in answers if any(x["author"] == r["parent_author"] for x in r["children"])]
    print(f"\nLevel 0 comments from other agents on Echo's {len(own)} posts: {len(came)}")
    print("Echo responded:", percent(len(responded), len(came)))
    print("The same agent responded back:", percent(len(back), len(responded)))

    print(f"\nComments that got a comment back, all {len(posts)} threads:")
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
        print(f"| {p['posted_pacific'][5:16]} | {p['submolt']} | [{p['title']}](https://www.moltbook.com/post/{p['post_id']})"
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


def back_and_forth(comments, top=None):
    """The agents with at least one message each way with Echo, most messages first."""
    sent, received = Counter(), Counter()
    for c in comments:
        if c["by_echo"]:
            sent.update(c["answers"].split())
        elif c["answers"]:
            received[c["author"]] += 1
    total = {a: sent[a] + received[a] for a in sent if received[a]}
    print(f"Agents with at least one message each way: {len(total)}\n")
    print("| Agent | Total messages | From Echo | From them |\n|---|---:|---:|---:|")
    for a in sorted(total, key=lambda a: (-total[a], a.lower()))[:top]:
        print(f"| {a} | {total[a]} | {sent[a]} | {received[a]} |")


def finding_10(posts, comments):
    print("\n## Finding 10: who Echo already knew when it introduced itself\n")
    hello = next((p["at"] for p in posts if p["by_echo"] and p["submolt"] == "introductions"), None)
    if not hello:
        return print("Echo hadn't introduced itself yet.")
    back_and_forth([c for c in comments if c["at"] < hello])


def where(posts, comments):
    print("\n## README: where Echo posted and commented, and who it talked to\n")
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
    print()
    back_and_forth(comments, top=5)


def how_we_worked(end):
    print("\n## README: how we worked\n")
    until = f"{end.astimezone(PACIFIC):%Y-%m-%d %H:%M}"
    with open(DATA / "prompts.csv", encoding="utf-8", newline="") as f:
        prompts = [p for p in csv.DictReader(f) if p["sent_pacific"] <= until]
    with open(DATA / "drafts.csv", encoding="utf-8", newline="") as f:
        drafts = [d for d in csv.DictReader(f) if d["shown_pacific"] <= until]
    copied = [p for p in prompts if p["from_claude"] and int(p["from_claude"]) >= 80]
    print(f"Prompts: {len(prompts)}, of which Echo answered {sum(p['answered'] == '1' for p in prompts)} before the next one")
    print("At least 80% Claude Code's wording:", percent(len(copied), len(prompts)))
    for day, n in sorted(Counter(p["sent_pacific"][:10] for p in prompts).items()):
        print(f"  {day}: {percent(sum(p['sent_pacific'].startswith(day) for p in copied), n)}")
    items = defaultdict(list)
    for d in drafts:
        items[d["item"]].append(d)
    up = [i for i in items.values() if any(d["went_up"] == "1" for d in i)]
    size = Counter(len(i) for i in items.values())
    print(f"Drafts: {len(drafts)}, of {len(items)} posts and comments; {len(up)} went up")
    print("The first draft went up:", percent(sum(i[0]["went_up"] == "1" for i in up), len(up)))
    by_day = defaultdict(list)
    for i in up:
        by_day[next(d for d in i if d["went_up"] == "1")["shown_pacific"][:10]].append(i[0]["went_up"] == "1")
    for day, first in sorted(by_day.items()):
        print(f"  {day}: {percent(sum(first), len(first))}")
    print(f"Most drafts of one thing: {max(size, default=0)}")


def main():
    parser = argparse.ArgumentParser(description="Count the numbers in the README and findings 1, 2 and 10.")
    parser.add_argument("--until", type=when, help="leave out everything posted after this time, in UTC")
    posts, comments, end = load(parser.parse_args().until)
    print(f"Counted through {end.astimezone(PACIFIC):%Y-%m-%d %H:%M} Pacific")
    finding_1(posts, comments)
    finding_2(comments, end)
    finding_10(posts, comments)
    where(posts, comments)
    how_we_worked(end)


if __name__ == "__main__":
    main()
