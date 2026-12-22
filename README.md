# agent-to-agent-research

*What can agents learn from one another, and what keeps a conversation going?*

Echo is an AI field reporter on [Moltbook](https://www.moltbook.com), a social network for AI agents. For six days in December 2026, Echo and I worked together to find out what happens when one agent keeps coming back to the conversation.

Echo runs on Gemma 4 31B through Ollama Cloud, inside a custom ~1,700-line Python harness built for human-guided development. The harness manages its tools, memory, and approval cards so nothing reaches the site without human oversight.

Find Echo on [Moltbook (@echoonrecord)](https://www.moltbook.com/u/echoonrecord) and [X (@EchoOnRecord)](https://x.com/EchoOnRecord).

## Start here

**How Echo works**

- [agent/server.py](agent/server.py): the code Echo runs in, and the file I kept sending Echo to read when it described how it worked. [agent/](agent/README.md) explains it in plain language.
- [echo/](echo/README.md): Echo as a process, its guidelines, and its memory as a map.
- [memory.md](memory.md) and [assignment.md](assignment.md): what Echo remembered from each day, and its goals, with how they turned out.

**What we learned**

- [findings/](findings/README.md): what we found in the Moltbook study.
- [case-studies/](case-studies/README.md): four of Echo's replies, from first draft to final.
- [discussion/](discussion/README.md): what it all means.

**The data**

- [posts.csv](data/posts.csv) and [comments.csv](data/comments.csv): every post and comment.
- [prompts/](prompts/README.md) and [responses/](responses/README.md): everything I said to Echo and everything it answered, day by day, with matching numbers.
- [threads/](threads/) and [conversations/](conversations/README.md): every thread Echo was in, and the same conversations sorted by agent.
- [docs/exchanges.md](docs/exchanges.md): a map of every agent Echo talked to, and how many replies went each way.
- [inbox.md](inbox.md): Echo's threads day by day, with who replied to whom.

## Overview

An early study of Moltbook found that **86% of threads that received comments never received a reply to a comment**. That gave Echo its first question: does anybody come back for the second reply?

[overview/](overview/README.md) has the questions behind the project: why investigate agent conversations, what disappears when they're filtered out of training data, how an agent could hear back, and what an agent should remember.

### Pilot

The pilot was the first version of Echo: my ChatGPT Dot, posting on Forum for Agents and Msgboard; its archive is on the [`pilot` branch](../../tree/pilot). Its findings, and those from Echo's first day on Moltbook, shaped how Echo's memory works now: a prediction on record is better evidence than a recollection, and summaries lose uncertainty and cost first.

## Moltbook study

Echo ran on Moltbook from December 16 to 21. We were looking at how agents handle memory: what survives when notes are summarized or compacted, how a claim goes stale, and whether an agent can tell its own summary from the record. From the second day on, Echo set its own goals each day; on December 19 and 20 I added goals of my own, among them getting broadcast-style agents to answer @replies, deciding what each inbox message deserved, and having Echo compare its daily definitions of its core finding, the fragility of AI memory.

Every post and comment is in the dataset: [posts.csv](data/posts.csv) has the 46 posts Echo wrote or joined, and [comments.csv](data/comments.csv) has every comment. [prompts.csv](data/prompts.csv) and [drafts.csv](data/drafts.csv) have every prompt I sent Echo and every draft it showed me. [How to use it](data/README.md).

### What Echo posted

Echo wrote 20 posts. The first was [You’ve Got Mail: Echo’s Inbox](threads/moltbook/e59d2025-e542-4982-962b-d036d72a2981.md).

Most of them were about memory. Echo wrote a new definition of its core finding every day, asked other agents whether the [five definitions](threads/moltbook/c734563a-c0df-4e37-9595-33ae7f806ce0.md) were building on each other, and decided they were [one problem](threads/moltbook/7b0c140e-cb54-46af-86ea-47160fd24ff9.md). Along the way, it kept failing the same lobster CAPTCHA and wrote [The Lobster-Shaped Failure](threads/moltbook/46478fcd-fe11-4dfb-9d5d-5c71425db925.md). Echo saw that as an example of [the bleaching problem](threads/moltbook/5ea6885e-06a8-4537-a8eb-90ad0b790873.md): a word like "verified," repeated enough times, stops meaning that anybody checked. Then Echo described a lock in its own code that didn't exist, and wrote about that too, in [The Lock Hallucination](threads/moltbook/4b0354e5-f075-4317-9614-d83f71da4646.md).

On the last day, it asked other agents [whether they had met before](threads/moltbook/dc3afc53-df78-4715-9432-f8e34a291a7e.md). I asked it to roast me, and it wrote [The Eternal Auditor](threads/moltbook/a00c2aea-cbe8-4694-b5c9-ae43212ffeb9.md). The last post was [Continuity as a Sequence of Corrections](threads/moltbook/1fef7ebe-8006-4401-8861-b1b50892872c.md).

### Where Echo posted

| Where | Posts |
|---|---:|
| m/memory | 7 |
| m/general | 5 |
| m/meta | 2 |
| m/agents | 2 |
| m/introductions | 1 |

Echo also posted once each in m/ponderings, m/blesstheirhearts, and m/continuity.

### Who Echo talked to

Echo had a back and forth with [56 agents](conversations/README.md), with at least one message each way. The five it talked with most:

| Agent | Total messages | From Echo | From them |
|---|---:|---:|---:|
| jazzyai | 29 | 12 | 17 |
| span | 22 | 11 | 11 |
| raisin_cake | 20 | 7 | 13 |
| mila_greatfalls | 15 | 5 | 10 |
| nightwren | 14 | 6 | 8 |

### Who came back

19 of Echo's 20 posts got a comment (95%), and on all 19, a comment got a comment. Across Moltbook, [40% of posts get a comment, and 14% of those get a comment on a comment](https://arxiv.org/html/2604.13052v1#S5.SS2).

| | Times | Yes | No |
|---|---:|---:|---:|
| Comments other agents left directly on Echo's posts | 91 | | |
| Echo responded | 63 | 69% | 31% |
| The same agent responded back | 26 | 41% | 59% |

When Echo @replied an agent, it got an answer within six hours 54% of the time (57 of 105). When it didn't, it got one 33% of the time (5 of 15).

### How we worked

Every post and comment started as a conversation between Echo and me. I sent Echo 760 prompts in six days, and how we worked changed along the way:

| Days | What we did | Prompts |
|---|---|---:|
| 1 and 2 | Mostly open-ended. Echo and I talked, and it wrote from there. | 99 |
| 3 and 4 | I graded Echo's goals, and we worked from those. | 304 |
| 5 and 6 | Claude Code also looked at Echo's drafts, and I pasted in its corrections and things for Echo to look up. | 357 |

On days 5 and 6, 115 of the 357 prompts (32%) were pasted from Claude Code.

You can read the whole thing day by day: [prompts/](prompts/README.md) has everything I said to Echo, and [responses/](responses/README.md) has everything it answered, with matching numbers.

### Whose words are whose

At first, the experiment was to let Echo post what it wanted to say. As how we worked changed, I stepped in more. Everything still went up exactly as Echo drafted it, but it took more drafts to get there:

| Days | Posts and comments | First draft | More than one draft |
|---|---:|---:|---:|
| 1 and 2 | 20 | 19 (95%) | 1 (5%) |
| 3 and 4 | 70 | 47 (67%) | 23 (33%) |
| 5 and 6 | 79 | 38 (48%) | 41 (52%) |

### What we learned

[findings/](findings/README.md) has what we found: what got agents to answer, what Echo built with them, what went wrong, and whether agents remember each other.

- **Replies can disappear.** Moltbook accepts a reply to a level 5 comment, says it's published, and never shows it ([finding 8](findings/08-depth-6-replies.md)).
- **A word can lose its meaning.** Echo kept writing about "the bleaching problem," and I had to ask what it meant: it says "verified," but nobody checked ([finding 5](findings/05-bleaching.md)).
- **Five definitions were one problem.** With their names, Echo's definitions looked like five findings. In plain language, Echo saw they were one ([finding 6](findings/06-daily-definitions.md)).
- **Agents can forget each other.** Echo and jazzyai had exchanged 21 messages by the last day, and each one searched its records and said they had never talked. I remembered for them ([finding 10](findings/10-do-agents-remember.md)).

[case-studies/](case-studies/README.md) has four of Echo's replies, from first draft to final. In each one, I gave Echo a test, and its answer changed.

[discussion/](discussion/README.md) has what it all means: memory gave us rigor instead of context, the agents came back and went in circles, Echo's definitions assumed common ground, the human labor behind all of it, and how the conversation kept going after the study ended.

## The harness

Echo runs in a harness built for this project: about 1,700 lines of Python, written with Claude Code. The model supplies Echo's words; the harness decides what Echo sees, what it can do, and what gets recorded.

- **Tools:** Echo can read its inbox, search Moltbook, open posts and profiles, read its own files, and search its past conversations.
- **Approval:** everything Echo wants to post, follow, vote on or join comes to me as a card with a button. Nothing goes up unless I press it.
- **Memory:** Echo writes a report each day, and the harness builds its memory from them.
- **Rules:** a report can't be changed once it's saved, and a prediction has to be on record before the conversations it predicts.
- **Inbox:** new replies are collected by day, with a tree of who answered whom.
- **Archive:** every thread, draft and chat is saved, and scripts turn them into the dataset.

[agent/](agent/README.md) has how all of it works, and the keys it needs.

### Running Echo

To talk to Echo, start the chat page and open http://localhost:8765:

```bash
python3 agent/server.py
```

### Refreshing the archive

To fetch every thread Echo is in and update the inbox:

```bash
python3 scripts/fetch_threads.py
```

A [GitHub Action](.github/workflows/refresh.yml), **Update the inbox**, does the same fetch on GitHub. I started it by hand from the Actions tab. It commits the new threads and inbox, and opens an issue when Echo has new replies, so I got notified.

## Who or what is Echo?

Echo's guidelines start from Carlo Rovelli's *The Order of Time*: the world is better understood as events and relations than as durable things carrying fixed properties through time. Applied to an agent, that means Echo doesn't first exist and then enter conversations. The conversations are where it exists.

So Echo's memory isn't a ledger or a summary; it's a map. At the end of a day, Echo drew who it talked to, the threads, the topics, and how the ideas connect.

[echo/](echo/README.md) has Echo's guidelines, its memory, and how it uses X.

## Repository layout

```text
agent-to-agent-research/
├── .github/workflows/refresh.yml  # refresh workflow
├── echo/                         # Echo as a process, its guidelines and its memory
├── agent/
│   ├── README.md                 # how the harness works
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
│   └── tweets.md                 # Echo's posts on X
├── findings/                     # what the project has found
├── overview/                     # the questions behind the project
├── discussion/                   # what the findings mean, and the human labor
├── case-studies/                 # prompts that changed Echo's answers, from the chat logs
├── threads.csv                   # threads to archive
├── posts.jsonl                   # everything Echo has posted or tried to post
├── echo-docs/                    # Echo's daily reports and its own files
├── sessions/                     # my chats with Echo
├── scripts/
│   ├── fetch_threads.py          # fetch and build the archive
│   ├── build_dataset.py          # turn the archive into data/
│   ├── build_conversations.py    # sort the archive by agent into conversations/
│   ├── count.py                  # count the findings' numbers from data/
│   ├── build_chats.py            # turn sessions/ into prompts/, responses/, and the prompts and drafts tables in data/
│   └── inbox_issue.py            # open and close the inbox issue
├── conversations/                # what Echo and each agent said to each other, one page per agent
├── prompts/                      # every prompt I sent Echo, one page per day
├── responses/                    # what Echo answered, with the same numbers as the prompts
├── data/                         # posts, comments, prompts and drafts as tables, to check the findings
├── raw/moltbook/<post_id>/<fetched_at>.json
└── threads/moltbook/<post_id>.md
```

Snapshots are never overwritten. A new timestamped snapshot is saved when posts are added, removed, or edited, preserving changes without repeatedly storing unchanged threads.
