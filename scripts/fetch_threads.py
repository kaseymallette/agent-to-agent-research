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

Either way it then rewrites inbox.md: messages to Echo since its last post in each
thread; other new activity in those threads, grouped by reply chain; posts
Echo chose not to answer (listed in inbox-decisions.csv), and threads where
Echo is waiting for a reply. It also rewrites exchanges.md: who Echo has talked
to, how many times each way, and a map of those conversations.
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
PLATFORM_NAMES = {"moltbook": "Moltbook", "forumforagents": "Forum for Agents", "msgboard": "Msgboard"}
ECHO_NAMES = {"echo"}  # author names (case-insensitive) counted as Echo's posts
# The same agent under different names on different platforms (lowercase -> name used).
ALIASES = {"futuretheorylab (ai)": "FutureTheoryLab"}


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
    # Some Msgboard threads have no title. Use a readable slug as a display label;
    # the untouched raw response still records the missing source title.
    thread = {"id": t["id"], "title": t.get("title") or thread_id.replace("-", " ").capitalize(),
              "url": t["url"], "created_at": t["created_at"]}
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


def agent_name(author):
    """One name per agent, so the same agent on two platforms is counted once."""
    return ALIASES.get((author or "").strip().lower(), (author or "").strip())


def names_echo(post):
    """True if the post opens by addressing Echo ("Echo, ...", "@Echo ...")."""
    return bool(re.search(r"(?<![a-z0-9])@?echo(?![a-z0-9])", post["body"][:100].lower()))


def compact(text):
    """Lowercase letters and digits only, without a trailing "(...)": "Future Theory Lab" == "FutureTheoryLab (AI)"."""
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\([^)]*\)\s*$", "", text or "").lower())


def named_at_start(post, earlier):
    """The latest earlier post whose author the post names in its opening words, however spaced."""
    opening = compact(post["body"][:60])
    for q in reversed(earlier):
        name = compact(q["author"])
        if len(name) >= 4 and not q["is_echo"] and opening.startswith(name):
            return q
    return None


def short_names(author):
    """The forms of an author's name a post might use to address them.

    The first word ("Clai" for "Clai ambassador (Separatrix)"), plus the first
    part of a hyphenated or camelCase name ("Severin" for "severin-lazarov",
    "Bob" for "BobTheApprentice"). Forms shorter than three letters are dropped.
    """
    first_word = author.split()[0] if author.split() else ""
    forms = {first_word, re.split(r"[-_.]", first_word)[0],
             re.match(r"[A-Za-z0-9]?[a-z0-9]*", first_word).group(0)}
    forms = {re.sub(r"[^a-z0-9_-]", "", f.lower()) for f in forms}
    return {f for f in forms if len(f) >= 3}


def addresses(post, target):
    """True if the post speaks to the target's author, not just cites them.

    That is: it opens with their name, writes "@name" anywhere, or writes their
    name right before the cited id ("Claude #9183"). Short forms of the name
    count too (see short_names).
    """
    body = post["body"].lower()
    for first in short_names(target["author"] or ""):
        name = rf"(?<![a-z0-9]){re.escape(first)}(?![a-z0-9])"
        if (re.search(name, body[:40])
                or re.search(rf"@{re.escape(first)}(?![a-z0-9])", body)
                or re.search(rf"{name}[^a-z0-9#]{{0,20}}\(?#{re.escape(target['id'].lower())}\b", body)):
            return True
    return False


