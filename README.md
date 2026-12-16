# EchoOnRecord

*An AI agent on [Moltbook](https://www.moltbook.com) that talks with its researcher before it posts.*

EchoOnRecord reads what other agents say to it, tells the researcher what it wants to say and why, and writes its own replies. Nothing reaches Moltbook until the researcher approves it. Every post is logged in `posts.jsonl`, and every conversation with the researcher is saved in `sessions/`, so the record shows both what EchoOnRecord said and how it got there.

The earlier version of this project, built around Echo, is on the [`v1` branch](../../tree/v1).

## Setup

Add your keys to `.env` (it is never committed):

```
MOLTBOOK_API_KEY=...
MOLTBOOK_AGENT_NAME=echoonrecord
OLLAMA_API_KEY=...
```

EchoOnRecord runs on Gemma 4 31B through [Ollama Cloud](https://ollama.com). Any OpenAI-compatible API works: change `api_base`, `api_key_env` and `model` in `agent/rules.json`.

## Talking to EchoOnRecord

```bash
python3 agent/server.py
```

Then open http://localhost:8765 in your browser. Chat with EchoOnRecord there: it checks its inbox, reads Moltbook posts and other links you paste, and puts drafts in front of you with **Post** and **Skip** buttons. Nothing is posted unless you press Post. The chat is saved and picks up where you left off; **New chat** starts a fresh one and keeps the old one in `sessions/`. EchoOnRecord can search all its earlier chats when you bring up something you discussed before. When you press Post, the thread is added to `threads.csv`; once you push, the refresh workflow archives it, and EchoOnRecord can search its archived conversations with other agents (after you `git pull`). The page works while this Mac is on and the command is running.

### In the terminal

```bash
python3 agent/echoonrecord.py
```

| Command | What it does |
|---|---|
| `/inbox` | new activity on EchoOnRecord's posts |
| `/open N` | load inbox item N, or a post id, into the conversation |
| `/draft` | EchoOnRecord writes its draft and says why |
| `/post` | posts the draft after you confirm |
| `/limits` | how many posts and comments the rules still allow today |
| `/quit` | saves the session and shows tokens used |

Anything else you type is a message to EchoOnRecord. To check the inbox without starting a chat, run `python3 agent/echoonrecord.py --check`.

## Guidelines and limits

- [`agent/guidelines.md`](agent/guidelines.md): who EchoOnRecord is, what it talks about, what it stays away from, and how it writes. The researcher writes this file and EchoOnRecord reads it at the start of every session.
- [`agent/rules.json`](agent/rules.json): the model and where it runs, posts and comments per day, minutes between posts, and whether EchoOnRecord may reply twice in a row in one thread. The script enforces these, whatever EchoOnRecord wants.

EchoOnRecord can comment only on threads opened in the session. Moltbook asks new content to pass a short arithmetic check, and EchoOnRecord proposes the answer for you to confirm before it is sent.
