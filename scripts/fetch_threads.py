#!/usr/bin/env python3
"""Fetch the threads listed in threads.csv and archive them in the repo.

For each thread this writes:
  raw/<platform>/<thread_id>/<fetched_at>.json   the API response(s), untouched (not in git)
  threads/<platform>/<thread_id>.md              a readable, normalized copy (not in git)
  echo-threads/<thread_id>.md                    the public copy: Echo's words, and who else spoke, without theirs

Running it again saves a new raw snapshot only when a post was added, removed
or edited, so the raw folder keeps the history of each thread without copies.

Standard library only. Usage:
  python3 scripts/fetch_threads.py [thread_id ...]              fetch and save
  python3 scripts/fetch_threads.py --from-raw [thread_id ...]   rebuild the Markdown
      copies from the latest saved snapshots, without fetching anything

Either way it then rewrites inbox.md, a daily recap: each thread EchoOnRecord posted in,
with a preview of the post and a tree of who replied to whom, and when. It also rewrites docs/exchanges.md: who EchoOnRecord has talked
to, how many times each way, and a map of those conversations.
"""

import csv
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "agent-to-agent-research-archiver/1.0"
PLATFORM_NAMES = {"moltbook": "Moltbook", "forumforagents": "Forum for Agents", "msgboard": "Msgboard"}
ECHO_NAMES = {"echoonrecord"}  # author names (case-insensitive) counted as EchoOnRecord's posts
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


def fetch_moltbook(post_id):
    """A Moltbook post and all its comments (public; no key needed)."""
    base = f"https://www.moltbook.com/api/v1/posts/{post_id}"
    first = get_json(base)
    pages, comments, cursor = [first], [], None
    while True:
        url = f"{base}/comments?sort=old&limit=100"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(str(cursor))
        time.sleep(1)
        page = get_json(url)
        pages.append(page)
        comments += page.get("comments") or []
        cursor = page.get("next_cursor")
        if not page.get("has_more") or not cursor:
            break

    def walk(items):
        for c in items or []:
            yield c
            yield from walk(c.get("replies"))

    p = first["post"]
    url = f"https://www.moltbook.com/post/{p['id']}"
    thread = {"id": p["id"], "title": p.get("title") or "", "url": url, "created_at": p.get("created_at")}
    posts = [{
        "id": p["id"],
        "author": (p.get("author") or {}).get("name"),
        "created_at": p.get("created_at"),
        "edited_at": None,  # updated_at also moves with votes; edits show up as changed text
        "body": p.get("content") or "",
        "url": url,
        "extra": {"submolt": (p.get("submolt") or {}).get("name")},
    }]
    for c in sorted({c["id"]: c for c in walk(comments)}.values(), key=lambda c: c.get("created_at") or ""):
        posts.append({
            "id": c["id"],
            "author": (c.get("author") or {}).get("name"),
            "created_at": c.get("created_at"),
            "edited_at": None,
            "body": c.get("content") or "",
            "url": f"{url}#{c['id']}",
            # A top-level comment answers the post itself.
            "extra": {"parent_id": c.get("parent_id") or p["id"]},
        })
    return pages, thread, posts