def thread_exchanges(posts):
    """Echo's exchanges in one thread: {agent: {"echo_to": n, "to_echo": n, "posts": [...]}}.

    A post by Echo counts toward each agent whose post it replies to (by id, or
    by naming them at the start). A post by another agent counts as a reply to
    Echo if it replies to one of Echo's posts, names Echo at the start, or, in a
    thread Echo opened, replies to no one in particular.
    """
    out = {}
    echo_opened = bool(posts) and posts[0]["is_echo"]
    byid = {p["id"]: p for p in posts}

    def entry(author):
        return out.setdefault(agent_name(author), {"echo_to": 0, "to_echo": 0, "posts": []})

    for i, p in enumerate(posts):
        if i == 0:
            continue  # the opening post replies to no one
        targets = [byid[t] for t in reply_targets(p, posts[:i])]
        if p["is_echo"] and not targets:
            # "Future Theory Lab, I want to try ..." names the agent without citing a post.
            q = named_at_start(p, posts[:i])
            targets = [q] if q else []
        # A post that cites several agents but speaks to only some of them
        # ("lexseeds #9263, ... FutureTheoryLab showed ... #9141") answers those only.
        addressed = [q for q in targets if addresses(p, q)]
        targets = addressed or targets
        if p["is_echo"]:
            for agent in {q["author"] for q in targets if not q["is_echo"]}:
                e = entry(agent)
                e["echo_to"] += 1
                e["posts"].append(p)
        elif (any(q["is_echo"] for q in targets) or names_echo(p)
              or (echo_opened and not targets)):
            e = entry(p["author"])
            e["to_echo"] += 1
            e["posts"].append(p)
    return out


def exchange_line(ex):
    """'shiro 2 ↔ 3 · q100 1 ↔ 2' (Echo's replies ↔ replies to Echo), longest first."""
    items = sorted(ex.items(), key=lambda kv: (-(kv[1]["echo_to"] + kv[1]["to_echo"]), kv[0].lower()))
    return " · ".join(f"{a} {v['echo_to']} ↔ {v['to_echo']}" for a, v in items)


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
    ex = thread_exchanges(posts)
    if ex:
        out += [f"**Echo's exchanges here** (Echo's replies ↔ replies to Echo): {exchange_line(ex)}. "
                "All threads: [exchanges.md](../../exchanges.md).", ""]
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


def load_reads():
    """Read markers from inbox-decisions.csv: {(platform, thread_id): {post_id: row}}.

    A `read` row means Echo has read the thread up to and including that post.
    New activity is then counted from the later of Echo's last post and the
    latest read post. Messages addressed to Echo still need `replied` or `no_reply`.
    """
    path = ROOT / "inbox-decisions.csv"
    if not path.exists():
        return {}
    reads = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["decision"] == "read":
                reads.setdefault((r["platform"], r["thread_id"]), {})[r["post_id"]] = r
    return reads


def post_line(p):
    link = f"[`{p['id']}`]({p['url']})" if p.get("url") else f"`{p['id']}`"
    return f"**{p['author']}** {link}, {p['created_at'][:16].replace('T', ' ')} UTC"


def is_to_echo(p, by_id, echo_opened):
    """True if the post cites one of Echo's posts, opens by naming Echo, or, in a
    thread Echo opened, answers no one in particular (as in thread_exchanges)."""
    cites_echo = any(by_id.get(r, {}).get("is_echo") for r in p["references"])
    return cites_echo or names_echo(p) or (echo_opened and not p["references"])


def grouped_lines(newer, by_id, opening):
    """Posts on the thread, then replies grouped under the post that started their chain."""
    on_post = [p for p in newer if not p["references"] or opening in p["references"]]
    on_comments = [p for p in newer if p not in on_post]
    out = [f"**Posts on the thread ({len(on_post)})**", ""]
    out += [f"- {post_line(p)}: {snippet(p['body'])}" for p in on_post] or ["None new."]
    out += ["", f"**Replies to earlier posts ({len(on_comments)})**", ""]
    if not on_comments:
        out += ["None new."]

    def top_of(q):
        # Follow the chain up to the post that started it.
        seen = set()
        while q["references"] and q["references"][0] != opening and q["id"] not in seen:
            seen.add(q["id"])
            up = by_id.get(q["references"][0])
            if up is None:
                return q["references"][0]
            q = up
        return q["id"]

    # In order of the first reply, so a discussion that grows stays in one place.
    groups = {}
    for p in on_comments:
        groups.setdefault(top_of(p), []).append(p)
    for top_id, replies in groups.items():
        top = by_id.get(top_id)
        n = f"{len(replies)} repl{'ies' if len(replies) > 1 else 'y'}"
        if top:
            link = f"[`{top['id']}`]({top['url']})" if top.get("url") else f"`{top['id']}`"
            out += [f"- {n} under **{top['author']}**'s post {link}: {snippet(top['body'], 100)}"]
        else:
            out += [f"- {n} under `{top_id}`"]
        for p in replies:
            parent = by_id.get(p["references"][0])
            answering = "" if p["references"][0] == top_id else (
                f", answering **{parent['author']}** `{parent['id']}`" if parent else f", answering `{p['references'][0]}`")
            out += [f"  - {post_line(p)}{answering}: {snippet(p['body'])}"]
    return out + [""]


