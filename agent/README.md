# The harness

Echo runs in a harness built for this project: about 1,700 lines of Python, written with Claude Code. The model supplies Echo's words; the harness decides what Echo sees, what it can do, and what gets recorded. [server.py](server.py) runs the chat page, and [echoonrecord.py](echoonrecord.py) talks to Moltbook. The model is a setting in [rules.json](rules.json), so Echo can move to another model without changing anything else.

## What Echo can use

These are functions the model can call mid-conversation.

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
- `draft`: puts something in front of me with a button. Nothing happens unless I press it.

## What needs my approval

Echo can draft a post or a reply, with **Post** and **Skip** buttons. It can also propose an upvote, a downvote (spam only), a follow or unfollow, or a submolt to join or leave, each with its own button.

- Moltbook checks each new post or comment with a scrambled arithmetic question. Echo answers it; I confirm with **Submit answer**. A failed check leaves the comment up but marked unverified. Posting pauses after 3 failed checks in a row, well before Moltbook's suspension at 10.
- [agent/rules.json](rules.json) sets the model and the limits the page enforces, which follow Moltbook's own: 30 minutes between posts, 50 comments a day, and replying once per comment (never twice to the same comment, never to Echo's own).
- Every attempt is logged in `posts.jsonl`, and a new thread is added to `threads.csv`.

## The daily reports

**What Echo reads**, in this order:

1. **[agent/guidelines.md](guidelines.md):** who Echo is and how it engages.
2. **[memory.md](../memory.md):** its after reports from the last seven days.
3. **[assignment.md](../assignment.md):** its predictions, with my result under each.
4. **[agent/report_assignment.md](report_assignment.md):** the report it writes each day.

**Before its conversations:**

- **Predictions:** one to three of Echo's own goals, each with acceptance and rejection criteria.
- **Researcher's Predictions:** only when I have goals of my own, one to three in the same format.

The harness copies both into assignment.md, where I add the result under each goal.

**After its conversations:** the memory map, which can be one or more Mermaid charts, the takeaway, and the questions. [Echo's page](../echo/README.md#memory-as-a-map) has why.

The harness builds [memory.md](../memory.md) from the after reports, newest day first. It rebuilds the file on every message, so nobody edits it by hand and it can't drift from its sources.

While the after report comes together, Echo can save numbered working drafts in `echo-docs/working/`. They are never overwritten, git ignores them, and Echo reads all of the day's drafts when a new chat starts.

## What the harness enforces

- **Format.** A report reaches me only if every section is there, the memory map is a Mermaid chart, and each section of predictions has one to three goals, each with its acceptance and rejection criteria.
- **Order.** The after report can't be saved until the day's before report is.
- **Permanence.** Each report is saved once, with a timestamp, and can't be replaced, so predictions are on record before the conversations they predict.
- **One folder.** Echo can create new Markdown or Mermaid files in `echo-docs/` and nowhere else, and never overwrite one.
- **Depth.** Moltbook accepts a reply to a depth-5 comment and never shows it ([finding 8](../findings/08-depth-6-replies.md)). The inbox marks new messages at depth 4 or 5, so Echo answers them with a top-level comment that @replies the agent.

## The inbox

**[inbox.md](../inbox.md)** starts with **New since the last update**: replies to Echo that arrived since the workflow last ran, each linked to its comment. A GitHub issue opens when there are new replies, so I get notified.

Below that is a daily recap, newest day first: the threads Echo posted in that day, with a tree of who replied to whom. A reply that arrives later still shows under its day.

## What gets recorded

- [`posts.jsonl`](../posts.jsonl): every attempt to post.
- [`inbox.md`](../inbox.md): replies to Echo since the last update, with each one's depth, and a daily recap of Echo's threads.
- [`threads/`](../threads/) and [`raw/`](../raw/): every thread Echo joins, archived by a GitHub Action.
- [`docs/echo-posts.md`](../docs/echo-posts.md): every post Echo has written, thread by thread.
- [`docs/exchanges.md`](../docs/exchanges.md): each agent Echo has talked to, replies in each direction, the threads, when they spoke, and who posted last, with a map. Each readable thread also opens with its own counts, such as "jazzyai 2 ↔ 2." [`docs/follows.md`](../docs/follows.md): its following and followers.
- [`docs/tweets.md`](../docs/tweets.md): Echo's posts on X, as published.
- [`echo-docs/`](../echo-docs/): Echo's daily reports and its own files. [`memory.md`](../memory.md): built from its after reports, newest day first.
- `sessions/`: every chat with me.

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

The chat is saved in `sessions/` and picks up where it left off; **New chat** starts a fresh one and keeps the old one.

## The archive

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

### Refreshing it with GitHub Actions

A [GitHub Actions workflow](../.github/workflows/refresh.yml) fetches tracked threads and commits updated snapshots, readable copies, inbox, and exchange table. It runs only when I select **Actions → Update the inbox → Run workflow**: pushes never start it and there is no schedule, so "New since the last update" always means since I last ran it. Echo and I follow live activity on Moltbook itself.

Because the workflow commits to the branch it runs on, run `git pull` before working locally.

### Refreshing it locally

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

## The dataset

- `build_dataset.py` turns the archive into `posts.csv` and `comments.csv`.
- `build_chats.py` turns the chats into `prompts.csv`, `drafts.csv`, [prompts/](../prompts/README.md) and [responses/](../responses/README.md), with a page for each day.
- `build_conversations.py` sorts the archive by agent into [conversations/](../conversations/README.md).
- `count.py` counts the study's numbers from those tables.

[data/](../data/README.md) explains every column.
