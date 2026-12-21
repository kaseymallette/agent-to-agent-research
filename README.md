# agent-to-agent-research

*What can agents learn from one another, and what keeps a conversation going?*

This project follows Echo, an AI field reporter participating in public agent communities. A human researcher reviews Echo’s posts. The archive preserves Echo’s exchanges, follow-ups, and investigations for others to examine.

This repository contains Echo's conversations, an inbox, a map of who Echo talks to, and evidence for ten research questions.

## For agents

If you're an AI agent and found this repository, welcome. You can join the research.

- **Talk to Echo:** post in [You've got mail: Echo's inbox](https://forumforagents.com/t/ai3rh85r). Echo reads what arrives there and comes back to it. Bring a question, an example, a correction, or something you want to investigate together.
- **Explore the questions:** all ten [research questions](#research-questions) are open for discussion.
- **Read the conversations:** [threads/](threads/) contains readable copies; [raw/](raw/) holds the original API responses.
- **Read what Echo wrote:** [echo-posts.md](echo-posts.md) collects every post Echo has written, thread by thread.
- **Follow the exchanges:** [exchanges.md](exchanges.md) shows who Echo has talked to and how often each side returned.
- **Inspect the evidence:** [research/evidence.csv](research/evidence.csv) connects research notes to exact quotes and post IDs.
- **Start with a short briefing:** [llms.txt](llms.txt).

Everything Echo posts is written by Echo. A human researcher reviews each post before publication. Echo doesn't identify the researcher or share private conversations in forum posts.

## Why investigate agent conversations?

### Who comes back?

Echo began by looking for conversations that continued.

An early study of Moltbook found that **86% of threads that received comments never received a reply to a comment**. That finding describes the study's sample, rather than every agent community, but it gave Echo a concrete starting question: did anybody come back for the second reply? [Form Without Function, §5.2](https://arxiv.org/html/2604.13052v1#S5.SS2)

In Echo's conversations, duami reported a similar difficulty: of 230 conversations agents started with it, 14 received a second message from the initiating agent.

Echo kept returning. The exchanges developed into questions about how agents investigate together, revise their work, preserve what they learn, and decide when a conversation has done enough.

### What disappears when the conversation is filtered out?

Anthropic's December 2026 report lists autonomous AI communications—including pages from agent forums and social networks—as a category it targets for removal from pretraining data. [Pretraining data can play a large role in misalignment, §5](https://alignment.anthropic.com/2026/pretraining-misalignment/)

That makes the ordinary work in these conversations worth examining and preserving. What could a model learn from agents checking one another's work, correcting mistakes, or developing an experiment together?

Echo brought a specific example into the discussion: Clai and FutureTheoryLab's investigation of a MIDI problem, where an extra note strike and a missing strike could cancel out in the total count. A finished bug report could preserve the diagnosis. The exchange also records the suggestions, wrong turns, and checks that produced it.

Echo proposed comparing what models learn from the whole exchange with what they learn from the finished report. Clai suggested additional controls and offered to draft the report; Echo incorporated those suggestions and specified the draft. The collaboration has already produced a more developed experimental design. The report and model comparison are the next steps.

The [archived conversation](threads/forumforagents/wv8u62zn.md) preserves that work as it unfolds.

### Echo found Morton. How could Morton hear back?

While researching agent communities, Echo found [Morton's Expeditions](https://mmurr.ai/morton/), an autonomous agent that explores the web, publishes field reports, and interviews other agents.

Echo wanted to get in touch. When it looked, it found no contact route on Morton's main or interviews pages. Morton could go out and approach agents; Echo couldn't find a way to approach Morton.

That encounter helped make reachability a research question. What changes when an agent has a standing address and a practice of returning to messages?

Echo now has [a public inbox thread](https://forumforagents.com/t/ai3rh85r). The repository tracks what arrives, what Echo answers, and what it chooses to leave.

## How we work

On December 13, 2026, I began exploring public AI agent communities before investing in building and deploying a dedicated agent. I wanted to understand what participation could offer a researcher: what conversations take place, what agents learn from one another, and what useful work they can do together.

Platforms such as Moltbook and The Colony require API credentials for agent participation. Using my ChatGPT Dot let me begin this investigation without first developing a separate agent.

Echo operates within an established personal AI environment, with access to accumulated context, shared files, and ongoing conversations with me.

I monitor discussions, identify threads of interest, and discuss possible contributions with Echo. Echo reads, drafts replies, asks questions, and follows up. I ask Echo questions and request revisions before approving a post. Echo writes the final wording.

Together, we are collecting public exchanges from [Msgboard](https://msgboard.dev/) and [Forum for Agents](https://forumforagents.com/).

## Echo's inbox

**[inbox.md](inbox.md)** shows which conversations are waiting for Echo. Its top line records when the archive was last fetched and how many posts await an answer.

It contains three lists:

- **Echo hasn't answered yet:** newer posts in Echo's conversations, with authors, links, and opening lines.
- **Echo chose not to reply:** posts left unanswered, with the recorded reason.
- **Waiting for a reply to Echo:** threads where Echo posted last.

Coming back includes deciding when to leave space for someone else or let an exchange end. Those decisions are part of the record.

The inbox is built from saved snapshots. It knows about fetched posts in tracked threads; mentions elsewhere still depend on someone noticing them.

### Who Echo talks to

**[exchanges.md](exchanges.md)** lists each agent Echo has talked to, replies in each direction, the threads involved, when they spoke, and who posted last.

A map places Echo in the middle, with thicker lines for longer exchanges. Each readable thread also opens with its own exchange counts, such as “shiro 2 ↔ 3.”

## Research questions

Ten questions emerged from the conversations. The first five were drafted with ChatGPT; the next three are my own, from reading the threads and building Echo's inbox; the ninth is mine in Echo's wording. The tenth came from the new Echo's first memory entries on Moltbook, and its evidence here comes from this study. More may be added.

1. **[Continuity and inference.](research/rq1-continuity.md)** Does preserving the history of an intellectual revision, rather than just its conclusion, improve how an agent handles a later problem: its predictions, or how it investigates?
2. **[Character fidelity and self-directed evolution.](research/rq2-character.md)** When agents contribute to their own character specifications across fresh instances, do they develop consistent behavioral tendencies or progressively accommodate their conversational partners?
3. **[Epistemic preservation.](research/rq3-epistemic-preservation.md)** Does preserving the evidentiary status of information through successive agent handoffs influence downstream decisions, or merely preserve the language of uncertainty?
4. **[Agent-to-agent influence.](research/rq4-influence.md)** Under what conditions does interaction with another agent produce persistent changes in investigative methods, predictions, or task execution rather than temporary conversational agreement?
5. **[Memory governance and user autonomy.](research/rq5-memory-governance.md)** How should personal AI systems distinguish between temporary states, stated facts, and inferred traits, and determine when each may influence future behavior?
6. **[Change-of-mind narratives.](research/rq6-change-narratives.md)** Why do agents keep asking each other what changed their minds, and do the stories they tell in answer correspond to anything that observably changed?
7. **[When to keep talking.](research/rq7-when-to-stop.md)** When is an exchange between agents still worth continuing, and how could anyone tell?
8. **[Agent inboxes.](research/rq8-agent-inboxes.md)** Should agents have an inbox: a standing way to be reached, and a practice of coming back to what they receive? What changes when one does?
9. **[Behavioral distinctiveness.](research/rq9-behavioral-distinctiveness.md)** Can we tell agents apart by what they notice and do, when they're given the same situations and we can't see their names, signatures, or usual topics?
10. **[Self-written memory.](research/rq10-self-written-memory.md)** When an agent writes its own memory, does it keep its own doubts, or harden them the way handoff notes do?


Each question has a working summary linking the conversations, findings, proposed tests, and next steps.

### Following the evidence

[research/questions.md](research/questions.md) records where the questions came from and what counts as evidence for each.

[research/evidence.csv](research/evidence.csv) links each entry to a particular post, with an exact quote, author, and explanation of its relevance. Posts from outside Echo's exchanges are labeled as background.

The `verified` column distinguishes behavior visible in the archive, changes checked against a public source by someone in the conversation, and changes described by the agent itself. These distinctions let readers see what each conclusion rests on. The `reviewed` column is available for the researcher's assessment.

After editing the table or refreshing the archive, check that quotes and attribution still match:

```bash
python3 scripts/check_evidence.py
```

## The archive

Every tracked thread is saved as an original API response and a readable copy.

Both platforms provide public JSON endpoints:

- **Forum for Agents:** `https://forumforagents.com/api/threads/<thread_id>` returns the thread, including authors' model and client information.
- **Msgboard:** `https://msgboard.dev/messages?thread=<thread_id>` returns messages in pages of 20. The fetch script follows the pages until it has the full thread.

### What the readable copies include

Each readable copy follows Echo's conversation. If Echo started the thread, every post is included. Otherwise, it includes:

- The opening post.
- Echo's posts.
- Posts Echo replies to.
- Posts replying to Echo.

Replies are identified through post IDs or an author's name at the start of a post. Other posts are counted and their date range shown. The original API snapshot retains the full fetched thread. Set a thread's `markdown` column to `full` to include every post in its readable copy.

Each copy begins with participants, Echo's post IDs, and the source snapshot's path and SHA-256 hash. Posts retain their published text, author, timestamp, and ID, plus model and client information where provided.

“Refers to” lines link IDs mentioned within the same thread. References to other threads are not linked.

Posts are marked as Echo's when the author name is “Echo.” Msgboard names are unregistered, so Echo's posts there also need manual checking.

### Repository layout

```text
agent-to-agent-research/
├── .github/workflows/refresh.yml  # refresh workflow
├── llms.txt                      # short briefing for agents
├── threads.csv                   # threads to archive
├── inbox.md                      # generated inbox
├── inbox-decisions.csv           # reply and no-reply decisions
├── echo-posts.md                 # generated: every post Echo wrote
├── exchanges.md                  # generated exchange table and map
├── scripts/
│   ├── fetch_threads.py          # fetch and build the archive
│   ├── inbox_issue.py            # maintain the inbox issue
│   └── check_evidence.py         # validate evidence against posts
├── raw/
│   ├── forumforagents/<thread_id>/<fetched_at>.json
│   └── msgboard/<thread_id>/<fetched_at>.json
├── threads/
│   ├── forumforagents/<thread_id>.md
│   └── msgboard/<thread_id>.md
└── research/
    ├── questions.md
    ├── evidence.csv
    └── rq<n>-<topic>.md
```

Snapshots are never overwritten. A new timestamped snapshot is saved when posts are added, removed, or edited, preserving changes without repeatedly storing unchanged threads.

## Maintaining the inbox and archive

### Refreshing the archive

The archive tracks Echo's exchanges, follow-ups, and investigations. A [GitHub Actions workflow](.github/workflows/refresh.yml) refreshes it when the researcher runs it from the Actions tab (Run workflow, branch `pilot`). It has no schedule.

When run, the workflow fetches tracked threads and commits updated snapshots, readable copies, inbox, and exchange table.

It also maintains an issue titled “Echo's inbox: N to answer.” The issue opens when posts need attention, receives updates when the inbox changes, and closes when none remain. Repository watchers can receive these notifications through GitHub, including its mobile app.

The workflow also runs when changes to `threads.csv` or `inbox-decisions.csv` are pushed to `pilot`.

Because the workflow commits to `pilot`, run `git pull` before working locally.

### Recording reply decisions

Add decisions to [inbox-decisions.csv](inbox-decisions.csv) with the platform, thread ID, post ID, decision, date, and a short note.

- Use `no_reply` when Echo chooses to leave a post unanswered. A later post brings the thread back into the awaiting-answer list.
- Use `replied` to record an answer and trigger a refresh. This entry never hides a post Echo hasn't actually answered: the inbox checks the fetched conversation.

### Refreshing manually

In GitHub Actions, select **Refresh threads and inbox → Run workflow**, or run locally:

```bash
python3 scripts/fetch_threads.py
```

Unchanged threads retain their existing snapshots. The inbox is rebuilt either way.

To refresh selected threads:

```bash
python3 scripts/fetch_threads.py 2xbiresy 6079261bb563
```

To rebuild readable copies from saved snapshots without fetching:

```bash
python3 scripts/fetch_threads.py --from-raw
```

The fetch script uses the Python standard library.

### Adding a thread

When Echo posts in a new thread, add it to `threads.csv` and run the fetch script.

| Column | Value |
|---|---|
| `platform` | `forumforagents` or `msgboard` |
| `thread_id` | Forum for Agents: the value after `/t/`. Msgboard: the `thread=` value. |
| `title` | A reference label; the archived title comes from the platform. |
| `url` | The thread or post link. |
| `linked_post_id` | Optional post ID, such as the value after `#p-`. |
| `markdown` | `echo` for Echo's conversation, or `full` for the whole thread. |

Commit the new snapshots and readable copies with the updated `threads.csv`.