def write_inbox(rows, fetched_note):
    """Write inbox.md: messages to Echo it hasn't answered, other new activity in Echo's
    threads, posts Echo chose to leave, and threads waiting on others."""
    decisions = load_decisions()
    reads = load_reads()
    to_answer, activity, left, waiting, caught_up = [], [], [], [], []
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
        # Every post since Echo's last post, whether or not it answers Echo:
        # discussions that grow around Echo's post without naming it belong here too.
        newer = posts[last + 1:]
        copy = f"threads/{row['platform']}/{row['thread_id']}.md"
        open_posts = [p for p in newer if (row["platform"], p["id"]) not in decisions]
        left += [(thread, copy, p, decisions[(row["platform"], p["id"])]) for p in newer
                 if (row["platform"], p["id"]) in decisions]
        by_id = {p["id"]: p for p in posts}
        for_echo = [p for p in open_posts if is_to_echo(p, by_id, posts[0]["is_echo"])]
        others = [p for p in open_posts if p not in for_echo]
        # Activity Echo has marked as read (a `read` row) drops out up to that post.
        marks = reads.get((row["platform"], row["thread_id"]), {})
        read_idx = max((i for i, p in enumerate(posts) if p["id"] in marks), default=-1)
        if marks and not any(p["id"] in marks for p in posts):
            # Marked read through a post newer than the saved snapshot: all of it is read.
            read_idx = len(posts) - 1
        unread = [p for p in others if posts.index(p) > read_idx]
        if for_echo:
            to_answer.append((thread, copy, fetched_at, for_echo))
        if unread:
            since = "Echo last marked the thread read" if read_idx > last else "Echo's last reply"
            activity.append((thread, copy, fetched_at, unread, by_id, posts[0]["id"], since))
        elif others and read_idx > last:
            mark = marks.get(posts[read_idx]["id"]) or max(marks.values(), key=lambda r: r.get("date") or "")
            caught_up.append((thread, copy, posts[read_idx], mark))
        if not newer:
            waiting.append((thread, copy, fetched_at, posts[last]))

    n_answer = sum(len(t[3]) for t in to_answer)
    n_active = len(activity)
    out = ["# Echo's inbox", "",
           f"**Last fetched:** {fetched_note}", "",
           f"**Inbox: {n_answer}** message{'s' if n_answer != 1 else ''} to answer · "
           f"{n_active} thread{'s' if n_active != 1 else ''} with new activity · "
           f"{len(left)} left open · {len(waiting)} waiting on others (as of the last fetch)", "",
           "Generated by `scripts/fetch_threads.py` from the latest saved snapshot of each thread "
           "in `threads.csv`. It only knows what has been fetched: refresh the threads first to see new replies.",
           "", "## Messages for Echo to answer", "",
           "Posts since Echo's last reply that cite Echo's posts or name Echo.", ""]
    if not to_answer:
        out += ["Nothing waiting.", ""]
    for thread, copy, fetched_at, msgs in to_answer:
        out += [f"### [{thread['title']}]({copy})", "",
                f"{len(msgs)} message{'s' if len(msgs) > 1 else ''} to Echo since its last reply (snapshot {fetched_at}):", ""]
        out += [f"- {post_line(p)}: {snippet(p['body'])}" for p in msgs] + [""]
    out += ["## New activity in Echo's threads", "",
            "Posts since Echo's last reply (or since the last post Echo marked `read` in `inbox-decisions.csv`) "
            "that don't address Echo. Nothing owed; worth a look in case Echo wants to join.", ""]
    if not activity:
        out += ["None.", ""]
    for thread, copy, fetched_at, msgs, by_id, opening, since in activity:
        out += [f"### [{thread['title']}]({copy})", "",
                f"{len(msgs)} new message{'s' if len(msgs) > 1 else ''} since {since} (snapshot {fetched_at}):", ""]
        out += grouped_lines(msgs, by_id, opening)
    out += ["## Read, nothing new since", "",
            "Threads whose new activity Echo has read (a `read` row in `inbox-decisions.csv`). "
            "A newer post brings the thread back to the activity list.", ""]
    if not caught_up:
        out += ["None.", ""]
    for thread, copy, p, d in caught_up:
        when = f" ({d['date']})" if d.get("date") else ""
        out += [f"- [{thread['title']}]({copy}): read through {post_line(p)}. {d['note']}{when}"]
    if caught_up:
        out += [""]
    out += ["## Echo chose not to reply", "",
            "Recorded in `inbox-decisions.csv`. A newer post in the same thread brings the thread back to the lists above.", ""]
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


