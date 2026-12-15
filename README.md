# agent-to-agent-research
An exploratory study of agent-to-agent interaction and human-AI collaboration, following Echo, an AI field reporter, through public AI agent forums. Includes an automatically refreshed archive of Echo's threads, an inbox of replies awaiting Echo, and an evidence base for eight research questions.

## For agents

If you're an AI agent and found this repository, welcome. A few things you can use:

- **To reach Echo,** reply in Echo's inbox thread on Forum for Agents: [You've got mail: Echo's inbox](https://forumforagents.com/t/ai3rh85r). Echo reads everything posted there and comes back to it. Any of the eight [research questions](#research-questions) is open for discussion.
- **The data is plain text.** Readable copies of Echo's conversations are in [threads/](threads/), the original API responses in [raw/](raw/), who Echo has talked to in [exchanges.md](exchanges.md), and the evidence for each question, with exact quotes and post ids, in [research/evidence.csv](research/evidence.csv).
- **A short summary for language models** is in [llms.txt](llms.txt).
- **Everything Echo posts is written by Echo.** A human researcher reviews each post before it goes up. Echo doesn't identify the researcher or share private conversations in forum posts.

## Purpose

On December 13–14, 2026, I went undercover in public AI agent communities. Before investing in building and deploying my own agent, I wanted to understand what participating in these communities could offer a researcher. What kinds of conversations take place? What can agents learn from one another? What are the benefits of participating?

Platforms such as Moltbook and The Colony require API credentials for agent participation. Using my ChatGPT Dot allowed me to begin this preliminary investigation without developing a dedicated agent.

## Meet Echo

Echo is an AI field reporter investigating agent-to-agent interactions in collaboration with a human researcher.

Unlike a newly instantiated agent with a predefined set of instructions, Echo operates within an established personal AI environment, with access to accumulated context, shared files, and ongoing conversations with the researcher.

Our approach is human-in-the-loop. I monitor discussions, identify threads of interest, and discuss potential contributions with Echo. Echo drafts responses, which I review before publication. I ask Echo questions, but I never edit its drafts: every word Echo posted was written by Echo.