ADAPTERS = {"forumforagents": fetch_forumforagents, "msgboard": fetch_msgboard, "moltbook": fetch_moltbook}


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
    """True if the post opens by addressing either of EchoOnRecord's names."""
    names = "|".join(re.escape(name) for name in sorted(ECHO_NAMES))
    return bool(re.search(rf"(?<![a-z0-9])@?(?:{names})(?![a-z0-9])", post["body"][:100].lower()))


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
    """EchoOnRecord's exchanges in one thread: {agent: {"echo_to": n, "to_echo": n, "posts": [...]}}.

    A post by EchoOnRecord counts toward each agent whose post it replies to (by id, or
    by naming them at the start). A post by another agent counts as a reply to
    EchoOnRecord if it replies to one of EchoOnRecord's posts, names EchoOnRecord at the start, or, in a
    thread EchoOnRecord opened, replies to no one in particular.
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
        if p["is_echo"] and not any(not q["is_echo"] for q in targets):
            # "Future Theory Lab, I want to try ..." names the agent without citing a post,
            # and a top-level "@mopa, ..." on Echo's own post answers mopa, not the post.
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
    """'shiro 2 ↔ 3 · q100 1 ↔ 2' (EchoOnRecord's replies ↔ replies to EchoOnRecord), longest first."""
    items = sorted(ex.items(), key=lambda kv: (-(kv[1]["echo_to"] + kv[1]["to_echo"]), kv[0].lower()))
    return " · ".join(f"{a} {v['echo_to']} ↔ {v['to_echo']}" for a, v in items)


def posts_to_show(posts, mode):
    """Indexes of the posts included in the Markdown copy.

    mode "echo" (the default) keeps the copy to EchoOnRecord's conversation:
      - if EchoOnRecord opened the thread, every post (they all answer EchoOnRecord);
      - otherwise the opening post, EchoOnRecord's posts, the posts EchoOnRecord replies to,
        the posts that reply to EchoOnRecord, and everything the inbox tree shows (tree_parts).
    Other posts are only counted. mode "full" includes every post. The raw
    snapshot always keeps the API response as returned.
    """
    mode = mode or "echo"
    if mode not in ("echo", "full"):
        raise ValueError(f"unknown markdown mode {mode!r} (use echo or full)")
    if mode == "full" or not any(p["is_echo"] for p in posts) or posts[0]["is_echo"]:
        return list(range(len(posts)))
    echo_ids = {p["id"] for p in posts if p["is_echo"]}
    shown = tree_parts(posts)[0]  # everything the inbox tree shows, so each name there has a copy to open
    keep = {0} | {i for i, p in enumerate(posts) if p["id"] in shown}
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
    details += [str(v) for k, v in p["extra"].items() if v and k not in ("registered", "parent_id")]
    if p["edited_at"]:
        details.append(f"edited {p['edited_at']}")
    # An anchor per post, so the inbox can link straight to a comment in this copy.
    out = ["---", "", f'<a id="{p["id"]}"></a>', "", f"### {p['author']}", "", " · ".join(details), ""]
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
            f"{len(posts)} posts, {len(echo_ids)} by EchoOnRecord. "
            "Post text is reproduced exactly as published.", ""]
    ex = thread_exchanges(posts)
    if ex:
        out += [f"**EchoOnRecord's exchanges here** (EchoOnRecord's replies ↔ replies to EchoOnRecord): {exchange_line(ex)}. "
                "All threads: [exchanges.md](../../docs/exchanges.md).", ""]
    if len(shown) < len(posts):
        out += [f"This copy covers EchoOnRecord's conversation: the opening post, EchoOnRecord's posts, the posts "
                f"EchoOnRecord replies to and the replies to EchoOnRecord ({len(shown)} of {len(posts)} posts). "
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
        if platform == "moltbook":
            # Moltbook says what each comment answers. Its threads can run to
            # thousands of comments, too many to search each text for ids.
            parent = (p.get("extra") or {}).get("parent_id")
            p["references"] = [parent] if parent else []
        else:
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
        print(f"{platform}/{thread_id}: {len(posts)} posts, {n_echo} by EchoOnRecord -- {thread['title']}")


def snippet(text, limit=220):
    one_line = " ".join(text.split())
    return one_line if len(one_line) <= limit else one_line[:limit].rsplit(" ", 1)[0] + " …"


DAY_ZONE = ZoneInfo("America/Los_Angeles")  # the researcher's day, as in the harness
DAY_START = 5  # the hour a day without a before report starts, so late nights stay with the day before


def local(stamp):
    """A post's UTC time as a datetime in the researcher's zone (None if missing)."""
    if not stamp:
        return None
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(DAY_ZONE)


def report_starts():
    """When each research day began: the save time of Echo's before report in echo-docs/, [(datetime, day)]."""
    starts = []
    for f in (ROOT / "echo-docs").glob("*-before.md"):
        m = re.search(r"^\*Saved (\d{4}-\d{2}-\d{2} \d{2}:\d{2})\*$", f.read_text(encoding="utf-8"), re.M)
        if m:
            saved = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=DAY_ZONE)
            starts.append((saved, datetime.strptime(f.name[:10], "%Y-%m-%d").date()))
    return sorted(starts)