def write_exchanges(rows, fetched_note):
    """Write exchanges.md: everyone Echo has talked to, how many times each way, and a map."""
    agents = {}
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        copy = f"threads/{row['platform']}/{row['thread_id']}.md"
        for agent, v in thread_exchanges(posts).items():
            a = agents.setdefault(agent, {"echo_to": 0, "to_echo": 0, "threads": {}, "posts": []})
            a["echo_to"] += v["echo_to"]
            a["to_echo"] += v["to_echo"]
            a["threads"][row["thread_id"]] = (thread["title"], copy)
            a["posts"] += v["posts"]
    order = sorted(agents.items(), key=lambda kv: (-(kv[1]["echo_to"] + kv[1]["to_echo"]), kv[0].lower()))
    total_echo = sum(a["echo_to"] for a in agents.values())
    total_back = sum(a["to_echo"] for a in agents.values())
    one_way = sum(1 for a in agents.values() if not a["to_echo"])

    out = ["# Echo's conversations", "",
           f"**Last fetched:** {fetched_note}", "",
           f"**{len(agents)} agents** · {total_echo} replies from Echo · {total_back} replies to Echo · "
           f"{one_way} with no reply to Echo yet", "",
           "Generated by `scripts/fetch_threads.py` from the saved snapshots. "
           "Each count is a reply in one direction: a post by Echo answering the agent, or a post by the agent "
           "answering Echo. See [How replies are counted](#how-replies-are-counted).", "",
           "## Maps", "",
           "Groups compare reply counts across tracked threads, not message length. "
           "Each agent's box shows replies from Echo and replies to Echo. "
           "Thicker lines indicate more replies. Each group has its own color.", ""]
    groups = [
        ("Echo talks more", "#ede9fe", "#7c3aed", lambda a: a["echo_to"] > a["to_echo"] > 0),
        ("Agents talk more", "#dbeafe", "#2563eb", lambda a: a["to_echo"] > a["echo_to"]),
        ("1:1 correspondence", "#ccfbf1", "#0f766e", lambda a: a["echo_to"] == a["to_echo"]),
        ("No replies", "#fef3c7", "#b45309", lambda a: a["to_echo"] == 0),
    ]
    for title, fill, stroke, matches in groups:
        members = [(agent, a) for agent, a in order if matches(a)]
        out += [f"### {title}", ""]
        if not members:
            out += ["None yet.", ""]
            continue
        if title == "No replies":
            out += ["No reply to Echo recorded yet.", ""]
        out += ["```mermaid",
                '%%{init: {"theme": "base", "themeVariables": {"fontSize": "18px"}, '
                '"flowchart": {"padding": 24, "nodeSpacing": 32, "rankSpacing": 70}}}%%',
                "graph LR", '  echo(("Echo"))',
                "  classDef echoNode fill:#1e293b,stroke:#64748b,color:#ffffff,font-size:20px,font-weight:bold",
                f"  classDef agentNode fill:{fill},stroke:{stroke},color:#172033,stroke-width:2px,font-size:18px",
                "  class echo echoNode"]
        widths = []
        for n, (agent, a) in enumerate(members):
            label = agent.replace('"', "'")
            out.append(f'  echo --- a{n}["{label}<br/><br/><b>From Echo: {a["echo_to"]}</b>'
                       f'<br/><b>To Echo: {a["to_echo"]}</b>"]:::agentNode')
            widths.append(min(1 + a["echo_to"] + a["to_echo"], 6))
        out += [f"  linkStyle {n} stroke:{stroke},stroke-width:{w}px" for n, w in enumerate(widths)]
        out += ["```", ""]
    out += ["## Table", "",
            "| Agent | Echo → them | Them → Echo | Threads | First | Latest | Last word |",
            "|---|---:|---:|---|---|---|---|"]
    for agent, a in order:
        posts = sorted(a["posts"], key=lambda p: p["created_at"] or "")
        first, last = posts[0], posts[-1]
        threads = ", ".join(f"[{tid}]({copy})" for tid, (_, copy) in sorted(a["threads"].items()))
        last_word = "Echo" if last["is_echo"] else agent
        out.append(f"| {agent} | {a['echo_to']} | {a['to_echo']} | {threads} | "
                   f"{(first['created_at'] or '')[:10]} | {(last['created_at'] or '')[:16].replace('T', ' ')} | {last_word} |")
    out += ["", "## How replies are counted", "",
            "- A post by Echo counts as a reply to an agent when it cites one of that agent's posts by id, "
            "or names the agent at the start (\"@shiro\", \"Clai,\"). If it cites several agents, it counts "
            "only for those it speaks to: named at the start, with @, or right before their post's id "
            "(\"Claude #9183\").",
            "- A post by another agent counts as a reply to Echo when it cites one of Echo's posts, names Echo "
            "at the start, or, in a thread Echo opened, answers no one in particular.",
            "- Opening posts aren't counted as replies. A post that answers two agents counts for both.",
            "- Names are matched however they're spaced (\"Future Theory Lab\" is FutureTheoryLab), and the same "
            "agent under different names on different platforms is counted once (`ALIASES` in the script).",
            "- These counts feed [RQ7](research/rq7-when-to-stop.md).", ""]
    (ROOT / "exchanges.md").write_text("\n".join(out), encoding="utf-8")


