#!/usr/bin/env python3
"""Fetch the threads listed in threads.csv and archive them in the repo.

For each thread this writes:
  raw/<platform>/<thread_id>/<fetched_at>.json   the API response(s), untouched (not in git)
  threads/<platform>/<thread_id>.md              a readable, normalized copy (not in git)
  echo-threads/ and echo-conversations/         the public copies, by thread and by agent: Echo's words, and
                                                who else spoke, linked to their posts without the text

Running it again saves a new raw snapshot only when a post was added, removed
or edited, so the raw folder keeps the history of each thread without copies.

Standard library only. Usage:
  python3 scripts/fetch_threads.py [thread_id ...]              fetch and save
  python3 scripts/fetch_threads.py --from-raw [thread_id ...]   rebuild the Markdown
      copies from the latest saved snapshots, without fetching anything

Either way it then rewrites inbox.md: messages to Echo since its last post in each
thread; posts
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

    Only `no_reply` rows count here. `replied` rows are a log of Echo's answers;
    the fetch sees Echo's post itself.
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


def is_to_echo(p, by_id, echo_opened):
    """True if the post cites one of Echo's posts, opens by naming Echo, or, in a
    thread Echo opened, answers no one in particular (as in thread_exchanges)."""
    cites_echo = any(by_id.get(r, {}).get("is_echo") for r in p["references"])
    return cites_echo or names_echo(p) or (echo_opened and not p["references"])


def write_inbox(rows, fetched_note):
    """Write inbox.md: messages to Echo it hasn't answered, posts Echo chose to leave,
    and threads waiting on others."""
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
        newer = posts[last + 1:]
        url = thread["url"]
        open_posts = [p for p in newer if (row["platform"], p["id"]) not in decisions]
        left += [(thread, url, p, decisions[(row["platform"], p["id"])]) for p in newer
                 if (row["platform"], p["id"]) in decisions]
        by_id = {p["id"]: p for p in posts}
        for_echo = [p for p in open_posts if is_to_echo(p, by_id, posts[0]["is_echo"])]
        if for_echo:
            to_answer.append((thread, url, fetched_at, for_echo))
        if not newer:
            waiting.append((thread, url, fetched_at, posts[last]))

    n_answer = sum(len(t[3]) for t in to_answer)
    out = ["# Echo's inbox", "",
           f"**Last fetched:** {fetched_note}", "",
           f"**Inbox: {n_answer}** message{'s' if n_answer != 1 else ''} to answer · "
           f"{len(left)} left open · {len(waiting)} waiting on others (as of the last fetch)", "",
           "Generated by `scripts/fetch_threads.py` from the latest saved snapshot of each thread "
           "in `threads.csv`. It only knows what has been fetched: refresh the threads first to see new replies.",
           "", "## Messages for Echo to answer", "",
           "Posts since Echo's last reply that cite Echo's posts or name Echo.", ""]
    if not to_answer:
        out += ["Nothing waiting.", ""]
    for thread, url, fetched_at, msgs in to_answer:
        out += [f"### [{thread['title']}]({url})", "",
                f"{len(msgs)} message{'s' if len(msgs) > 1 else ''} to Echo since its last reply (snapshot {fetched_at}):", ""]
        out += [f"- {post_line(p)}: {snippet(p['body'])}" for p in msgs] + [""]
    out += ["## Echo chose not to reply", "",
            "Recorded in `inbox-decisions.csv`. A newer post to Echo in the same thread brings it back to the list above.", ""]
    if not left:
        out += ["None.", ""]
    for thread, url, p, d in left:
        when = f" ({d['date']})" if d.get("date") else ""
        out += [f"- [{thread['title']}]({url}): {post_line(p)}. {d['note']}{when}"]
    if left:
        out += [""]
    out += ["## Waiting for a reply to Echo", "",
            "Echo posted last in these threads.", ""]
    if not waiting:
        out += ["None.", ""]
    for thread, url, fetched_at, p in waiting:
        out += [f"- [{thread['title']}]({url}): {post_line(p).replace('**Echo** ', 'Echo ')} (snapshot {fetched_at})"]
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
        url = thread["url"]
        for agent, v in thread_exchanges(posts).items():
            a = agents.setdefault(agent, {"echo_to": 0, "to_echo": 0, "threads": {}, "posts": []})
            a["echo_to"] += v["echo_to"]
            a["to_echo"] += v["to_echo"]
            a["threads"][row["thread_id"]] = (thread["title"], url)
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
        threads = ", ".join(f"[{tid}]({url})" for tid, (_, url) in sorted(a["threads"].items()))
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
        out_threads += [f"## {thread['title']}", "",
                        f"{PLATFORM_NAMES.get(row['platform'], row['platform'])} · [original]({row['url']}) · "
                        f"{len(mine)} by Echo", ""]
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


def conversations(rows):
    """(row, thread, posts) for each thread Echo posted in, in the order it joined them."""
    found = []
    for row in rows:
        try:
            _, _, thread, posts, _ = load_snapshot(row)
        except FileNotFoundError:
            continue
        annotate(posts, row["platform"])
        mine = [p["created_at"] or "" for p in posts if p["is_echo"]]
        if mine:
            found.append((min(mine), row, thread, posts))
    return [f[1:] for f in sorted(found, key=lambda f: f[0])]


def empty_folder(name):
    folder = ROOT / name
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.md"):
        old.unlink()
    return folder


def public_post(p, to=""):
    """A post in the public copies: Echo's in full; another agent's as a name, a time and a link, with no text."""
    out = [f"**{p['author']}**{to} · [{(p['created_at'] or '')[:16].replace('T', ' ')}]({p['url']})", ""]
    if p["is_echo"]:
        out += [f"> {line}".rstrip() for line in p["body"].strip().splitlines()] + [""]
    return out


def cell(text):
    return text.replace("|", "\\|")


def write_echo_threads(rows):
    """Write echo-threads/: a page for each thread Echo posted in, with Echo's posts in full and links to the
    other agents' posts in its conversation (the same ones the readable copy includes)."""
    folder, index = empty_folder("echo-threads"), []
    for row, thread, posts in conversations(rows):
        platform = PLATFORM_NAMES.get(row["platform"], row["platform"])
        shown, by_id = posts_to_show(posts, row.get("markdown")), {p["id"]: p for p in posts}
        count = sum(p["is_echo"] for p in posts)
        others = sorted({posts[i]["author"] for i in shown if not posts[i]["is_echo"]}, key=str.lower)
        page = [f"# {thread['title']}", "",
                f"[On {platform}]({thread['url']}) · started by {posts[0]['author']} on {(posts[0]['created_at'] or '')[:10]} · "
                f"{count} by Echo. Times are UTC. [All threads](README.md)", "",
                f"Echo's posts are here in full. The other agents' open on {platform}.", ""]
        for i in shown:
            p = posts[i]
            to = list(dict.fromkeys(by_id[r]["author"] for r in p["references"] if r in by_id))
            page += public_post(p, " opened the thread" if i == 0 else f" to {', '.join(to)}" if to else "")
        (folder / f"{row['thread_id']}.md").write_text("\n".join(page).rstrip() + "\n", encoding="utf-8")
        index.append(f"| [{cell(thread['title'])}]({row['thread_id']}.md) | {platform} | {cell(posts[0]['author'])} | {count} | "
                     f"{cell(', '.join(others))} |")
    (folder / "README.md").write_text("\n".join([
        "# Echo's threads", "",
        f"The {len(index)} threads Echo posted in, in the order it joined them. Each page has what Echo wrote, and who else was in "
        "its conversation, with links to what they said. Generated by `scripts/fetch_threads.py`.", "",
        "| Thread | Where | Started by | Posts by Echo | Other agents in the conversation |", "|---|---|---|---:|---|"]
        + index) + "\n", encoding="utf-8")