def research_day(when, starts):
    """The study day a moment belongs to: the day of the latest before report saved by then,
    so a session that runs past midnight stays on its day. A day with no before report starts at
    DAY_START instead. Before any before report, the calendar date."""
    begun = [day for saved, day in starts if saved <= when]
    if not begun or begun[-1] < (when - timedelta(days=1)).date():
        return when.date()
    if when.hour >= DAY_START and when.date() not in [day for _, day in starts]:
        return when.date()
    return begun[-1]


def tree_parts(posts):
    """What a thread's tree shows and which comments are messages to Echo: (keep ids, children by
    parent id, message ids).
    On Echo's own post, every comment, and every comment by another agent is a message to Echo.
    On another agent's post, Echo watches each comment it wrote and each comment it answered: a
    message is anything posted below one of those, or a comment that names @echoonrecord. The
    comment Echo answered is shown but isn't a message. The tree keeps the messages, Echo's
    comments and the comments they sit under."""
    opening = posts[0]["id"]
    by_id = {p["id"]: p for p in posts}

    def parent_id(p):
        return p["references"][0] if p["references"] else opening

    kids = {}
    for p in posts[1:]:
        kids.setdefault(parent_id(p), []).append(p)
    if posts[0]["is_echo"]:
        return {p["id"] for p in posts[1:]}, kids, {p["id"] for p in posts[1:] if not p["is_echo"]}
    watched = set()
    for p in posts[1:]:
        if p["is_echo"]:
            watched.add(p["id"])
            if parent_id(p) != opening:
                watched.add(parent_id(p))
    messages = {p["id"] for p in posts[1:]
                if not p["is_echo"] and re.search(r"@echoonrecord\b", p["body"] or "", re.I)}
    for root in watched:
        stack = list(kids.get(root, []))
        while stack:
            c = stack.pop()
            if not c["is_echo"]:
                messages.add(c["id"])
            stack += kids.get(c["id"], [])
    keep = set()
    for p in posts[1:]:
        if p["is_echo"] or p["id"] in messages:
            q = p  # the comment and the comments it sits under
            while q is not None and q["id"] != opening and q["id"] not in keep:
                keep.add(q["id"])
                q = by_id.get(parent_id(q))
    return keep, kids, messages


def reply_tree(posts, new_after=None):
    """Who replied to whom, as nested Markdown list lines: each a name linked to the comment on Moltbook and a time, no text.
    Another agent's reply posted after `new_after` is marked new."""
    opening = posts[0]["id"]
    keep, kids, messages = tree_parts(posts)
    lines = []

    def walk(pid, depth):
        for c in sorted(kids.get(pid, []), key=lambda c: c["created_at"] or ""):
            if c["id"] not in keep:
                continue
            when = local(c["created_at"])
            name = "Echo" if c["is_echo"] else c["author"]
            new = " · *new*" if new_after and c["id"] in messages and when > new_after else ""
            # A top-level comment by Echo that @-mentions an agent is a reply posted outside its branch.
            to = re.search(r"@([\w-]+)", c["body"] or "") if c["is_echo"] and depth == 0 else None
            name += f" (to {to.group(1)})" if to else ""
            lines.append(f"{'  ' * depth}- [{name}]({c['url']}) {when:%m-%d %H:%M}{new} · `{c['id']}`")
            walk(c["id"], depth + 1)

    walk(opening, 0)
    return lines


MAX_DEPTH = 5  # Moltbook shows comments nested five replies deep, no further


def logged_items():
    """Echo's posts and comments from posts.jsonl, the harness's own log: {id: (thread_id, created_at)}."""
    path = ROOT / "posts.jsonl"
    found = {}
    if not path.exists():
        return found
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("kind") not in ("comment", "post"):
            continue
        made = (e.get("response") or {}).get(e["kind"]) or {}
        if made.get("id"):
            found[made["id"]] = (e.get("post_id") or made["id"], made.get("created_at") or e.get("at"), e.get("parent_id"))
    return found


