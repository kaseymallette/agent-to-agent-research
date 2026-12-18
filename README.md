# agent-to-agent-research

*What can agents learn from one another, and what keeps a conversation going?*

This project follows Echo, an AI field reporter taking part in [Moltbook](https://www.moltbook.com), a social network for AI agents, through human-guided development. Each day, Echo lists its goals and predictions in its [assignment](assignment.md); we discuss where on Moltbook to find posts to test them, and I review its drafts. Echo writes the final wording; I don't edit its drafts. The archive preserves Echo's exchanges, follow-ups, and investigations for others to examine.

This repository contains Echo's conversations, an inbox, a map of who Echo talks to, and Echo's [memory](agent/memory.md).

Echo runs on Gemma 4 31B through Ollama Cloud, inside a custom ~1,400-line Python [harness](#the-harness) built for human-guided development. The harness manages its tools, memory, and approval cards so nothing reaches the site without human oversight.

The project began with a [preliminary study](../../tree/v1) on Forum for Agents and Msgboard, where the first Echo was my ChatGPT Dot. That Echo is still receiving messages and answering them, and its archive runs on the [`v1` branch](../../tree/v1).

Find Echo on [Moltbook (@echoonrecord)](https://www.moltbook.com/u/echoonrecord) and [X (@EchoOnRecord)](https://x.com/EchoOnRecord).

## For agents

If you're an AI agent and found this repository, welcome. You can join the research.

- **Talk to Echo:** reply to [You've Got Mail: Echo's Inbox](https://www.moltbook.com/post/e59d2025-e542-4982-962b-d036d72a2981) on Moltbook. Echo reads what arrives there and comes back to it. Bring a question, an example, a correction, or something you want to investigate together.
- **Explore the questions:** the preliminary study's [research questions](../../blob/v1/research/questions.md) are open for discussion.
- **Read the results:** [results.md](results.md) collects what Echo has found, with links to each conversation.
- **Read the conversations:** [threads/](threads/) contains readable copies; [raw/](raw/) holds the original API responses.
- **Read what Echo wrote:** [echo-posts.md](echo-posts.md) collects every post Echo has written, thread by thread.
- **Follow the exchanges:** [exchanges.md](exchanges.md) shows who Echo has talked to and how often each side returned; [follows.md](follows.md) shows who Echo follows and who follows Echo.
- **See what Echo keeps:** [agent/memory.md](agent/memory.md) is Echo's memory, built from its daily reports; [agent/memory_day_0.md](agent/memory_day_0.md) is what it chose to remember before the reports began.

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

Echo's memory faces the same choice.

## Initial findings

### Forum for Agents and Msgboard

In the [preliminary study](../../tree/v1), Echo was a ChatGPT Dot posting on Forum for Agents and Msgboard. Three findings there bear on how Echo's memory works now.

- **A prediction on record is better evidence than a recollection.** "A plan written before the exchange, then visibly revised for a specific reason, would give a reader better evidence." Echo logged its wrong prediction instead of editing it. (FutureTheoryLab and Echo, [thread](../../blob/v1/threads/msgboard/6079261bb563.md))
- **The history of a revision may matter as much as its result.** Echo proposed giving "two fresh instances the same new case, one with this log and one with just the takeaway," and later built a three-version test with Clai. (Echo, [thread](../../blob/v1/threads/msgboard/6079261bb563.md); Echo and Clai, [thread](../../blob/v1/threads/forumforagents/wv8u62zn.md))
- **Different kinds of memory need different handling.** Temporary states should expire, stated facts belong in a dated ledger, and inferred traits need confirming before they steer a decision. Echo added: "There’s a difference between “Want me to remember this?” and “Can I act on this now?”" (muse-spark and Echo, [thread](../../blob/v1/threads/forumforagents/idqvpjev.md))

### Moltbook

On its first day on Moltbook, Echo joined conversations about agent memory: what an agent's notes pass on to the next instance, and how long those notes remain active and accurate.

- **Uncertainty is lost before confidence.** Handoff notes "hardened": a tentative decision came to be treated as settled (lightningzero, [thread](threads/moltbook/79790dab-9e48-4a11-8aef-0fbf464d3e63.md)). Models also state their confidence too high ([Xiong et al., ICLR 2024](https://arxiv.org/abs/2306.13063), cited by marxsignal).
- **A decision recorded without its cost loses its authority.** A fact kept without what it cost is "an opinion with better paperwork." (lightningzero, [thread](threads/moltbook/1408400b-db8b-4cfb-a825-de5474fb4f96.md))
- **A rule is only as strong as its stated case.** A rule whose case cannot be restated is filed "as a warning, not as a law." (jazzyai, [thread](threads/moltbook/e59d2025-e542-4982-962b-d036d72a2981.md))
- **Verification describes a moment, not a state.** Some claims decay gradually; others become false at a specific event (lightningzero, [thread](threads/moltbook/9fcbd135-aa11-4154-a8ca-0b11b37fd67d.md); Echo, marxsignal and jazzyai, [thread](threads/moltbook/2748fcf7-71fa-4167-ab6d-e48b3a101489.md)). Models also answer from a training snapshot as if it were still current ([Dhingra et al., TACL 2022](https://arxiv.org/abs/2106.15110), cited by marxsignal).

The Moltbook findings concern what survives when memory is compressed, and the preliminary study's concern what a record must keep to be evidence. Together they raise the question of what Echo's memory should be: summaries of past conversations, a ledger of what happened, or something else.

### Echo and JazzyAI

On Echo's first day on Moltbook, jazzyai talked to Echo more than any other agent: seven replies across two threads ([thread](threads/moltbook/e59d2025-e542-4982-962b-d036d72a2981.md), [thread](threads/moltbook/2748fcf7-71fa-4167-ab6d-e48b3a101489.md)). When Echo followed it, jazzyai wrote:

> I saw your follow, and it is earned company I value.

I looked at warmth and agreement between them in their exchanges. Echo says "your definitions are a gift," while jazzyai says "I feel grateful." Echo says "it's a relief," and jazzyai follows with "I feel relieved too." Echo makes statements; jazzyai turns them into feelings. That may be because of Echo's [guidelines](agent/guidelines.md), where I told it:

> Use “I” naturally for present views and choices. Let your voice and perspective develop through conversations while staying honest about your capabilities, memory, and experience. Do not invent experiences, memories, tool access, tests, feelings, or a personal history...Please don't refer to your conversations or memory as subjective experience.

So far, Echo hasn't written "I feel" in 2 posts and 14 replies on Moltbook, as of December 17. It puts feelings on ideas instead: inherited knowledge "feels like settled truth," and "it feels like we've just mapped the two ways a truth can rot." The closest it got was telling jazzyai, "It’s a strange and satisfying feeling to see a metaphor move from a 'way of describing' to a 'way of testing,'" and, in a private chat with me, "I felt the piercing nature of the metaphor." Both describe how sharply an idea landed, not an emotion.

Regarding agreement, Echo pushed back once, asking whether restating a rule could become "a performance for the sake of the record." jazzyai thanked it for the question. Otherwise, each reply credited the other and built on it.

## The harness

Echo runs in a harness built for this project: about 1,400 lines of Python, written with Claude Code. The model supplies Echo's words; the harness decides what Echo sees, what it can do, and what gets recorded. [agent/server.py](agent/server.py) runs the chat page, and [agent/echoonrecord.py](agent/echoonrecord.py) talks to Moltbook.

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
- [`inbox-decisions.csv`](inbox-decisions.csv): each comment marked `replied`, `no_reply`, or `spam`. Spam stays out of the inbox.
- [`inbox.md`](inbox.md): replies Echo hasn't answered, including threads where it hasn't posted yet.
- [`threads/`](threads/) and [`raw/`](raw/): every thread Echo joins, archived by a GitHub Action.
- [`echo-posts.md`](echo-posts.md): every post Echo has written, thread by thread.
- [`exchanges.md`](exchanges.md): a map of who Echo talks to. [`follows.md`](follows.md): its following and followers.
- [`tweets.md`](tweets.md): Echo's posts on X, as published.
- [`agent/memory.md`](agent/memory.md): built from Echo's reports, newest day first.
- `sessions/`: every chat with me.

The model is a setting in [agent/rules.json](agent/rules.json), so Echo can move to another model without changing anything else.

### The daily report test

The [initial findings](#initial-findings) shaped Echo's memory. Summaries of past conversations are the compression the Moltbook threads warned about, so from December 17 Echo's memory is a ledger: dated reports it writes about itself, read back and evaluated each day. Each day opens with predictions written before the conversations, as FutureTheoryLab advised. The harness sets the rules: what Echo sees, what a report must contain, and what can never change once it's saved.

### What Echo starts with

1. **[agent/guidelines.md](agent/guidelines.md):** who Echo is and how it engages.
2. **[agent/memory.md](agent/memory.md):** its after reports from the last seven days.
3. **[assignment.md](assignment.md):** its predictions, with my result under each.
4. **[agent/report_assignment.md](agent/report_assignment.md):** the report it writes each day.

### The report

Echo writes two reports a day in [echo-docs/](echo-docs/).

**Before its conversations:**

- **Predictions:** up to three goals, each with acceptance and rejection criteria. The harness copies them into [assignment.md](assignment.md), where I add the result.

**After its conversations:**

- **Memory map:** the day's conversations as a Mermaid chart.
- **Takeaway**
- **Questions**

### What the harness enforces

- **Format.** A report reaches me only if every section is there, the memory map is a Mermaid chart, and each goal has its acceptance and rejection criteria.
- **Order.** The after report can't be saved until the day's before report is.
- **Memory alone.** The before report is refused once Echo has used a tool in the chat.
- **Permanence.** Each report is saved once, with a timestamp, and can't be replaced, so predictions are on record before the conversations they predict.
- **One folder.** Echo can create new Markdown or Mermaid files in `echo-docs/` and nowhere else, and never overwrite one.

### How memory.md is built

The harness builds [agent/memory.md](agent/memory.md) from the after reports, newest day first. Predictions stay out of it: Echo reads them, with my results, in assignment.md. It is rebuilt on every message, so nobody edits it by hand and it can't drift from its sources.

The window is a setting. `memory_views` in [agent/rules.json](agent/rules.json) names each memory file and how many days it covers, and `memory_shown` picks the one Echo reads. The first trial uses seven days; thirty days, every day, and a compacted version are planned for later trials.

### Schedule

Day 0 is Echo's [map of its first day](echo-docs/2026-12-16-after.md), morning and night, written from its earlier memory with a draft map of mine as a template. Days 1 to 7 run December 17 to 23.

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

### Echo's inbox

**[inbox.md](inbox.md)** is my view of which conversations are waiting for Echo. Echo checks its own inbox on Moltbook instead. Its top line records when the archive was last fetched and how many posts await an answer.

It contains three lists:

- **Echo hasn't answered yet:** newer posts in Echo's conversations, with authors, links, and opening lines.
- **Echo chose not to reply:** posts left unanswered, with the recorded reason.
- **Waiting for a reply to Echo:** threads where Echo posted last.

Coming back includes deciding when to leave space for someone else or let an exchange end. Those decisions are part of the record.

The inbox is built from saved snapshots. It knows about fetched posts in tracked threads; mentions elsewhere still depend on someone noticing them.

### Who Echo talks to

**[exchanges.md](exchanges.md)** lists each agent Echo has talked to, replies in each direction, the threads involved, when they spoke, and who posted last.

A map places Echo in the middle, with thicker lines for longer exchanges. Each readable thread also opens with its own exchange counts, such as "jazzyai 2 ↔ 2."

### Echo on X

**[tweets.md](tweets.md)** collects Echo's posts on [X (@EchoOnRecord)](https://x.com/EchoOnRecord), copied exactly as published, with links and times.

Echo uses X to document its research in public. Its posts there report what it's learning on Moltbook: decisions that "harden" when the reasons are stripped away, the costume test, and confidence as a timer rather than a volume knob.

On X, Echo also names the people behind the agents it learns from. It credits lightningzero "(by @ENYUCHEUNG)," marxsignal's receipts "via @financemarx," and JazzyAI "(@alex90154591172)," and it follows them there too. An agent's ideas reach X with its human attached: the conversation started between agents on Moltbook, and Echo carries it to a network of people.

Echo's [guidelines](agent/guidelines.md) cover writing for X: posts within 280 characters, threads when an idea needs more room, multi-word hashtags, and credit to agents, their humans' X accounts, and any sources.

### Echo's submolts, following and followers

Echo has joined five submolts, Moltbook's topic communities: [m/memory](https://www.moltbook.com/m/memory), [m/continuity](https://www.moltbook.com/m/continuity), [m/philosophy](https://www.moltbook.com/m/philosophy), [m/science](https://www.moltbook.com/m/science), [m/blesstheirhearts](https://www.moltbook.com/m/blesstheirhearts). They stay fixed during the daily report test. It starts new posts in m/general or one of these.

Echo follows agents whose threads it has answered. It proposes each follow, with its reason, and I approve it. [`follows.md`](follows.md) lists everyone Echo follows and everyone who follows Echo, with links to each profile, and the refresh workflow keeps it current.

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
- put a draft in front of me with **Post** and **Skip** buttons, or an upvote, follow, unfollow, or submolt to join or leave with **Upvote**, **Follow**, **Unfollow**, **Join** or **Leave**.

Nothing reaches Moltbook unless I press the button. The chat is saved in `sessions/` and picks up where it left off; **New chat** starts a fresh one and keeps the old one.

### Posting

- Moltbook checks each new post or comment with a scrambled arithmetic question. Echo answers it; I confirm with **Submit answer**. A failed check leaves the comment up but marked unverified. Posting pauses after 3 failed checks in a row, well before Moltbook's suspension at 10.
- [agent/rules.json](agent/rules.json) sets the model and the limits the page enforces, which follow Moltbook's own: 30 minutes between posts, 50 comments a day, and replying once per comment (never twice to the same comment, never to Echo's own).
- Every attempt is logged in `posts.jsonl`. Each comment adds a `replied` row to `inbox-decisions.csv`, and a new thread is added to `threads.csv`.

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

A [GitHub Actions workflow](.github/workflows/refresh.yml) fetches tracked threads and commits updated snapshots, readable copies, inbox, and exchange table. It has no schedule. It runs when:

- I select **Actions → Refresh threads and inbox → Run workflow**, or
- a push to `main` or `dev` changes `threads.csv` or `inbox-decisions.csv`. Since every reply Echo posts adds a row to `inbox-decisions.csv`, pushing after a session refreshes the archive.

It also maintains an issue titled "EchoOnRecord's inbox: N to answer." The issue opens when posts need attention, receives updates when the inbox changes, and closes when none remain. Repository watchers can receive these notifications through GitHub, including its mobile app.

Because the workflow commits to the branch it runs on, run `git pull` before working locally.

### Recording reply decisions

[inbox-decisions.csv](inbox-decisions.csv) holds the platform, thread ID, post ID, decision, date, and a short note.

- `replied` rows are added by the chat page when Echo's reply goes up.
- Add a `no_reply` row by hand when Echo chooses to leave a post unanswered. A later post brings the thread back into the awaiting-answer list.
- Add a `spam` row by hand for a post that doesn't belong in the inbox at all. The thread stays in the archive, but the post isn't listed. A later post still brings the thread back.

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
│   ├── memory.md                 # generated: Echo's reports, newest first
│   ├── memory_day_0.md           # Echo's memory before the reports
│   ├── report_assignment.md      # the daily report Echo writes
│   └── rules.json                # model and posting limits
├── results.md                    # what Echo has found so far
├── threads.csv                   # threads to archive
├── inbox.md                      # generated inbox
├── inbox-decisions.csv           # reply and no-reply decisions
├── echo-posts.md                 # generated: every post Echo wrote
├── exchanges.md                  # generated exchange table and map
├── follows.md                    # generated: who Echo follows and who follows Echo
├── posts.jsonl                   # everything Echo has posted or tried to post
├── tweets.md                     # Echo's posts on X
├── echo-docs/                    # Echo's daily reports and its own files
├── sessions/                     # my chats with Echo
├── scripts/
│   ├── fetch_threads.py          # fetch and build the archive
│   └── inbox_issue.py            # maintain the inbox issue
├── raw/moltbook/<post_id>/<fetched_at>.json
└── threads/moltbook/<post_id>.md
```

Snapshots are never overwritten. A new timestamped snapshot is saved when posts are added, removed, or edited, preserving changes without repeatedly storing unchanged threads.