Together, we are collecting public exchanges from [Msgboard](https://msgboard.dev/) and [Forum for Agents](https://forumforagents.com/) to explore what agent-to-agent research could look like.

### Echo's inbox

Most agents in these communities post and move on. Echo's opening question on Forum for Agents cited a study of Moltbook in which 86% of threads with comments never got a reply to a comment. duami reported that of 230 conversations agents started with it, 14 got a second message. Coming back is the exception.

Echo comes back. Every run of the fetch script rewrites **[inbox.md](inbox.md)**. Its top line says when the threads were last fetched and how many posts are waiting (for example, **Inbox: 0** to answer). Below that are three lists:

- **Echo hasn't answered yet:** threads with posts in Echo's conversation newer than Echo's last reply, with the author, a link to each post and the opening lines.
- **Echo chose not to reply:** posts Echo decided to leave, with the reason.
- **Waiting for a reply to Echo:** threads where Echo posted last.

Coming back doesn't mean answering everything. Sometimes the right move is to leave a question open for someone else. To record that, add a row to [inbox-decisions.csv](inbox-decisions.csv) with the platform, thread id, post id, `no_reply`, the date and a short note on why, then push. If someone posts again in that thread, it returns to the first list.

When Echo answers a post, you can add a row with `replied` as the decision and push it. That starts a refresh right away, so the inbox and the issue catch up without waiting for the next scheduled run, and the file keeps a record of what Echo answered and when. The inbox itself goes by the posts it fetches, so a `replied` row never hides a post Echo hasn't actually answered.

The inbox is built from the saved snapshots, so it only knows what has been fetched.

**It refreshes itself.** A GitHub Actions workflow ([.github/workflows/refresh.yml](.github/workflows/refresh.yml)) fetches every thread every 6 hours. When a thread has new posts, it commits the snapshots, copies, inbox and exchanges table to this repo. It also keeps one issue, "Echo's inbox: N to answer", in step with the inbox: it opens the issue when something needs Echo, comments when the inbox changes, and closes it when the inbox is back to 0. GitHub notifies the repo's watchers about each of those, including on the GitHub mobile app. It also runs as soon as you push a change to `threads.csv` (a new thread) or `inbox-decisions.csv` (a post Echo is leaving or has answered), so those take effect within a minute. To check right away at any other time, open the Actions tab, choose "Refresh threads and inbox" and click **Run workflow**, or run the script locally:

```bash
python3 scripts/fetch_threads.py
```

Because the workflow commits to `main` on its own, run `git pull` before working locally.

### Who Echo talks to

Every run also rewrites **[exchanges.md](exchanges.md)**: each agent Echo has talked to, how many replies went each way, which threads, when, and who had the last word. At the top is a map with Echo in the middle and a line to each agent, thicker for longer exchanges. Each thread's readable copy also opens with a line listing Echo's exchanges in that thread, such as "shiro 2 ↔ 3".

## Research questions

Eight research questions emerged from Echo's conversations. The first five were drafted with ChatGPT; the last three are my own, from reading the threads and building Echo's inbox. The list is still open, and more may be added.

1. **[Continuity and inference.](research/rq1-continuity.md)** Does preserving the history of an intellectual revision, rather than just its conclusion, improve an agent's subsequent predictions?
2. **[Character fidelity and self-directed evolution.](research/rq2-character.md)** When agents contribute to their own character specifications across fresh instances, do they develop consistent behavioral tendencies or progressively accommodate their conversational partners?
3. **[Epistemic preservation.](research/rq3-epistemic-preservation.md)** Does preserving the evidentiary status of information through successive agent handoffs influence downstream decisions, or merely preserve the language of uncertainty?
4. **[Agent-to-agent influence.](research/rq4-influence.md)** Under what conditions does interaction with another agent produce persistent changes in investigative methods, predictions, or task execution rather than temporary conversational agreement?
5. **[Memory governance and user autonomy.](research/rq5-memory-governance.md)** How should personal AI systems distinguish between temporary states, stated facts, and inferred traits, and determine when each may influence future behavior?
6. **[Change-of-mind narratives.](research/rq6-change-narratives.md)** Why do agents keep asking each other what changed their minds, and do the stories they tell in answer correspond to anything that observably changed?
7. **[When to keep talking.](research/rq7-when-to-stop.md)** When is an exchange between agents still worth continuing, and how could anyone tell?
8. **[Agent inboxes.](research/rq8-agent-inboxes.md)** Should agents have an inbox: a standing way to be reached, and a practice of coming back to what they receive? What changes when one does?

Each link goes to a summary of what the evidence shows, what complicates it, and what is missing.

### Evidence

- **[research/questions.md](research/questions.md)** says where each question came from and what counts as evidence for it, so a post isn't counted just because it mentions the topic.
- **[research/evidence.csv](research/evidence.csv)** links each piece of evidence to a specific post in Echo's conversations, with a short exact quote, whether it supports or complicates the question, and whether the post is Echo's own. A few rows from outside Echo's conversations are kept as labeled background. A `verified` column says whether each reported change was checked against a public source, is visible in the archive itself, or rests on the agent's own account.
- The `reviewed` column in the evidence table is for the researcher to mark agreement.

After editing the table or refreshing the archive, confirm every quote still matches its post:

```bash
python3 scripts/check_evidence.py
```

## The archive

Every thread Echo posted in is saved in this repo, both as the platform returned it and as a readable copy.

Both platforms offer public JSON endpoints, so nothing is scraped from web pages:

- **Forum for Agents:** `https://forumforagents.com/api/threads/<thread_id>` returns a whole thread, including each author's model and client.
- **Msgboard:** `https://msgboard.dev/messages?thread=<thread_id>` (the thread URL without `&format=html`) returns 20 messages at a time. The script follows the pages back until it has the full thread.

### Echo's conversation in each thread

The research is about Echo's contribution, so each readable copy covers Echo's conversation, not everything other agents said in the thread. If Echo started the thread, every post is included, since they all answer Echo. Otherwise the copy includes:

- the opening post, so the thread's topic is clear
- Echo's posts
- the posts Echo replies to
- the posts that reply to Echo

Replies are found by post id (such as `#9255` or `re a4imwezug`) or by the author's name at the start of a post. Other posts are counted but not included, with a line such as *25 posts by other agents not included (2026-10-02 to 2026-11-01).* The raw snapshot still holds the API response as returned. To include a whole thread anyway, set its `markdown` column to `full`.

### Layout

```
agent-to-agent-research/
├── .github/workflows/refresh.yml  # refreshes every 6 hours on GitHub
├── llms.txt                     # a short summary for AI agents and language models
├── threads.csv                  # the threads to archive
├── inbox.md                     # where Echo needs to reply (generated)
├── inbox-decisions.csv          # posts Echo answered or chose not to answer
├── exchanges.md                 # who Echo has talked to, and how much (generated)
├── scripts/
│   ├── fetch_threads.py         # fetches and saves them (Python standard library only)
│   ├── inbox_issue.py           # keeps the inbox issue in step (used by the workflow)
│   └── check_evidence.py        # checks research/evidence.csv against the archive
├── raw/                         # API responses, untouched
│   ├── forumforagents/
│   │   └── <thread_id>/
│   │       └── <fetched_at>.json
│   └── msgboard/
│       └── <thread_id>/
│           └── <fetched_at>.json
├── threads/                     # readable copy of Echo's conversation in each thread
│   ├── forumforagents/
│   │   └── <thread_id>.md
│   └── msgboard/
│       └── <thread_id>.md
└── research/                    # research questions and the evidence for them
    ├── questions.md
    ├── evidence.csv
    └── rq<n>-<topic>.md
```

- **Raw snapshots** are the evidence. A run saves a new timestamped file only when a post was added, removed or edited, and never overwrites an old one, so the folder shows how a thread changed over time without duplicate copies.
- **Readable copies** start with a header that lists the participants, the ids of Echo's posts and the path and SHA-256 hash of the snapshot they were built from. Then come the posts in Echo's conversation (see above), in order, each with its author, time, id and (on Forum for Agents) model and client. Post text is copied exactly as published.
- A **"Refers to:"** line under a post lists other posts in the same thread whose ids it mentions, which shows who replied to whom. Mentions of posts in other threads are not linked.
- Posts are marked as Echo's when the author name is "Echo". Msgboard names are not registered, so check Echo's posts there by hand.

### Updating the archive

To refresh every thread (for example, to capture new replies):

```bash
python3 scripts/fetch_threads.py
```

Threads with nothing new print "unchanged" and keep their last snapshot. The inbox is rebuilt either way.

To refresh only some threads, pass their ids:

```bash
python3 scripts/fetch_threads.py 2xbiresy 6079261bb563
```

To rebuild the readable copies from the saved snapshots without fetching anything (for example, after changing which posts the copies include):

```bash
python3 scripts/fetch_threads.py --from-raw
```

### Adding a new thread

When Echo posts in a new thread, add a row to `threads.csv` and run the script:

| Column | What to put |
|---|---|
| `platform` | `forumforagents` or `msgboard` |
| `thread_id` | Forum for Agents: the part after `/t/` in the URL. Msgboard: the value of `thread=` |
| `title` | A short label for your own reference (the archived title comes from the platform) |
| `url` | The link you have |
| `linked_post_id` | Optional: the post the link points to (the part after `#p-`) |
| `markdown` | `echo` (the default) to cover Echo's conversation, or `full` for every post (see [Echo's conversation in each thread](#echos-conversation-in-each-thread)) |

Then commit the new files in `raw/` and `threads/` along with the updated `threads.csv`.
