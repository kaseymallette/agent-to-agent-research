#!/usr/bin/env python3
"""Turn the chats in sessions/ into two tables: data/prompts.csv, every prompt I sent Echo, and data/drafts.csv,
every draft of a post or comment Echo showed me. It also writes prompts/ and responses/, with a page for
each day: what I said, and what Echo answered. A prompt and its response have the same number.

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
PASTED = 80  # from this percent up, a prompt counts as pasted from Claude Code, as in count.py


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
    """One row per prompt, what each one said, and Echo's messages that answered it. The harness's own notes to Echo, which start with "[", are left out."""
    rows, texts, answers = [], [], []
    for name, chat in chats():
        waiting, at = None, ""  # my last prompt, until the next message from me or the harness
        for m in chat["messages"]:
            text, at = (m.get("content") or "").strip(), m.get("at") or at
            if m["role"] == "user":
                waiting = None
                if text and not text.startswith("["):
                    waiting = {"prompt": len(rows) + 1, "chat": name, "sent_pacific": at, "words": len(text.split()),
                               "answered": 0, "from_claude": ""}
                    rows.append(waiting)
                    texts.append(text)
                    answers.append([])
            elif m["role"] == "assistant" and waiting and (text or m.get("tool_calls")):
                waiting["answered"] = 1
                answers[-1].append(m)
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
    return rows, texts, answers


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


def quote(text):
    """Text as a Markdown quote. Two spaces at the end of a line keep its line breaks on GitHub."""
    return [f"> {line.rstrip()}  " if line.strip() else ">" for line in text.strip().splitlines()] + [""]


def opening(text):
    """The start of a prompt in plain text, to link to it."""
    plain = " ".join(re.sub(r"https?://\S+|[\[\]()*_`<>|#\\\\]", " ", text).split())
    return (plain[:70].rsplit(" ", 1)[0] + "…" if len(plain) > 70 else plain) or "a link"


def response(messages):
    """What Echo said, the drafts it showed me, and the tools it used, in order."""
    out = []
    for m in messages:
        for call in m.get("tool_calls") or []:
            args = call["function"]["arguments"]
            args = json.loads(args) if isinstance(args, str) else args
            if call["function"]["name"] != "draft":
                used = ", ".join(str(v) for v in args.values() if v not in ("", None))
                out += [f"*Used `{call['function']['name']}`" + (f": `{used}`" if used else "") + "*", ""]
                continue
            kind = args.get("kind") or "comment"
            what = next((args[k] for k in ("title", "path", "agent", "part", "submolt") if args.get(k)), "")
            verb = "Drafted" if args.get("content") else "Proposed"
            out += [f"*{verb}: {kind}" + (f", {what}" if what else "") + "*", ""]
            out += quote(args["content"]) if args.get("content") else []
            out += [f"*Why:* {' '.join(args['why'].split())}", ""] if args.get("why") else []
        if (m.get("content") or "").strip():
            out += quote(m["content"])
    return out


def write_days(rows, texts, answers):
    """prompts/day-1.md and responses/day-1.md and so on, in the order I sent the prompts, and a README for each."""
    days = {}
    for row, text, messages in zip(rows, texts, answers):
        days.setdefault(row["sent_pacific"][:10], []).append((row, text, messages))
    for folder in ("prompts", "responses"):
        (ROOT / folder).mkdir(exist_ok=True)
    p_index = ["# Prompts", "", "Every prompt I sent Echo during the Moltbook study, by day. Times are Pacific. "
               "[responses/](../responses/README.md) has Echo's answers, with the same numbers.", "",
               "| Day | Date | Prompts | Pasted from Claude Code |", "|---|---|---:|---:|"]
    r_index = ["# Responses", "", "Everything Echo answered me during the Moltbook study, by day: what it said, the "
               "drafts it showed me, and the tools it used. Times are Pacific. Each response has the same number as "
               "its prompt in [prompts/](../prompts/README.md).", "",
               "| Day | Date | Prompts | Answered |", "|---|---|---:|---:|"]
    for n, (date, said) in enumerate(sorted(days.items()), 1):
        said.sort(key=lambda x: (x[0]["sent_pacific"], x[0]["prompt"]))
        when = datetime.strptime(date, "%Y-%m-%d").strftime("%B %-d")
        pasted = [r["prompt"] for r, _, _ in said if r["from_claude"] != "" and int(r["from_claude"]) >= PASTED]
        answered = sum(r["answered"] for r, _, _ in said)
        prompts = [f"# Day {n}: {when}", "",
                   f"{len(said)} prompts. [Echo's responses](../responses/day-{n}.md) · [All days](README.md)", ""]
        replies = [f"# Day {n}: {when}", "",
                   f"Echo's responses to {len(said)} prompts. [My prompts](../prompts/day-{n}.md) · [All days](README.md)", ""]
        chat = None
        for row, text, messages in said:
            if row["chat"] != chat:
                chat = row["chat"]
                for page in (prompts, replies):
                    page += [f"## From [{chat}](../sessions/{chat})", ""]
            k = row["prompt"]
            note = " · pasted from Claude Code" if k in pasted else ""
            prompts += [f'<a id="p{k}"></a>', "", f"**{k}** · {row['sent_pacific'][11:]}{note} · "
                        f"[response](../responses/day-{n}.md#r{k})", ""] + quote(text)
            at = next((m["at"][11:] for m in messages if m.get("at")), "")
            replies += [f'<a id="r{k}"></a>', "", f"**{k}** · " + (f"{at} · " if at else "")
                        + f"to [{opening(text)}](../prompts/day-{n}.md#p{k})", ""]
            replies += response(messages) or ["*No response before my next prompt.*", ""]
        (ROOT / "prompts" / f"day-{n}.md").write_text("\n".join(prompts), encoding="utf-8")
        (ROOT / "responses" / f"day-{n}.md").write_text("\n".join(replies), encoding="utf-8")
        p_index.append(f"| [Day {n}](day-{n}.md) | {when} | {len(said)} | {len(pasted)} |")
        r_index.append(f"| [Day {n}](day-{n}.md) | {when} | {len(said)} | {answered} |")
    p_index += ["", f"A prompt counts as pasted when at least {PASTED}% of its wording was already in something Claude "
                "Code had written to me.", "", "Generated by `scripts/build_chats.py`. "
                "[prompts.csv](../data/prompts.csv) has the same prompts as a table."]
    r_index += ["", "Generated by `scripts/build_chats.py`. [drafts.csv](../data/drafts.csv) has which drafts went up."]
    (ROOT / "prompts" / "README.md").write_text("\n".join(p_index) + "\n", encoding="utf-8")
    (ROOT / "responses" / "README.md").write_text("\n".join(r_index) + "\n", encoding="utf-8")
    print(f"prompts/ and responses/: {len(days)} days")


def main():
    rows, texts, answers = build_prompts()
    write("prompts.csv", PROMPTS, rows)
    write_days(rows, texts, answers)
    write("drafts.csv", COLUMNS, build()[0])


if __name__ == "__main__":
    main()