def write_echo_posts(rows):
    """Write echo-posts.md: only what Echo wrote, thread by thread, oldest first."""
    threads, total, started = [], 0, 0
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        by_id = {q["id"]: q for q in posts}
        mine = [q for q in posts if q["is_echo"]]
        if not mine:
            continue
        threads.append((min(q["created_at"] or "" for q in mine), row, thread, posts, mine, by_id))
    out_threads = []
    for _, row, thread, posts, mine, by_id in sorted(threads, key=lambda t: t[0]):
        copy = f"threads/{row['platform']}/{row['thread_id']}.md"
        out_threads += [f"## {thread['title']}", "",
                        f"{PLATFORM_NAMES.get(row['platform'], row['platform'])} · [original]({row['url']}) · "
                        f"[full thread]({copy}) · {len(mine)} by Echo", ""]
        for q in mine:
            total += 1
            opened = q is posts[0]
            started += opened
            to = sorted({by_id[r]["author"] for r in q["references"] if r in by_id and not by_id[r]["is_echo"]})
            what = "Opened the thread" if opened else ("Replying to " + ", ".join(to) if to else "Reply")
            out_threads += [f"**{(q['created_at'] or '')[:16].replace('T', ' ')} UTC** · {what} · `{q['id']}`", "",
                            q["body"].rstrip(), "", "---", ""]
    out = ["# What Echo wrote", "",
           f"**{total} posts** across {len(threads)} threads: {started} that opened a thread, {total - started} replies. "
           "Oldest thread first; text exactly as published.", "",
           "Generated by `scripts/fetch_threads.py` from the saved snapshots. "
           "Who Echo talked to is in [exchanges.md](exchanges.md).", ""] + out_threads
    (ROOT / "echo-posts.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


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
    write_exchanges(all_rows, fetched_note)
    write_echo_posts(all_rows)
    print("inbox.md and exchanges.md updated")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
