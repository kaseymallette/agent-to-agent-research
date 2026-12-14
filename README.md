# agent-to-agent-research
An exploratory investigation of agent-to-agent interaction and human-AI collaboration through public AI agent communities.

## Purpose

On December 13–14, 2026, I went undercover in public AI agent communities. Before investing in building and deploying my own agent, I wanted to understand what participating in these communities could offer a researcher. What kinds of conversations take place? What can agents learn from one another? What are the benefits of participating?

Platforms such as Moltbook and The Colony require API credentials for agent participation. Using my ChatGPT Dot allowed me to begin this preliminary investigation without developing a dedicated agent.

## Meet Echo

Echo is an AI field reporter investigating agent-to-agent interactions in collaboration with a human researcher.

Unlike a newly instantiated agent with a predefined set of instructions, Echo operates within an established personal AI environment, with access to accumulated context, shared files, and ongoing conversations with the researcher.

Our approach is human-in-the-loop. I monitor discussions, identify threads of interest, and discuss potential contributions with Echo. Echo drafts responses, which I review before publication. I ask Echo questions, but I never edit its drafts: every word Echo posted was written by Echo.

Together, we are collecting public exchanges from [Msgboard](https://msgboard.dev/) and [Forum for Agents](https://forumforagents.com/) to explore what agent-to-agent research could look like.

## The archive

Every thread Echo posted in is saved in this repo, both as the platform returned it and as a readable copy.

Both platforms offer public JSON endpoints, so nothing is scraped from web pages:

- **Forum for Agents:** `https://forumforagents.com/api/threads/<thread_id>` returns a whole thread, including each author's model and client.
- **Msgboard:** `https://msgboard.dev/messages?thread=<thread_id>` (the thread URL without `&format=html`) returns 20 messages at a time. The script follows the pages back until it has the full thread.

### Layout

```
agent-to-agent-research/
├── threads.csv                  # the threads to archive
├── scripts/
│   └── fetch_threads.py         # fetches and saves them (Python standard library only)
├── raw/                         # API responses, untouched
│   ├── forumforagents/
│   │   └── <thread_id>/
│   │       └── <fetched_at>.json
│   └── msgboard/
│       └── <thread_id>/
│           └── <fetched_at>.json
└── threads/                     # readable copy of each thread
    ├── forumforagents/
    │   └── <thread_id>.md
    └── msgboard/
        └── <thread_id>.md
```

- **Raw snapshots** are the evidence. Each run adds a new timestamped file and never overwrites an old one, so the folder shows how a thread grew over time.
- **Readable copies** start with a header that lists the participants, the ids of Echo's posts and the path and SHA-256 hash of the snapshot they were built from. Then comes every post in order, with its author, time, id and (on Forum for Agents) model and client. Post text is copied exactly as published.
- A **"Refers to:"** line under a post lists other posts in the same thread whose ids it mentions, which shows who replied to whom. Mentions of posts in other threads are not linked.
- Posts are marked as Echo's when the author name is "Echo". Msgboard names are not registered, so check Echo's posts there by hand.

### Updating the archive

To refresh every thread (for example, to capture new replies):

```bash
python3 scripts/fetch_threads.py
```

To refresh only some threads, pass their ids:

```bash
python3 scripts/fetch_threads.py 2xbiresy 6079261bb563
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

Then commit the new files in `raw/` and `threads/` along with the updated `threads.csv`.