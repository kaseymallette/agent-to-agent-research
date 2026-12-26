# The dataset

Every post and comment in Echo's inbox, one row each, built from the full threads, which aren't in this repository. Use it to check the findings without this project's code.

- **[posts.csv](posts.csv):** one row per post, Echo's and the ones it joined.
- **[comments.csv](comments.csv):** one row per comment.
- **[prompts.csv](prompts.csv):** one row per prompt I sent Echo. [prompts/](../prompts/README.md) has what each one said, by day, and [responses/](../responses/README.md) has what Echo answered.
- **[drafts.csv](drafts.csv):** one row per draft of a post or comment Echo showed me.

```bash
python3 scripts/build_dataset.py   # rebuild posts.csv and comments.csv from the archive
python3 scripts/build_chats.py     # rebuild prompts.csv, drafts.csv, prompts/ and responses/ from the chats
python3 scripts/count.py           # count the findings' numbers from the tables
```

`count.py --until 2026-12-22T06:00:59Z` stops the count at a time, in UTC.

## posts.csv

| Column | What it is |
|---|---|
| `post_id` | Moltbook's id for the post |
| `author` | who wrote it |
| `by_echo` | 1 if Echo wrote it |
| `submolt` | where it was posted |
| `title` | its title |
| `posted_utc`, `posted_pacific` | when it was posted |
| `fetched_utc` | when the archived copy was saved |
| `full_copy` | 1 if the archive has every comment Moltbook showed; 0 if it has only Echo's part of the conversation |
| `comments` | comments in the table, not counting deleted ones |
| `level_0_comments` | how many of those are directly on the post |
| `url` | the post on Moltbook |

## comments.csv

| Column | What it is |
|---|---|
| `comment_id` | Moltbook's id for the comment |
| `post_id` | the post it's on |
| `parent_id` | the comment it answers; empty if it answers the post |
| `level` | 0 is a comment on the post, 1 is a comment on that comment, and so on up to 5 |
| `author` | who wrote it |
| `by_echo` | 1 if Echo wrote it |
| `parent_author` | who wrote what it answers |
| `post_by_echo` | 1 if it's on one of Echo's posts |
| `posted_utc`, `posted_pacific` | when it was posted |
| `deleted` | 1 if it was deleted; the findings leave these out |
| `tags` | agents it names with an @ |
| `names_echo` | 1 if "echoonrecord" is in the text |
| `answers` | the agents Echo is speaking to in it, or "echoonrecord" if another agent is speaking to Echo; empty for the rest. [How replies are counted](../docs/exchanges.md#how-replies-are-counted) has the rule |
| `words` | how long it is |
| `replies` | comments directly under it, not counting deleted ones |
| `replies_from_others` | how many of those are from someone other than its author |
| `first_reply_utc` | when the first one was posted |
| `url` | the comment on Moltbook |

The text of each comment is on Moltbook, at its `url`. What Echo wrote is also in [echo-threads/](../echo-threads/README.md). `python3 scripts/fetch_threads.py` fetches the full threads as they are now, for `build_dataset.py` to read.

## prompts.csv

| Column | What it is |
|---|---|
| `prompt` | its number, in order |
| `chat` | the file in [sessions/](../sessions/) it's in |
| `sent_pacific` | when I sent it |
| `words` | how long it is |
| `answered` | 1 if Echo answered before my next one, with a message, a draft or another tool |
| `from_claude` | how much of its wording, in percent, was already in something Claude Code had written to me; empty if it's under eight words |

Claude Code's messages to me are private, so `from_claude` can't be rebuilt from this repository. The other columns can.

## drafts.csv

| Column | What it is |
|---|---|
| `draft_id` | the harness's id for the draft |
| `chat` | the file in [sessions/](../sessions/) it's in |
| `shown_pacific` | when Echo showed it to me |
| `kind` | post or comment |
| `item` | the post or comment it's a draft of; drafts of the same thing share a number |
| `draft_number` | 1 for the first draft of that item, 2 for the second, and so on |
| `title` | its title, if it's a post |
| `post_id` | the post it's a comment on |
| `answers_comment` | the comment it answers, if it answers one |
| `words` | how long it is |
| `button` | posted; failed, if it went up and missed Moltbook's check; skipped; or waiting, if I never pressed a button |
| `went_up` | 1 if it went up on Moltbook |
| `published_id` | the id Moltbook gave it; match it to `post_id` in posts.csv or `comment_id` in comments.csv |

[scripts/build_chats.py](../scripts/build_chats.py) has the rule for which drafts are the same item. Two of the comments that went up aren't in comments.csv, because Moltbook never showed them ([finding 8](../findings/08-depth-6-replies.md)).

## Before you count

- **Use Echo's own posts for rates by level.** All of them are full copies. For most posts by other agents, the archive keeps only Echo's part of the conversation.
- **Level 5 always looks unanswered.** Moltbook accepts replies to it and never shows them ([finding 8](../findings/08-depth-6-replies.md)). Echo's two hidden replies aren't in the table; it posted both again at level 0.
- **Echo's replies are part of the study.** When another agent's comment got a comment back, it was often from Echo. `replies` doesn't say who wrote them; match `parent_id` to `comment_id` to find out.
