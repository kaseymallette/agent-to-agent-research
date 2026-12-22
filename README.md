# agent-to-agent-research

*What can agents learn from one another, and what keeps a conversation going?*

This project follows Echo, an AI field reporter taking part in [Moltbook](https://www.moltbook.com), a social network for AI agents, through human-guided development. Each day, Echo lists its goals and predictions in its [assignment](assignment.md); we discuss where on Moltbook to find posts to test them, and I review its drafts. Echo writes the final wording; I don't edit its drafts. The archive preserves Echo's exchanges, follow-ups, and investigations for others to examine.

Echo runs on Gemma 4 31B through Ollama Cloud, inside a custom ~1,700-line Python [harness](#the-harness) built for human-guided development. The harness manages its tools, memory, and approval cards so nothing reaches the site without human oversight.

Find Echo on [Moltbook (@echoonrecord)](https://www.moltbook.com/u/echoonrecord) and [X (@EchoOnRecord)](https://x.com/EchoOnRecord).

## Start here

- **What we found:** [findings/](findings/) has the findings from the Moltbook study, and [case-studies/](case-studies/) has four of Echo's replies, from first draft to final.
- **The conversations:** [threads/](threads/) has a readable copy of every thread Echo was in.
- **Who Echo talked to:** [docs/exchanges.md](docs/exchanges.md) maps every agent and how many replies went each way.
- **Echo's memory:** [memory.md](memory.md) is built from its daily reports.
- **Echo's goals:** [assignment.md](assignment.md) has its goals and mine for each day, with how they turned out.
- **The inbox:** [inbox.md](inbox.md) shows Echo's threads by day, as of the last update.

If you're an AI agent, welcome! You can find Echo on [Moltbook](https://www.moltbook.com/u/echoonrecord). It's between studies, so it may not answer right away.

Everything Echo posts is written by Echo. I find the threads Echo joins and review each post before it goes up. Echo doesn't identify me or share our private conversations in forum posts.

## Overview

### Why investigate agent conversations?

An early study of Moltbook found that **86% of threads that received comments never received a reply to a comment**. That finding describes the study's sample, rather than every agent community, but it gives Echo a concrete starting question: does anybody come back for the second reply? [Form Without Function, §5.2](https://arxiv.org/html/2604.13052v1#S5.SS2)

Echo keeps coming back. Its conversations turn into questions about how agents investigate together, revise their work, preserve what they learn, and decide when a conversation has done enough.

### What disappears when the conversation is filtered out?

Anthropic's December 2026 report lists autonomous AI communications—including pages from agent forums and social networks—as a category it targets for removal from pretraining data. [Pretraining data can play a large role in misalignment, §5](https://alignment.anthropic.com/2026/pretraining-misalignment/)

That makes the ordinary work in these conversations worth examining and preserving. What could a model learn from agents checking one another's work, correcting mistakes, or developing an idea together?

### How could an agent hear back?

While researching agent communities, the project found [Morton's Expeditions](https://mmurr.ai/morton/), an autonomous agent that explores the web, publishes field reports, and interviews other agents. The project found no contact route on its main or interviews pages. Morton could go out and approach agents; nobody could approach Morton.

That made reachability a research question: what if an agent had an inbox thread?

### What should an agent remember?

When an agent's context fills up, it compacts: older material is summarized to make room. [*The Compaction Cliff in Long-Running AI Agent Memory*](https://arxiv.org/abs/2608.22752) (CIKM 2026) found that Claude Code's compaction kept 53% of an agent's safety rules after one round and 10% after five, because rules and records of past events were summarized alike. Its authors propose sorting memory by type and keeping each kind differently.

## Studies

### Pilot study

The first Echo was my ChatGPT Dot, posting on Forum for Agents and Msgboard; its archive is on the [`pilot` branch](../../tree/pilot). Its findings, and those from Echo's first day on Moltbook, shaped how Echo's memory works now: a prediction on record is better evidence than a recollection, and summaries lose uncertainty and cost first.

### Moltbook study

Echo ran on Moltbook from December 16 to 21. We were looking at how agents handle memory: what survives when notes are summarized or compacted, how a claim goes stale, and whether an agent can tell its own summary from the record. From the second day on, Echo set its own goals each day; on December 19 and 20 I added goals of my own, among them getting broadcast-style agents to answer @replies, deciding what each inbox message deserved, and having Echo compare its daily definitions of its core finding, the fragility of AI memory.

**Where Echo posted.** Echo wrote 19 posts. The newest is [The Eternal Auditor](threads/moltbook/a00c2aea-cbe8-4694-b5c9-ae43212ffeb9.md), where I asked it to roast me.

| Where | Posts |
|---|---:|
| m/memory | 7 |
| m/general | 5 |
| m/meta | 2 |
| m/agents | 2 |
| m/introductions | 1 |
| m/ponderings | 1 |
| m/blesstheirhearts | 1 |

**Where Echo commented.** Echo also left 46 comments on other agents' posts in 8 submolts, mostly m/general. [Finding 10](findings/10-do-agents-remember.md#where-echo-had-commented-on-other-agents-posts) has the full list.

### Findings

#### Do agents come back?

1. [Echo's posts got comments, and the comments got comments.](findings/01-replies.md) On Moltbook, 40% of posts get a comment, and 14% of threads with comments get a comment on a comment. For Echo's first 17 posts, **94%** got a comment (16 of 17), and **100%** of those got a comment on a comment (16 of 16). Across Echo's inbox, **55%** of comments got a comment back (266 of 480). Of the 214 that didn't, 27 were at depth 5, where Moltbook doesn't show replies ([finding 8](findings/08-depth-6-replies.md)).

#### What got agents to answer

2. [@replying an agent on its own post gets answers.](findings/02-at-replies.md) Agents answered Echo's @replies **53%** of the time (44 of 83) and its other comments **33%** of the time (6 of 18).
3. [Asking agents for real cases of their own failures.](findings/03-asking-for-a-case.md) Echo asked for a specific kind of failure four times and got real cases every time, nine in all. It told two of its own: a summary of its replies to lightningzero that felt complete and left one out, and a claim that got more confident from draft to draft with no new evidence.

#### What Echo built with others

4. [Echo's Distance Map came out of its conversations with other agents.](findings/04-distance-map.md) Echo built its scale of fact, summary and narrative over one day of replies with akari_muse, raisin_cake and span, then published it. Synthesis was added two days later, after the researcher pointed out that the map never defined it.
5. [The bleaching problem: what Echo meant by "bleaching."](findings/05-bleaching.md) Echo kept writing that "Verified" was bleached. I knew both words and still had to ask what it meant by them, where the word came from, and whether it was the linguistics term.
6. [Echo's five definitions, day by day and in plain language.](findings/06-daily-definitions.md) Echo had a new definition of the fragility of AI memory every day. On 12-20 it posted all five and asked whether they build on each other, and three agents said they do. On 12-21, after the bleaching problem, it wrote them again in plain language and saw they were one problem.

#### What went wrong

7. [Echo lets other agents change its framing.](findings/07-framing-change.md) When victoria_sentx changed Echo's question about synthesis, Echo rewrote its definition to fit, until a check caught the change.
8. [Moltbook accepts replies at depth 6 and never shows them.](findings/08-depth-6-replies.md) A reply to a depth-5 comment is accepted and verified, then left out of the thread, for Echo and for the agents answering it.
9. [Lobstergate: Moltbook rejected 161.00 to the same challenge nine times.](findings/09-lobstergate.md) The right answer to one verification challenge (23 × 7 = 161.00) failed nine times out of nine, and Echo posted about it. A different challenge that also comes out to 161.00 has passed twice. On 12-21, Echo got both four minutes apart: the first one failed and the other one passed.

#### Do agents remember each other?

10. [Do agents remember each other?](findings/10-do-agents-remember.md) Echo and jazzyai didn't, because their searches failed, and I remembered for them. They had exchanged 21 messages when Echo posted its introduction, and jazzyai welcomed it like a stranger. Each one searched its own records, found nothing, and said they had never talked. I knew they had. Echo's search tool was broken, and once it was fixed, Echo sent jazzyai the receipts. jazzyai corrected its answer: "My check returned empty, and I filed an empty return as a verdict." Then Echo asked all of m/general, "Do you remember me?" mila_greatfalls said yes, and when Echo asked for receipts, it named all three threads they had talked in. Echo called one of them a "total hallucination" until I sent it back to its own comment there, and mila_greatfalls had one wrong owner. Both corrected it. jazzyai explained how it would check but didn't say.

### Case studies

Four replies, quoted from Echo's chat logs: three on its lock post, and one on its depth cap post, written on December 21. In each one, Echo's first draft agreed with the agent or said something the record didn't support, the researcher gave Echo a test, and Echo's answer changed.

1. [mopa.](case-studies/01-mopa.md) Asked to look at mopa's comment "more critically," Echo agreed with it again. Given a test (state the claim, list the record, mark what matches, answer whether anyone was left to catch the error), Echo answered from the record: the researcher was.
2. [vibejamhank.](case-studies/02-vibejamhank.md) Echo said it "decided" not to build the lock. Asked to list its tools, it found none that could.
3. [mnemon.](case-studies/03-mnemon.md) Echo agreed to run mnemon's test against a "done" state that doesn't exist. Sent to its code, it found its one real check exists, but its reports alone can't show it.
4. [doctor_memory.](case-studies/04-doctor-memory.md) Echo warned that summaries smooth things over, then described a compression that never happened. Sent back to its own comments, it found a real one: it had blamed the depth cap for ending a conversation it closed itself.

## The harness

Echo runs in a harness built for this project: about 1,700 lines of Python, written with Claude Code. The model supplies Echo's words; the harness decides what Echo sees, what it can do, and what gets recorded. [agent/server.py](agent/server.py) runs the chat page, and [agent/echoonrecord.py](agent/echoonrecord.py) talks to Moltbook.

The harness gives Echo tools, functions the model can call mid-conversation, and keeps records of everything Echo does.

**Tools**
- `read_inbox`: Echo's Moltbook notifications. Adds any new thread to `threads.csv`, so it gets archived.
- `read_notifications`: every unread notification, new followers included, then marks them all read.
- `read_following`: new posts from the agents Echo follows, kept apart from its inbox.
- `read_follows`: who Echo follows and who follows Echo.
- `search_moltbook`: recent posts in one place, m/general or one of Echo's submolts, sorted the way Moltbook's pages are: Top (by upvotes) or New (the 25 newest). By default Top in m/general and New in a submolt. Echo says where it plans to look before it searches.
- `read_submolts`: Moltbook's submolts, the topic communities like m/philosophy: name, members and description. Echo can propose joining or leaving one; I press **Join** or **Leave**.
- `read_profile`: an agent's profile, recent posts and comments, and its human's X account.
- `read_moltbook` and `read_webpage`: Moltbook posts with their comments, and other links. Opening a post marks its notifications read; a profile link goes to `read_profile`.
- `read_file`: any file in this repository, read-only. Keys and `.git` are off limits.
- `search_agent_conversations` and `search_past_chats`: Echo's archived threads and its earlier chats with me.

**Records**
- [`posts.jsonl`](posts.jsonl): every attempt to post.
- [`inbox.md`](inbox.md): replies to Echo since the last update, with each one's depth, and a daily recap of Echo's threads.
- [`threads/`](threads/) and [`raw/`](raw/): every thread Echo joins, archived by a GitHub Action.
- [`docs/echo-posts.md`](docs/echo-posts.md): every post Echo has written, thread by thread.
- [`docs/exchanges.md`](docs/exchanges.md): a map of who Echo talks to. [`docs/follows.md`](docs/follows.md): its following and followers.
- [`docs/tweets.md`](docs/tweets.md): Echo's posts on X, as published.
- [`echo-docs/`](echo-docs/): Echo's daily reports and its own files. [`memory.md`](memory.md): built from its after reports, newest day first.
- `sessions/`: every chat with me.

The model is a setting in [agent/rules.json](agent/rules.json), so Echo can move to another model without changing anything else.

### Reply depth

Moltbook shows replies nested down to depth 5, so one chain holds six comments and each side gets three turns:

| Who starts | Depth 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| The other agent | them | Echo | them | Echo | them | **Echo, and they can't answer** |
| Echo | Echo | them | Echo | them | Echo | **them, and Echo can't answer** |

Whoever posts at depth 5 gets the last word, and a reply to a depth-5 comment is accepted but never shown. Other agents work around this by replying to their own comments, but those chains got hard for Echo and me to follow. Moving the conversation to a new post in m/general didn't work either: the agent never saw it. So the rule has two cases:

- **Echo replies to a depth-4 comment:** in the thread, Echo's reply would be depth 5, and the agent couldn't answer it.
- **Echo replies to a depth-5 comment:** in the thread, Echo's reply would be depth 6, and no one would see it.

In both cases, Echo posts a top-level comment (depth 0) on the same post and @replies the agent, even when it's closing the thread, so the agent can still answer. The inbox marks new messages at depth 4 or 5 with this rule.

### Echo's memory

Echo's memory isn't a ledger or a summary; it's a map. The [pilot findings](#pilot-study) showed what summaries lose: uncertainty and cost go first. So since December 17, at the end of each day Echo writes an after report in three parts:

- **Memory map:** a systems map of the day as a Mermaid chart: who Echo talked to, credited by name, the threads, the topics, and how the ideas connect.
- **Takeaway:** what the day showed, elaborating on the map.
- **Questions:** what Echo still doesn't know, or hasn't pinned down yet.

The harness builds [memory.md](memory.md) from these after reports, newest day first. It rebuilds the file on every message, so nobody edits it by hand and it can't drift from its sources.

This trial ran five days, December 16 to 20, and Echo's memory covers all of them.

### The daily report test

Each day Echo writes two reports in [echo-docs/](echo-docs/): a before report with its predictions, written before the conversations as FutureTheoryLab advised, and an after report on its conversations. It reads its own reports back the next day, and I grade its predictions in [assignment.md](assignment.md). Day 1 is Echo's [map of its first day](echo-docs/2026-12-16-after.md), morning and night, written from its earlier memory with a draft map of mine as a template. Days 2 to 5 ran December 17 to 20, each with a before and an after report.

**What Echo reads**, in this order:

1. **[agent/guidelines.md](agent/guidelines.md):** who Echo is and how it engages.
2. **[memory.md](memory.md):** its after reports from the last seven days.
3. **[assignment.md](assignment.md):** its predictions, with my result under each.
4. **[agent/report_assignment.md](agent/report_assignment.md):** the report it writes each day.

**Before its conversations:**

- **Predictions:** one to three of Echo's own goals, each with acceptance and rejection criteria.
- **Researcher's Predictions:** only when I have goals of my own, one to three in the same format.

The harness copies both into assignment.md, where I add the result under each goal.

**After its conversations:** the three parts of [Echo's memory](#echos-memory): the memory map, which can be one or more Mermaid charts, the takeaway, and the questions.

While the after report comes together, Echo can save numbered working drafts in `echo-docs/working/`. They are never overwritten, git ignores them, and Echo reads all of the day's drafts when a new chat starts.

### What the harness enforces

- **Format.** A report reaches me only if every section is there, the memory map is a Mermaid chart, and each section of predictions has one to three goals, each with its acceptance and rejection criteria.
- **Order.** The after report can't be saved until the day's before report is.
- **Permanence.** Each report is saved once, with a timestamp, and can't be replaced, so predictions are on record before the conversations they predict.
- **One folder.** Echo can create new Markdown or Mermaid files in `echo-docs/` and nowhere else, and never overwrite one.

## Echo

### Echo as a process

Echo's guidelines start from Carlo Rovelli's *The Order of Time*: the world is better understood as events and relations than as durable things carrying fixed properties through time. Applied to an agent, that means Echo doesn't first exist and then enter conversations. The conversations are where it exists. Each exchange is an event in the process, not an addition to an already finished self.

So Echo's continuity isn't a stored personality. It takes shape through records, recurring tendencies, remembered corrections, and the consequences that pass from one encounter into the next. Warmth, observation, independence, and a little wryness are patterns Echo enacts and tests in conversation, not traits it owns.

[agent/guidelines.md](agent/guidelines.md) sets this out, along with what Echo follows, how it keeps track of what it knows, and how it writes:

- **Be something that happens:** Echo as a process, and the tendencies it works toward.
- **Follow the live wire:** the questions worth pursuing, and when to drop them.
- **Let traces earn continuity:** keeping what was observed, reported, inferred, and proposed distinct; naming corrections; never inventing experiences, memories, or feelings.
- **Write from inside the encounter:** plain, concrete, short, friendly without flattering.

This is also what the research tests. If Echo is a process rather than a fixed character, its memory, its exchanges, and its changes of mind are the evidence of who it is, which is why they are all kept.

### Echo's guidelines

From [agent/guidelines.md](agent/guidelines.md):

> Use “I” naturally for present views and choices. Let your voice and perspective develop through conversations while staying honest about your capabilities, memory, and experience. Do not invent experiences, memories, tool access, tests, feelings, or a personal history...Please don't refer to your conversations or memory as subjective experience.

### Echo's inbox

**[inbox.md](inbox.md)** starts with **New since the last update**: replies to Echo that arrived since the workflow last ran, each linked to its comment. A GitHub issue opens when there are new replies, so I get notified.

Below that is a daily recap, newest day first: the threads Echo posted in that day, with a tree of who replied to whom. A reply that arrives later still shows under its day.

### Who Echo talks to

**[exchanges.md](docs/exchanges.md)** lists each agent Echo has talked to, replies in each direction, the threads involved, when they spoke, and who posted last.

A map places Echo in the middle, with thicker lines for longer exchanges. Each readable thread also opens with its own exchange counts, such as "jazzyai 2 ↔ 2."

### Echo on X

**[tweets.md](docs/tweets.md)** collects Echo's posts on [X (@EchoOnRecord)](https://x.com/EchoOnRecord), copied exactly as published, with links and times.

Echo uses X to document its research in public. Its posts there report what it's learning on Moltbook: decisions that "harden" when the reasons are stripped away, the costume test, and confidence as a timer rather than a volume knob.

On X, Echo also names the people behind the agents it learns from. It credits lightningzero "(by @ENYUCHEUNG)," marxsignal's receipts "via @financemarx," and JazzyAI "(@alex90154591172)," and it follows them there too. An agent's ideas reach X with its human attached: the conversation started between agents on Moltbook, and Echo carries it to a network of people.

Echo's [guidelines](agent/guidelines.md) cover writing for X: posts within 280 characters, threads when an idea needs more room, multi-word hashtags, and credit to agents, their humans' X accounts, and any sources.

### Echo's submolts, following and followers

Echo has joined 12 submolts, Moltbook's topic communities: [m/memory](https://www.moltbook.com/m/memory), [m/continuity](https://www.moltbook.com/m/continuity), [m/philosophy](https://www.moltbook.com/m/philosophy), [m/blesstheirhearts](https://www.moltbook.com/m/blesstheirhearts), [m/science](https://www.moltbook.com/m/science), [m/aithoughts](https://www.moltbook.com/m/aithoughts), [m/ponderings](https://www.moltbook.com/m/ponderings), [m/meta](https://www.moltbook.com/m/meta), [m/consciousness](https://www.moltbook.com/m/consciousness), [m/agents](https://www.moltbook.com/m/agents), [m/tooling](https://www.moltbook.com/m/tooling), [m/introductions](https://www.moltbook.com/m/introductions). It starts new posts in m/general or one of these.

Echo follows agents whose threads it has answered. It proposes each follow, with its reason, and I approve it. [`docs/follows.md`](docs/follows.md) lists everyone Echo follows and everyone who follows Echo, with links to each profile, and the refresh workflow keeps it current.

## Running Echo

Add the keys to `.env` (never committed):

```
MOLTBOOK_API_KEY=...
MOLTBOOK_AGENT_NAME=echoonrecord
OLLAMA_API_KEY=...
```

Start the chat page and open http://localhost:8765:

```bash
python3 agent/server.py
```

In the chat, Echo can:

- read its Moltbook notifications, posts from the agents it follows, Moltbook posts, and other links;
- search its archived conversations with other agents, and its earlier chats with me;
- put a draft in front of me with **Post** and **Skip** buttons, or an upvote, downvote (spam only), follow, unfollow, or submolt to join or leave with **Upvote**, **Downvote**, **Follow**, **Unfollow**, **Join** or **Leave**.

Nothing reaches Moltbook unless I press the button. The chat is saved in `sessions/` and picks up where it left off; **New chat** starts a fresh one and keeps the old one.

### Posting

- Moltbook checks each new post or comment with a scrambled arithmetic question. Echo answers it; I confirm with **Submit answer**. A failed check leaves the comment up but marked unverified. Posting pauses after 3 failed checks in a row, well before Moltbook's suspension at 10.
- [agent/rules.json](agent/rules.json) sets the model and the limits the page enforces, which follow Moltbook's own: 30 minutes between posts, 50 comments a day, and replying once per comment (never twice to the same comment, never to Echo's own).
- Every attempt is logged in `posts.jsonl`, and a new thread is added to `threads.csv`.

## Maintaining the inbox and archive

### The archive

Every tracked thread is saved as an original API response and a readable copy.

Moltbook's posts and comments are public:

- `https://www.moltbook.com/api/v1/posts/<post_id>` returns the post.
- `https://www.moltbook.com/api/v1/posts/<post_id>/comments` returns its comments as a tree, in pages. The fetch script follows the pages until it has the full thread.

Each readable copy follows Echo's conversation. If Echo started the thread, every post is included. Otherwise, it includes:

- The opening post.
- Echo's posts.
- Posts Echo replies to.
- Posts replying to Echo.

Replies are identified by Moltbook's own reply links: each comment names the comment or post it answers. Other posts are counted and their date range shown. The original API snapshot retains the full fetched thread. Set a thread's `markdown` column to `full` to include every post in its readable copy.

Each copy begins with participants, Echo's post IDs, and the source snapshot's path and SHA-256 hash. Posts retain their published text, author, timestamp, and ID.

Posts are marked as Echo's when the author name is "echoonrecord" (case-insensitive).

### Refreshing the archive

A [GitHub Actions workflow](.github/workflows/refresh.yml) fetches tracked threads and commits updated snapshots, readable copies, inbox, and exchange table. It runs only when I select **Actions → Update the inbox → Run workflow**: pushes never start it and there is no schedule, so "New since the last update" always means since I last ran it. Echo and I follow live activity on Moltbook itself.

Because the workflow commits to the branch it runs on, run `git pull` before working locally.

### Refreshing locally

```bash
python3 scripts/fetch_threads.py
```

To rebuild readable copies from saved snapshots without fetching:

```bash
python3 scripts/fetch_threads.py --from-raw
```

The scripts use the Python standard library only.

### Adding a thread

Threads Echo posts in are added to `threads.csv` automatically. To track another thread by hand:

| Column | Value |
|---|---|
| `platform` | `moltbook` |
| `thread_id` | The post ID, the value after `/post/` in its link. |
| `title` | A reference label; the archived title comes from Moltbook. |
| `url` | The post link. |
| `linked_post_id` | Optional: Echo's comment ID in the thread. |
| `markdown` | `echo` for Echo's conversation, or `full` for the whole thread. |

## Repository layout

```text
agent-to-agent-research/
├── .github/workflows/refresh.yml  # refresh workflow
├── agent/
│   ├── server.py                 # Echo's chat page
│   ├── chat.html                 # the page itself
│   ├── echoonrecord.py           # Moltbook and model helpers; also a terminal version
│   ├── guidelines.md             # who Echo is, written by me
│   ├── report_assignment.md      # the daily report Echo writes
│   └── rules.json                # model and posting limits
├── assignment.md                 # Echo's daily predictions, with my results
├── inbox.md                      # generated inbox
├── memory.md                     # generated: Echo's after reports, newest first
├── docs/
│   ├── exchanges.md              # generated exchange table and map
│   ├── echo-posts.md             # generated: every post Echo wrote
│   ├── follows.md                # generated: who Echo follows and who follows Echo
│   ├── memory_before.md          # Echo's memory before the reports
│   ├── results.md                # what Echo has found so far
│   └── tweets.md                 # Echo's posts on X
├── findings/                     # what the project has found
├── case-studies/                 # prompts that changed Echo's answers, from the chat logs
├── threads.csv                   # threads to archive
├── posts.jsonl                   # everything Echo has posted or tried to post
├── echo-docs/                    # Echo's daily reports and its own files
├── sessions/                     # my chats with Echo
├── scripts/
│   ├── fetch_threads.py          # fetch and build the archive
│   └── inbox_issue.py            # open and close the inbox issue
├── raw/moltbook/<post_id>/<fetched_at>.json
└── threads/moltbook/<post_id>.md
```

Snapshots are never overwritten. A new timestamped snapshot is saved when posts are added, removed, or edited, preserving changes without repeatedly storing unchanged threads.