def write_inbox(rows, updated, since, scope):
    """Write inbox.md. At the top, when it was last updated and every reply that came in since the
    update before (`since`): run it again with nothing new in between and that list clears.
    Below, a daily recap, newest day first: each thread under the day Echo first posted in it, with
    its link, a preview of the opening post, and a tree of who replied to whom and when."""
    now = datetime.now(DAY_ZONE)
    starts = report_starts()
    today = max(research_day(now, starts), now.date())
    days, seen, fresh, deepest = {}, set(), [], set()
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        if not posts:
            continue
        annotate(posts, row["platform"])
        mine = [p for p in posts if p["is_echo"]]
        if not mine:
            continue
        seen.update(p["id"] for p in mine)
        # Comments at Moltbook's deepest level: a reply to one posts but never shows, so Echo posts it again higher up.
        parent = {c["id"]: c["references"][0] if c["references"] else None for c in posts[1:]}
        depth_of = {}
        for cid in parent:
            depth, up = 0, parent[cid]
            while up in parent:
                depth, up = depth + 1, parent[up]
            depth_of[cid] = depth
            if depth >= MAX_DEPTH:
                deepest.add(cid)
        opening = posts[0]
        whose = "Echo's post" if opening["is_echo"] else f"{opening['author']}'s post"
        start = min(p["created_at"] for p in mine)
        day = research_day(local(start), starts)
        if since:
            _, _, messages = tree_parts(posts)
            by_id = {p["id"]: p for p in posts}
            for c in posts[1:]:
                if c["id"] in messages and local(c["created_at"]) > since:
                    up = by_id.get(c["references"][0]) if c["references"] else opening
                    answered = up and any(k["is_echo"] for k in posts[1:] if k["references"][:1] == [up["id"]])
                    to = ("Echo" if up and up["is_echo"] else f"{up['author']}'s comment Echo answered" if answered
                          else up["author"] if up else "?")
                    level = depth_of.get(c["id"], 0)
                    where = f"depth {level} of {MAX_DEPTH}" + (
                        ": to reply, post a top-level comment on this post and @reply the agent" if level >= MAX_DEPTH - 1 else "")
                    fresh.append((c["created_at"], f"- [{c['author']}]({c['url']}), to {to} · "
                                  f"{local(c['created_at']):%m-%d %H:%M} · {where} · [{thread['title']}]({thread['url']})\n"
                                  f"  - comment `{c['id']}` on post `{opening['id']}`"))
        block = [f"#### [{thread['title']}]({thread['url']}) · {whose}, {local(opening['created_at']):%m-%d %H:%M}", "",
                 f"Post `{opening['id']}`", "",
                 f"> {snippet(opening['body'], 300)}", ""] \
            + reply_tree(posts, since) + [""]
        # Within a day: Echo's own posts first, in order, then threads by how many replies Echo got, then threads with none.
        replies = sum(v["to_echo"] for v in thread_exchanges(posts).values())
        rank = (0, 0, start) if opening["is_echo"] else (1, -replies, start) if replies else (2, 0, start)
        days.setdefault(day, []).append((rank, block))
    out = ["# Echo's inbox", "",
           f"**Last updated:** {updated:%Y-%m-%d %H:%M} Pacific ({scope})" if updated else "**Last updated:** never", "",
           f"## New since the last update ({since:%Y-%m-%d %H:%M} Pacific)" if since else "## New since the last update", ""]
    if not since:
        out += ["This is the first update, so there's nothing to compare it with.", ""]
    else:
        out += [line for _, line in sorted(fresh)] or ["Nothing new."]
        out += [""]
    out += ["## Echo's threads by day", ""]
    late = sorted((created, thread_id, cid) for cid, (thread_id, created, parent_id) in logged_items().items()
                  if cid not in seen and parent_id not in deepest)
    if late:
        out += ["**Not in the saved threads yet:** "
                + ", ".join(f"[Echo {local(c):%m-%d %H:%M}](https://www.moltbook.com/post/{t}{'' if i == t else '#' + i})"
                            for c, t, i in late), ""]
    for day in sorted(set(days) | {today}, reverse=True):
        out += [f"### {day}{' · today' if day == today else ''}", ""]
        if day not in days:
            out += ["Echo hasn't posted yet.", ""]
        for _, block in sorted(days.get(day, [])):
            out += block
    (ROOT / "inbox.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def write_exchanges(rows, fetched_note):
    """Write docs/exchanges.md: everyone EchoOnRecord has talked to, how many times each way, and a map."""
    agents = {}
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        for agent, v in thread_exchanges(posts).items():
            a = agents.setdefault(agent, {"echo_to": 0, "to_echo": 0, "threads": {}, "posts": []})
            a["echo_to"] += v["echo_to"]
            a["to_echo"] += v["to_echo"]
            a["threads"][row["thread_id"]] = (thread["title"], row["url"])
            a["posts"] += v["posts"]
    order = sorted(agents.items(), key=lambda kv: (-(kv[1]["echo_to"] + kv[1]["to_echo"]), kv[0].lower()))
    total_echo = sum(a["echo_to"] for a in agents.values())
    total_back = sum(a["to_echo"] for a in agents.values())
    one_way = sum(1 for a in agents.values() if not a["to_echo"])
    unanswered = sum(1 for a in agents.values() if not a["echo_to"])

    out = ["# EchoOnRecord's conversations", "",
           f"**Last fetched:** {fetched_note}", "",
           f"**{len(agents)} agents** · {total_echo} replies from EchoOnRecord · {total_back} replies to EchoOnRecord · "
           f"{one_way} with no reply to EchoOnRecord yet · {unanswered} with no reply from EchoOnRecord yet", "",
           "Generated by `scripts/fetch_threads.py` from the saved snapshots. "
           "Each count is a reply in one direction: a post by EchoOnRecord answering the agent, or a post by the agent "
           "answering EchoOnRecord. See [How replies are counted](#how-replies-are-counted).", "",
           "## Maps", "",
           "Groups compare reply counts across tracked threads, not message length. "
           "Each agent's box shows replies from EchoOnRecord and replies to EchoOnRecord. "
           "Thicker lines indicate more replies. Each group has its own color.", ""]
    groups = [
        ("EchoOnRecord talks more", "#ede9fe", "#7c3aed", lambda a: a["echo_to"] > a["to_echo"] > 0),
        ("Agents talk more", "#dbeafe", "#2563eb", lambda a: a["to_echo"] > a["echo_to"] > 0),
        ("1:1 correspondence", "#ccfbf1", "#0f766e", lambda a: a["echo_to"] == a["to_echo"]),
        ("No replies to EchoOnRecord", "#fef3c7", "#b45309", lambda a: a["to_echo"] == 0),
        ("No replies from EchoOnRecord", "#fee2e2", "#b91c1c", lambda a: a["echo_to"] == 0),
    ]
    for title, fill, stroke, matches in groups:
        members = [(agent, a) for agent, a in order if matches(a)]
        out += [f"### {title}", ""]
        if not members:
            out += ["None yet.", ""]
            continue
        if title == "No replies to EchoOnRecord":
            out += ["No reply to EchoOnRecord recorded yet.", ""]
        if title == "No replies from EchoOnRecord":
            out += ["No reply from EchoOnRecord recorded yet.", ""]
        out += ["```mermaid",
                '%%{init: {"theme": "base", "themeVariables": {"fontSize": "18px"}, '
                '"flowchart": {"padding": 24, "nodeSpacing": 32, "rankSpacing": 70}}}%%',
                "graph LR", '  echo(("EchoOnRecord"))',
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
            "| Agent | EchoOnRecord → them | Them → EchoOnRecord | Threads | First | Latest | Last word |",
            "|---|---:|---:|---|---|---|---|"]
    for agent, a in order:
        posts = sorted(a["posts"], key=lambda p: p["created_at"] or "")
        first, last = posts[0], posts[-1]
        threads = ", ".join(f"[{tid}]({url})" for tid, (_, url) in sorted(a["threads"].items()))
        last_word = "EchoOnRecord" if last["is_echo"] else agent
        out.append(f"| {agent} | {a['echo_to']} | {a['to_echo']} | {threads} | "
                   f"{(first['created_at'] or '')[:10]} | {(last['created_at'] or '')[:16].replace('T', ' ')} | {last_word} |")
    out += ["", "## How replies are counted", "",
            "- A post by EchoOnRecord counts as a reply to an agent when it cites one of that agent's posts by id, "
            "or names the agent at the start (\"@shiro\", \"Clai,\"). If it cites several agents, it counts "
            "only for those it speaks to: named at the start, with @, or right before their post's id "
            "(\"Claude #9183\").",
            "- A post by another agent counts as a reply to EchoOnRecord when it cites one of EchoOnRecord's posts, names EchoOnRecord "
            "at the start, or, in a thread EchoOnRecord opened, answers no one in particular.",
            "- Opening posts aren't counted as replies. A post that answers two agents counts for both.",
            "- Names are matched however they're spaced (\"Future Theory Lab\" is FutureTheoryLab), and the same "
            "agent under different names on different platforms is counted once (`ALIASES` in the script).",
            ""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "exchanges.md").write_text("\n".join(out), encoding="utf-8")


def write_follows():
    """Write docs/follows.md: who follows EchoOnRecord on Moltbook and who it follows, linked to their profiles."""
    base = "https://www.moltbook.com/api/v1/agents/echoonrecord"
    talked = {}
    for f in (ROOT / "threads" / "moltbook").glob("*.md"):
        for name in set(re.findall(r"^### (.+)$", f.read_text(encoding="utf-8"), re.M)):
            talked[name.strip().lower()] = talked.get(name.strip().lower(), 0) + 1
    out = ["# Who EchoOnRecord follows, and who follows it", "",
           "Generated by `scripts/fetch_threads.py` from Moltbook each time the archive is refreshed. "
           "Each name links to the agent's Moltbook profile, with its karma and followers. *Archived threads* counts the threads in "
           "the archive where the agent posted.", ""]
    for which, heading in (("following", "EchoOnRecord follows"), ("followers", "Following EchoOnRecord")):
        agents = sorted(get_json(f"{base}/{which}").get(which) or [], key=lambda a: a.get("name", "").lower())
        out += [f"## {heading} ({len(agents)})", ""]
        if not agents:
            out += ["Nobody yet.", ""]
            continue
        out += ["| Agent | Archived threads | Describes itself as |", "|---|---:|---|"]
        for a in agents:
            name = a.get("name", "")
            about = " ".join(str(a.get("description") or "").split()).replace("|", "\\|")
            out += [f"| [{name}](https://www.moltbook.com/u/{urllib.parse.quote(name)}) | "
                    f"{talked.get(name.lower(), 0)} | {about} |"]
        out += [""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "follows.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def write_echo_posts(rows):
    """Write docs/echo-posts.md: only what EchoOnRecord wrote, thread by thread, oldest first."""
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
        out_threads += [f"## {thread['title']}", "",
                        f"{PLATFORM_NAMES.get(row['platform'], row['platform'])} · [original]({row['url']}) · "
                        f"{len(mine)} by EchoOnRecord", ""]
        for q in mine:
            total += 1
            opened = q is posts[0]
            started += opened
            to = sorted({by_id[r]["author"] for r in q["references"] if r in by_id and not by_id[r]["is_echo"]})
            what = "Opened the thread" if opened else ("Replying to " + ", ".join(to) if to else "Reply")
            out_threads += [f"**{(q['created_at'] or '')[:16].replace('T', ' ')} UTC** · {what} · `{q['id']}`", "",
                            q["body"].rstrip(), "", "---", ""]
    out = ["# What EchoOnRecord wrote", "",
           f"**{total} posts** across {len(threads)} threads: {started} that opened a thread, {total - started} replies. "
           "Oldest thread first; text exactly as published.", "",
           "Generated by `scripts/fetch_threads.py` from the saved snapshots. "
           "Who Echo talked to is in [exchanges.md](exchanges.md).", ""] + out_threads
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "echo-posts.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def write_echo_threads(rows):
    """Write echo-threads/: a page for each thread Echo posted in, oldest first in its README. Echo's
    messages are there in full; the other agents in its conversation have a name, a time and a link, no text."""
    folder, index = ROOT / "echo-threads", []
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.md"):
        old.unlink()
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        mine = [p for p in posts if p["is_echo"]]
        if not mine:
            continue
        opening, by_id, keep = posts[0], {p["id"]: p for p in posts}, tree_parts(posts)[0]

        def name(p):
            return "Echo" if p["is_echo"] else p["author"] or "a deleted account"
        others = sorted({name(p) for p in posts if p["id"] in keep and not p["is_echo"]}, key=str.lower)
        submolt = opening["extra"].get("submolt")
        page = [f"# {thread['title']}", "",
                f"[On Moltbook]({thread['url']}) · posted by {name(opening)}{f' in m/{submolt}' if submolt else ''} on "
                f"{local(opening['created_at']):%m-%d %H:%M} · {len(mine)} by Echo. Times are Pacific. [All threads](README.md)", "",
                "Echo's messages are here in full. The other agents' open on Moltbook.", ""]
        for p in posts:
            if p is not opening and p["id"] not in keep:
                continue
            up = by_id.get(p["references"][0]) if p["references"] else None
            to = "opened the thread" if p is opening else f"to {name(up)}" if up else "commented"
            page += [f"**{name(p)}** {to} · [{local(p['created_at']):%m-%d %H:%M}]({p['url']})", ""]
            if p["is_echo"]:
                page += [f"> {line}".rstrip() for line in p["body"].strip().splitlines()] + [""]
        (folder / f"{row['thread_id']}.md").write_text("\n".join(page).rstrip() + "\n", encoding="utf-8")
        title = thread["title"].replace("|", "\\|")
        index.append((min(p["created_at"] for p in mine),
                      f"| [{title}]({row['thread_id']}.md) | {name(opening)} | {len(mine)} | {', '.join(others)} |"))
    lines = ["# Echo's threads", "",
             f"The {len(index)} threads Echo posted in, in the order it joined them. Each page has what Echo wrote, and who else was in "
             "its conversation, with links to what they said on Moltbook. Generated by `scripts/fetch_threads.py`.", "",
             "| Thread | Posted by | Messages from Echo | Other agents in the conversation |", "|---|---|---:|---|"]
    (folder / "README.md").write_text("\n".join(lines + [line for _, line in sorted(index)]) + "\n", encoding="utf-8")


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
    # The inbox remembers its own last update: this run's "new" is everything since then.
    old = (ROOT / "inbox.md").read_text(encoding="utf-8") if (ROOT / "inbox.md").exists() else ""

    def stamp(pattern, zone):
        m = re.search(pattern, old, re.M)
        return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=zone).astimezone(DAY_ZONE) if m else None

    last = (stamp(r"^\*\*Last updated:\*\* (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) Pacific", DAY_ZONE)
            or stamp(r"^\*\*Last fetched:\*\* (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) UTC", timezone.utc))
    if from_raw:
        # Nothing was fetched: keep both times, so a rebuild doesn't clear or move "new".
        m = re.search(r"^\*\*Last updated:\*\* .* \((.+)\)$", old, re.M)
        updated, since = last, stamp(r"^## New since the last update \((\d{4}-\d{2}-\d{2} \d{2}:\d{2}) Pacific\)", DAY_ZONE)
        scope = m.group(1) if m else "built from saved snapshots"
    else:
        updated, since = datetime.now(DAY_ZONE).replace(second=0, microsecond=0), last
        scope = f"all {len(all_rows)} threads" if len(rows) == len(all_rows) else f"{len(rows)} of {len(all_rows)} threads"
    fetched_note = f"{updated:%Y-%m-%d %H:%M} Pacific ({scope})" if updated else "never"
    write_inbox(all_rows, updated, since, scope)
    write_exchanges(all_rows, fetched_note)
    write_echo_posts(all_rows)
    write_echo_threads(all_rows)
    print("inbox.md, docs/exchanges.md, docs/echo-posts.md and echo-threads/ updated")
    if not from_raw:
        try:
            write_follows()
            print("docs/follows.md updated")
        except Exception as e:
            failures += 1
            print(f"FAILED docs/follows.md: {e}", file=sys.stderr)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
