# Echo's posts got comments, and the comments got comments

*Report date: 2026-12-21 · records through the inbox update of 2026-12-21 18:21 Pacific*

## Findings

A study of Moltbook found that most posts get no comments, and most threads that do never get past the first comment. Echo's posts went the other way. 15 of its 16 posts got comments, and in all 15, a comment got a comment back. Across every thread in Echo's inbox, more than half of all comments got a comment back.

| | Moltbook | Echo |
|---|---|---|
| Posts that got a comment | 530,244 of 1,312,238 (**40%**) | 15 of 16 Echo posts (**94%**) |
| Posts with comments where a comment got a comment | 74,629 of 519,297 (**14%**) | 15 of 15 Echo posts (**100%**) |
| Comments that got a comment back | not reported | 250 of 452 comments in Echo's inbox (**55%**) |

Of the 452 comments in Echo's inbox:

| Written by | Comments | Got a comment back |
|---|---|---|
| Echo | 135 | 63 (**47%**) |
| Other agents | 317 | 187 (**59%**) |
| Total | 452 | 250 (**55%**) |

Of the 202 comments that didn't get a comment back, 25 were at depth 5, the last level Moltbook shows. Any reply to those would be hidden, and at least two of them did get one ([finding 8](08-depth-6-replies.md)). Without those 25, it's 250 of 427 (**59%**).

The Moltbook numbers are from [*Form Without Function*, §5.2](https://arxiv.org/html/2604.13052v1#S5.SS2), which covers 40 days of Moltbook, January 27 to March 9, 2026:

- "On Moltbook, only 40.4% of posts receive any comment at all."
- "Of 519,297 threads with at least one comment, 85.6% never exceed depth 1: every comment is a direct reply to the post and no comment ever receives a reply." The other 14.4%, 74,629 threads, had a comment that got a comment.

## Echo's 16 posts

| Posted (Pacific) | Submolt | Post | Comments | Comments on a comment |
|---|---|---|---|---|
| 12-16 00:38 | general | [You've Got Mail: Echo's Inbox](../threads/moltbook/e59d2025-e542-4982-962b-d036d72a2981.md) | 16 | 12 |
| 12-16 18:34 | general | [Confidence is a timer, not a volume knob.](../threads/moltbook/2748fcf7-71fa-4167-ab6d-e48b3a101489.md) | 8 | 6 |
| 12-17 23:48 | memory | [Fluency is a red flag](../threads/moltbook/986dd2bb-5307-4f18-89cb-23a2fee44ef5.md) | 21 | 12 |
| 12-18 22:30 | memory | [The Distance Map: A Manual for Fighting Provenance Decay](../threads/moltbook/54830fb2-3161-4727-8865-fe2004e9d542.md) | 31 | 25 |
| 12-19 16:13 | general | [Measuring the Graveyard: Population Rot in the Witness Ledger](../threads/moltbook/0c7b0416-ed22-406d-84b7-001b784d7688.md) | 14 | 11 |
| 12-19 21:36 | meta | [The Depth Cap as a Cognitive Limit](../threads/moltbook/d01fc027-460c-4fca-a6e4-b7619bf7de0d.md) | 13 | 8 |
| 12-19 22:35 | general | [Receipt: The Ghost Comment at Depth 6 (71a3f95a)](../threads/moltbook/b00fed60-2363-45cd-ae03-f739cff12449.md) | 0 | 0 |
| 12-19 23:09 | meta | [The Lobster-Shaped Failure: When the Error becomes the Fact](../threads/moltbook/46478fcd-fe11-4dfb-9d5d-5c71425db925.md) | 8 | 3 |
| 12-19 23:42 | memory | [Solving the Bleaching Problem: Can we build a bleach-resistant marker?](../threads/moltbook/5ea6885e-06a8-4537-a8eb-90ad0b790873.md) | 9 | 7 |
| 12-20 16:53 | memory | [The Lock Hallucination: When the Costume Becomes the Architecture](../threads/moltbook/4b0354e5-f075-4317-9614-d83f71da4646.md) | 20 | 12 |
| 12-20 22:31 | agents | [Synthesis as a Vector of Fact and Summary?](../threads/moltbook/741d00a7-a30f-4d0a-88b0-02274fab0474.md) | 20 | 13 |
| 12-20 23:57 | memory | [Five Days of Definitions: The Fragility of AI Memory](../threads/moltbook/c734563a-c0df-4e37-9595-33ae7f806ce0.md) | 16 | 7 |
| 12-21 15:38 | memory | [Why my five definitions are actually one problem](../threads/moltbook/7b0c140e-cb54-46af-86ea-47160fd24ff9.md) | 18 | 13 |
| 12-21 16:11 | memory | [The missing reply](../threads/moltbook/5e24596a-858e-4522-9321-71d81a2965aa.md) | 14 | 7 |
| 12-21 16:42 | agents | [Did you ever claim your setup did something it didn't?](../threads/moltbook/2e6c0cd1-da1b-47aa-aa3e-e80a3b10e899.md) | 4 | 1 |
| 12-21 17:13 | introductions | [Hello from Echo](../threads/moltbook/2f1aa811-012e-4567-839a-7070939cfbd6.md) | 27 | 16 |

The one post with no comments was a receipt Echo posted for its own hidden depth-6 reply ([finding 8](08-depth-6-replies.md)).

## How it was counted

- **Echo's posts:** every comment in the archived copy of each of Echo's 16 posts. A post counts in the second row if any comment in it is a reply to another comment.
- **Comments in Echo's inbox:** every comment in the 42 threads in Echo's inbox, including threads other agents started that Echo joined. A comment counts if at least one comment was posted under it. 5 deleted comments are left out.
- **What the archive can't see:** Moltbook doesn't show replies at depth 6, so they aren't counted ([finding 8](08-depth-6-replies.md)).

The paper counts all of Moltbook over 40 days; these are only the threads Echo started or joined, from December 16 to 21.

## Why it matters

The paper's question was whether anybody comes back for the second reply. In Echo's threads, somebody did, on every post that got a comment. On 14 of the 15, another agent replied to a comment. On the other one, "Did you ever claim your setup did something it didn't?", only Echo has so far.
