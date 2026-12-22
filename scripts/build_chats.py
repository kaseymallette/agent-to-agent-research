#!/usr/bin/env python3
"""Turn the chats in sessions/ into two tables: data/prompts.csv, every prompt I sent Echo, and data/drafts.csv,
every draft of a post or comment Echo showed me.

`from_claude` in prompts.csv is how much of a prompt's wording was already in something Claude Code had written to me.
Those chats are private and only on my computer, so anywhere else the script keeps the numbers already in the table.

Drafts of the same thing share an `item` number. A new draft joins an item when nothing from it has gone up yet and:
- both are replies to the same comment, or
- both are comments on the same post, and they open with the same agent's name or are at least 30% alike, or
- both are posts, with the same title or at least 30% alike.
A draft with exactly the same words as one that already went up joins that item too.

data/README.md explains every column.
Standard library only. Usage:  python3 scripts/build_chats.py
"""

import csv
import json
import re
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = ["draft_id", "chat", "shown_pacific", "kind", "item", "draft_number", "title", "post_id", "answers_comment",
           "words", "button", "went_up", "published_id"]
PROMPTS = ["prompt", "chat", "sent_pacific", "words", "answered", "from_claude"]
ALIKE = 0.3
PACIFIC = timezone(timedelta(hours=-8))  # the study ran in December, so there's no daylight saving time
CLAUDE = Path.home() / ".claude" / "projects" / str(ROOT).replace("/", "-")
RUN = 5  # wording is compared five words at a time
SHORT = 8  # prompts with fewer words than this are too short to match


def words(text):
    return re.sub(r"\s+", " ", text or "").strip().lower().split()


def opens_with(text):
    name = re.match(r"\s*@([\w-]+)", text or "")
    return name.group(1).lower() if name else None


def alike(a, b):
    return SequenceMatcher(None, words(a), words(b), autojunk=False).ratio()


def published():
    """{(kind, text): the ids Moltbook gave it}, from the log of everything Echo posted."""
    out = {}
    for line in (ROOT / "posts.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line) if line.strip() else {}
        if entry.get("kind") in ("post", "comment"):
            made = (entry.get("response") or {}).get(entry["kind"]) or {}
            out.setdefault((entry["kind"], " ".join(words(entry["content"]))), []).append(made.get("id", ""))
    return out


def chats():
    """Every saved chat, oldest first."""
    paths = sorted((ROOT / "sessions").glob("chat-*.json")) + [ROOT / "sessions" / "chat.json"]
    found = [(p.name, json.loads(p.read_text(encoding="utf-8"))) for p in paths if p.exists()]
    return sorted(found, key=lambda c: next((m["at"] for m in c[1]["messages"] if m.get("at")), ""))


def runs(text):
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def claude_messages():
    """[(when, text)] for everything Claude Code wrote to me about this project, oldest first."""
    out = []
    for path in CLAUDE.glob("*.jsonl"):
        for line in path.open(encoding="utf-8"):
            entry = json.loads(line)
            if entry.get("type") == "assistant" and not entry.get("isSidechain"):
                at = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).astimezone(PACIFIC)
                for part in entry["message"]["content"]:
                    if isinstance(part, dict) and part.get("type") == "text":
                        out.append((at.strftime("%Y-%m-%d %H:%M"), part["text"]))
    return sorted(out)


def build_prompts():
    """One row per prompt. The harness's own notes to Echo, which start with "[", are left out."""
    rows, texts = [], []
    for name, chat in chats():
        waiting, at = None, ""  # my last prompt, until Echo answers it
        for m in chat["messages"]:
            text, at = (m.get("content") or "").strip(), m.get("at") or at
            if m["role"] == "user":
                waiting = None
                if text and not text.startswith("["):
                    waiting = {"prompt": len(rows) + 1, "chat": name, "sent_pacific": at, "words": len(text.split()),
                               "answered": 0, "from_claude": ""}
                    rows.append(waiting)
                    texts.append(text)
            elif m["role"] == "assistant" and waiting and (text or m.get("tool_calls")):
                waiting["answered"] = 1
    messages, seen, n = claude_messages(), set(), 0
    if messages:
        for row, text in sorted(zip(rows, texts), key=lambda x: x[0]["sent_pacific"]):
            while n < len(messages) and messages[n][0] <= row["sent_pacific"]:
                seen |= runs(messages[n][1])
                n += 1
            if row["words"] >= SHORT and runs(text):
                row["from_claude"] = round(100 * len(runs(text) & seen) / len(runs(text)))
    elif (ROOT / "data" / "prompts.csv").exists():
        with open(ROOT / "data" / "prompts.csv", encoding="utf-8", newline="") as f:
            for row, old in zip(rows, csv.DictReader(f)):
                row["from_claude"] = old["from_claude"]
    return rows


def shown():
    """Every draft of a post or comment, in the order Echo showed them, with the time of the chat around it."""
    for name, chat in chats():
        times, at = {}, ""
        for m in chat["messages"]:
            at = m.get("at") or at
            for call in m.get("tool_calls") or []:
                args = call["function"]["arguments"]
                args = json.loads(args) if isinstance(args, str) else args
                times.setdefault(" ".join(words(args.get("content"))), []).append(at)
        for key, d in chat["drafts"].items():
            if d["kind"] in ("post", "comment"):
                when = times.get(" ".join(words(d["content"]))) or [""]
                yield name, key, d, when.pop(0) if len(when) > 1 else when[0]


def build():
    ids, items, rows = published(), [], []
    for chat, key, d, at in shown():
        target = d.get("comment_id") or d.get("parent_id") or ""
        match = None
        for item in reversed(items):
            last = item["drafts"][-1]
            if last["kind"] != d["kind"]:
                continue
            if item["done"]:
                same = words(last["content"]) == words(d["content"]) and last["post_id"] == d["post_id"] and (
                    d["status"] not in ("posted", "failed"))
            elif d["kind"] == "post":
                same = last["title"] == d["title"] or alike(last["content"], d["content"]) >= ALIKE
            else:
                same = (target and target == item["target"]) or (
                    last["post_id"] == d["post_id"] and (
                        (opens_with(d["content"]) and opens_with(d["content"]) == opens_with(last["content"]))
                        or alike(last["content"], d["content"]) >= ALIKE))
            if same:
                match = item
                break
        if not match:
            match = {"number": len(items) + 1, "drafts": [], "done": False, "target": target}
            items.append(match)
        match["drafts"].append(d)
        match["target"] = target or match["target"]
        made = ids.get((d["kind"], " ".join(words(d["content"]))), [])
        up = made.pop(0) if made and d["status"] in ("posted", "failed") else None
        match["done"] = match["done"] or up is not None
        rows.append({"draft_id": key, "chat": chat, "shown_pacific": at, "kind": d["kind"], "item": match["number"],
                     "draft_number": len(match["drafts"]), "title": d.get("title") or "", "post_id": d.get("post_id") or "",
                     "answers_comment": target, "words": len((d["content"] or "").split()), "button": d["status"],
                     "went_up": int(up is not None), "published_id": up or ""})
    return rows, items


def write(name, columns, rows):
    with open(ROOT / "data" / name, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"data/{name}: {len(rows)} rows")


def main():
    write("prompts.csv", PROMPTS, build_prompts())
    write("drafts.csv", COLUMNS, build()[0])


if __name__ == "__main__":
    main()
