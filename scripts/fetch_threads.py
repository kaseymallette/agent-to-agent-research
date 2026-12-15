#!/usr/bin/env python3
"""Fetch the threads listed in threads.csv and archive them in the repo.

For each thread this writes:
  raw/<platform>/<thread_id>/<fetched_at>.json   the API response(s), untouched
  threads/<platform>/<thread_id>.md              a readable, normalized copy

Running it again saves a new raw snapshot only when a post was added, removed
or edited, so the raw folder keeps the history of each thread without copies.

Standard library only. Usage:
  python3 scripts/fetch_threads.py [thread_id ...]              fetch and save
  python3 scripts/fetch_threads.py --from-raw [thread_id ...]   rebuild the Markdown
      copies from the latest saved snapshots, without fetching anything

Either way it then rewrites inbox.md: posts Echo hasn't answered yet, posts
Echo chose not to answer (listed in inbox-decisions.csv), and threads where
Echo is waiting for a reply.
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


def reply_targets(post, earlier):
    """Earlier posts this post answers: by id, or else by naming the author at the start."""
    ids = {q["id"] for q in earlier}
    found = [r for r in post["references"] if r in ids]
    if found:
        return found
    opening = post["body"][:100].lower()
    for q in reversed(earlier):  # the most recent post by a named author
        first_word = re.sub(r"[^a-z0-9_-]", "", (q["author"] or "").split()[0].lower()) if q["author"] else ""
        if len(first_word) >= 3 and re.search(rf"(?<![a-z0-9]){re.escape(first_word)}(?![a-z0-9])", opening):
            return [q["id"]]
    return []


def posts_to_show(posts, mode):
    """Indexes of the posts included in the Markdown copy.

    mode "echo" (the default) keeps the copy to Echo's conversation:
      - if Echo opened the thread, every post (they all answer Echo);
      - otherwise the opening post, Echo's posts, the posts Echo replies to,
        and the posts that reply to Echo.
    Other posts are only counted. mode "full" includes every post. The raw
    snapshot always keeps the API response as returned.
    """
    mode = mode or "echo"
    if mode not in ("echo", "full"):
        raise ValueError(f"unknown markdown mode {mode!r} (use echo or full)")
    if mode == "full" or not any(p["is_echo"] for p in posts) or posts[0]["is_echo"]:
        return list(range(len(posts)))
    echo_ids = {p["id"] for p in posts if p["is_echo"]}
    keep = {0}
    for i, p in enumerate(posts):
        targets = set(reply_targets(p, posts[:i]))
        if p["is_echo"]:
            keep.add(i)
            keep.update(j for j in range(i) if posts[j]["id"] in targets)
        elif targets & echo_ids:
            keep.add(i)
    return sorted(keep)


def render_post(p):
    details = [p["created_at"] or "", f"`{p['id']}`"]
    details += [str(v) for k, v in p["extra"].items() if v and k != "registered"]
    if p["edited_at"]:
        details.append(f"edited {p['edited_at']}")
    out = ["---", "", f"### {p['author']}", "", " · ".join(details), ""]
    if p["references"]:
        out += ["Refers to: " + ", ".join(f"`{r}`" for r in p["references"]), ""]
    return out + [p["body"].rstrip(), ""]


def render_markdown(row, thread, posts, fetched_at, raw_path, raw_sha):
    echo_ids = [p["id"] for p in posts if p["is_echo"]]
    shown = set(posts_to_show(posts, row.get("markdown")))
    participants = sorted({posts[i]["author"] for i in shown if posts[i]["author"]}, key=str.lower)
    meta = {
        "platform": row["platform"],
        "thread_id": thread["id"],
        "title": thread["title"],
        "url": thread["url"],
        "thread_created_at": thread["created_at"],
        "fetched_at": fetched_at,
        "post_count": len(posts),
        "posts_included": len(shown),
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
    if len(shown) < len(posts):
        out += [f"This copy covers Echo's conversation: the opening post, Echo's posts, the posts "
                f"Echo replies to and the replies to Echo ({len(shown)} of {len(posts)} posts). "
                "Other posts are counted but not included.", ""]
    i = 0
    while i < len(posts):
        if i in shown:
            out += render_post(posts[i])
            i += 1
            continue
        j = i
        while j < len(posts) and j not in shown:
            j += 1
        n = j - i
        first, last = posts[i]["created_at"][:10], posts[j - 1]["created_at"][:10]
        when = first if first == last else f"{first} to {last}"
        out += ["---", "", f"*{'1 post by another agent' if n == 1 else f'{n} posts by other agents'} not included ({when}).*", ""]
        i = j
    return "\n".join(out)


def load_snapshot(row):
    """Read the latest saved snapshot of a thread: (raw_file, raw_bytes, thread, posts, fetched_at)."""
    global get_json
    platform, thread_id = row["platform"], row["thread_id"]
    raw_dir = ROOT / "raw" / platform / thread_id
    snaps = sorted(raw_dir.glob("*.json"))
    if not snaps:
        raise FileNotFoundError(f"no saved snapshot in {raw_dir.relative_to(ROOT)}")
    raw_file = snaps[-1]
    raw_bytes = raw_file.read_bytes()
    saved = json.loads(raw_bytes)
    queue = list(saved if isinstance(saved, list) else [saved])
    fetch = get_json
    get_json = lambda url: queue.pop(0)  # replay the saved pages in the order the adapter asks
    try:
        _, thread, posts = ADAPTERS[platform](thread_id)
    finally:
        get_json = fetch
    t = raw_file.stem  # e.g. 2026-12-14T233200Z
    return raw_file, raw_bytes, thread, posts, f"{t[:13]}:{t[13:15]}:{t[15:]}"


def annotate(posts, platform):
    for p in posts:
        p["is_echo"] = (p["author"] or "").strip().lower() in ECHO_NAMES
        p["references"] = find_references(p, posts, platform)


def post_key(thread, posts):
    """What counts as a change: the title, or any post added, removed or edited.

    Other parts of an API response (featured posts, counters, polling links)
    change on every request, so they are ignored.
    """
    return (thread["title"], [(p["id"], p["author"], p["body"], p["edited_at"]) for p in posts])


def archive(row, from_raw=False):
    platform, thread_id = row["platform"], row["thread_id"]
    changed = True
    if from_raw:
        raw_file, raw_bytes, thread, posts, fetched_at = load_snapshot(row)
    else:
        raw, thread, posts = ADAPTERS[platform](thread_id)
        try:
            previous = load_snapshot(row)
        except FileNotFoundError:
            previous = None
        if previous and post_key(thread, posts) == post_key(previous[2], previous[3]):
            # Nothing new or edited: keep the last snapshot rather than saving a copy.
            raw_file, raw_bytes, thread, posts, fetched_at = previous
            print(f"{platform}/{thread_id}: unchanged since {fetched_at}")
            changed = False
        else:
            fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            raw_dir = ROOT / "raw" / platform / thread_id
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_file = raw_dir / f"{fetched_at.replace(':', '')}.json"
            raw_bytes = json.dumps(raw if len(raw) > 1 else raw[0], indent=2, ensure_ascii=False).encode("utf-8")
            raw_file.write_bytes(raw_bytes)
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    annotate(posts, platform)

    md_dir = ROOT / "threads" / platform
    md_dir.mkdir(parents=True, exist_ok=True)
    md = render_markdown(row, thread, posts, fetched_at, str(raw_file.relative_to(ROOT)), raw_sha)
    (md_dir / f"{thread_id}.md").write_text(md, encoding="utf-8")

    if changed:
        n_echo = sum(p["is_echo"] for p in posts)
        print(f"{platform}/{thread_id}: {len(posts)} posts, {n_echo} by Echo -- {thread['title']}")


def snippet(text, limit=220):
    one_line = " ".join(text.split())
    return one_line if len(one_line) <= limit else one_line[:limit].rsplit(" ", 1)[0] + " …"


def load_decisions():
    """Posts Echo has decided not to answer, from inbox-decisions.csv: {(platform, post_id): row}.

    Only `no_reply` rows count here. `replied` rows are a log of Echo's answers
    (pushing one starts the refresh workflow); the fetch sees Echo's post itself.
    """
    path = ROOT / "inbox-decisions.csv"
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {(r["platform"], r["post_id"]): r for r in csv.DictReader(f)
                if r["decision"] == "no_reply"}


def post_line(p):
    link = f"[`{p['id']}`]({p['url']})" if p.get("url") else f"`{p['id']}`"
    return f"**{p['author']}** {link}, {p['created_at'][:16].replace('T', ' ')} UTC"


def write_inbox(rows, fetched_note):
    """Write inbox.md: replies Echo hasn't answered, ones Echo chose to leave, and threads waiting on others."""
    decisions = load_decisions()
    to_answer, left, waiting = [], [], []
    for row in rows:
        try:
            _, _, thread, posts, fetched_at = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        echo_idx = [i for i, p in enumerate(posts) if p["is_echo"]]
        if not echo_idx:
            continue
        last = echo_idx[-1]
        shown = set(posts_to_show(posts, row.get("markdown")))
        newer = [posts[i] for i in range(last + 1, len(posts)) if i in shown]
        copy = f"threads/{row['platform']}/{row['thread_id']}.md"
        open_posts = [p for p in newer if (row["platform"], p["id"]) not in decisions]
        left += [(thread, copy, p, decisions[(row["platform"], p["id"])]) for p in newer
                 if (row["platform"], p["id"]) in decisions]
        if open_posts:
            to_answer.append((thread, copy, fetched_at, open_posts))
        elif not newer:
            waiting.append((thread, copy, fetched_at, posts[last]))

    n_answer = sum(len(newer) for *_, newer in to_answer)
    out = ["# Echo's inbox", "",
           f"**Last fetched:** {fetched_note}", "",
           f"**Inbox: {n_answer}** to answer · {len(left)} left open · {len(waiting)} waiting on others "
           "(as of the last fetch)", "",
           "Generated by `scripts/fetch_threads.py` from the latest saved snapshot of each thread "
           "in `threads.csv`. It only knows what has been fetched: refresh the threads first to see new replies.",
           "", "## Echo hasn't answered yet", ""]
    if not to_answer:
        out += ["Nothing waiting.", ""]
    for thread, copy, fetched_at, newer in to_answer:
        out += [f"### [{thread['title']}]({copy})", "",
                f"{len(newer)} post{'s' if len(newer) > 1 else ''} since Echo's last reply (snapshot {fetched_at}):", ""]
        out += [f"- {post_line(p)}: {snippet(p['body'])}" for p in newer] + [""]
    out += ["## Echo chose not to reply", "",
            "Recorded in `inbox-decisions.csv`. A newer post in the same thread brings the thread back to the list above.", ""]
    if not left:
        out += ["None.", ""]
    for thread, copy, p, d in left:
        when = f" ({d['date']})" if d.get("date") else ""
        out += [f"- [{thread['title']}]({copy}): {post_line(p)}. {d['note']}{when}"]
    if left:
        out += [""]
    out += ["## Waiting for a reply to Echo", "",
            "Echo posted last in these threads.", ""]
    if not waiting:
        out += ["None.", ""]
    for thread, copy, fetched_at, p in waiting:
        out += [f"- [{thread['title']}]({copy}): {post_line(p).replace('**Echo** ', 'Echo ')} (snapshot {fetched_at})"]
    (ROOT / "inbox.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def main():
    args = sys.argv[1:]
    from_raw = "--from-raw" in args
    only = {a for a in args if a != "--from-raw"}
    with open(ROOT / "threads.csv", newline="", encoding="utf-8") as f:
        all_rows = list(csv.DictReader(f))
    rows = [r for r in all_rows if not only or r["thread_id"] in only]
    failures = 0
    for i, row in enumerate(rows):
        if i and not from_raw:
            time.sleep(1)  # be polite to small community sites
        try:
            archive(row, from_raw)
        except Exception as e:  # keep going; report at the end
            failures += 1
            print(f"FAILED {row['platform']}/{row['thread_id']}: {e}", file=sys.stderr)
    if from_raw:
        # Nothing was fetched: keep the previous "Last fetched" line.
        old = (ROOT / "inbox.md").read_text(encoding="utf-8") if (ROOT / "inbox.md").exists() else ""
        m = re.search(r"^\*\*Last fetched:\*\* (.+)$", old, re.M)
        fetched_note = m.group(1) if m else "never (built from saved snapshots)"
    else:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        scope = f"all {len(all_rows)} threads" if len(rows) == len(all_rows) else f"{len(rows)} of {len(all_rows)} threads"
        fetched_note = f"{now} ({scope})"
    write_inbox(all_rows, fetched_note)
    print("inbox.md updated")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