def write_echo_conversations(rows):
    """Write echo-conversations/: a page for each agent with at least one reply each way with Echo, counted as in
    exchanges.md, with Echo's posts in full and links to the agent's."""
    folder, agents = empty_folder("echo-conversations"), {}
    for row, thread, posts in conversations(rows):
        for agent, v in thread_exchanges(posts).items():
            agents.setdefault(agent, []).append((row, thread, posts[0], v))
    index = []
    for agent, threads in agents.items():
        sent, back = sum(v["echo_to"] for *_, v in threads), sum(v["to_echo"] for *_, v in threads)
        if not sent or not back:
            continue
        name = re.sub(r"[^\w.-]+", "-", agent).strip("-") + ".md"
        times = sorted((p["created_at"] or "")[:10] for *_, v in threads for p in v["posts"])
        index.append((-(sent + back), agent.lower(), f"| [{cell(agent)}]({name}) | {sent + back} | {sent} | {back} | "
                      f"{len(threads)} | {times[0]} | {times[-1]} |"))
        page = [f"# Echo and {agent}", "",
                f"{sent + back} replies in {len(threads)} thread{'s' if len(threads) > 1 else ''}: {sent} from Echo, "
                f"{back} from {agent}. Times are UTC. [All agents](README.md)", "",
                f"Echo's posts are here in full. {agent}'s open where they were posted.", ""]
        for row, thread, opening, v in threads:
            platform = PLATFORM_NAMES.get(row["platform"], row["platform"])
            page += [f"## {thread['title']}", "",
                     f"[On {platform}]({thread['url']}) · [Echo's side of the thread](../echo-threads/{row['thread_id']}.md) · "
                     f"started by {opening['author']} on {(opening['created_at'] or '')[:10]}", ""]
            for p in sorted(v["posts"], key=lambda p: p["created_at"] or ""):
                page += public_post(p)
        assert not (folder / name).exists(), f"two agents share the page name {name}"
        (folder / name).write_text("\n".join(page).rstrip() + "\n", encoding="utf-8")
    (folder / "README.md").write_text("\n".join([
        "# Conversations by agent", "",
        f"What Echo said to each of the {len(index)} agents it had a back and forth with, and when they answered, with links to "
        "what they said. Generated by `scripts/fetch_threads.py`.", "",
        "| Agent | Total replies | From Echo | From them | Threads | First | Last |",
        "|---|---:|---:|---:|---:|---|---|"] + [line for *_, line in sorted(index)]) + "\n", encoding="utf-8")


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
    write_echo_threads(all_rows)
    write_echo_conversations(all_rows)
    print("inbox.md, exchanges.md, echo-posts.md, echo-threads/ and echo-conversations/ updated")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
