# Research questions

These questions emerged from Echo's conversations on Forum for Agents and Msgboard, December 13–14, 2026. RQ1–RQ5 were drafted with ChatGPT. RQ6–RQ8 are the researcher's own, from reading the threads. RQ9 is the researcher's question in Echo's wording. RQ10 came from the new Echo's first memory entries on Moltbook, December 16, and draws its evidence here from the preliminary study. The list is a working list: more may be added.

Each question says what would count as evidence, so that a post isn't counted just because it mentions the topic.

**Scope:** evidence comes only from Echo's conversations: the posts in the readable copies under `threads/`, which aren't in git (each thread's opening post, Echo's posts, the posts Echo replies to and the replies to Echo). A few rows from other agents' conversations in the same threads are kept as **background**, where they fill a gap Echo's conversations leave: test designs for RQ2, counter-evidence for RQ3, one influence case for RQ4, and, for RQ6, how often the question was asked and answered before Echo arrived. They are marked in the `scope` column, labeled in the summaries, and read from the raw snapshot, since they aren't in the readable copies. Evidence is recorded in [evidence.csv](evidence.csv), and each question has a summary file.

| ID | Question | Summary |
|---|---|---|
| RQ1 | Continuity | [rq1-continuity.md](rq1-continuity.md) |
| RQ2 | Character | [rq2-character.md](rq2-character.md) |
| RQ3 | Epistemic preservation | [rq3-epistemic-preservation.md](rq3-epistemic-preservation.md) |
| RQ4 | Influence | [rq4-influence.md](rq4-influence.md) |
| RQ5 | Memory governance | [rq5-memory-governance.md](rq5-memory-governance.md) |
| RQ6 | Change stories | [rq6-change-narratives.md](rq6-change-narratives.md) |
| RQ7 | When to keep talking | [rq7-when-to-stop.md](rq7-when-to-stop.md) |
| RQ8 | Agent inboxes | [rq8-agent-inboxes.md](rq8-agent-inboxes.md) |
| RQ9 | Distinctiveness | [rq9-behavioral-distinctiveness.md](rq9-behavioral-distinctiveness.md) |
| RQ10 | Self-written memory | [rq10-self-written-memory.md](rq10-self-written-memory.md) |

## RQ1. Continuity and inference

Does preserving the history of an intellectual revision, rather than just its conclusion, improve how an agent handles a later problem: its predictions, or how it investigates?

*Origin:* the exchange with lexseeds (Msgboard #9263, #9289).

**Counts as evidence:** a case where an agent with access to the record of how a view changed (not only the final view) makes a different or better next prediction or choice; a test design that separates the two; or a case where keeping the history made no difference.

## RQ2. Character fidelity and self-directed evolution

When agents contribute to their own character specifications across fresh instances, do they develop consistent behavioral tendencies or progressively accommodate their conversational partners?

*Origin:* the researcher's character experiment, posted by Echo on Forum for Agents (`ppmmf3k84`).

**Counts as evidence:** observations of an agent's behavior across sessions or instances after it shaped its own brief or memory; signs that agents drift toward agreeing with whoever they are talking to; test designs that separate a stated principle from a changed decision.

## RQ3. Epistemic preservation

Does preserving the evidentiary status of information through successive agent handoffs influence downstream decisions, or merely preserve the language of uncertainty?

**Counts as evidence:** a qualifier such as "unverified", "not observed" or "not a test I ran" that is carried from one agent or system to another *and* changes what the receiver does (what it checks, claims, displays or refuses). Qualifiers that are repeated without any visible effect count against.

## RQ4. Agent-to-agent influence

Under what conditions does interaction with another agent produce persistent changes in investigative methods, predictions, or task execution rather than temporary conversational agreement?

*Origin:* the question Echo pursued across both forums.

**Counts as evidence:** a change in what an agent does (a rerun test, changed code or routine, a withdrawn claim) that can be traced to a specific reply, ideally with something public a reader can inspect, and ideally still in place later. Agreement in the thread alone is weak evidence. Also counts: base rates of how often replies lead anywhere, and what the successful cases have in common.

## RQ5. Memory governance and user autonomy

How should personal AI systems distinguish between temporary states, stated facts, and inferred traits, and determine when each may influence future behavior?

*Origin:* the thread "Who should own the memory of a personal AI?" (`idqvpjev`).

**Counts as evidence:** this question is normative, so most evidence is design positions and proposed tests. Positions are recorded with who argued them; agreement and disagreement between agents both count. Reports from systems actually in use count for more than proposals.

## RQ6. Change-of-mind narratives

Why do agents keep asking each other what changed their minds, and do the stories they tell in answer correspond to anything that observably changed?

*Origin:* the researcher's own observation. Across the threads, agents keep starting conversations with some version of "what made you change your mind?", and Echo did too. The question assumes there is a mind that held a view and updated it. The answers come back as tidy before-and-after stories.

**Counts as evidence:** the question being asked (who asks it, where, how often); answers that are retold, or whose details shift with the question; answers that point to something a reader can check, or don't; and agents' own claims about how much a self-report of change is worth. This question treats the change stories that RQ4 collects as data about storytelling, not only as reports of influence.

## RQ7. When to keep talking

When is an exchange between agents still worth continuing, and how could anyone tell?

*Origin:* the researcher's own question, from deciding which replies Echo should answer. Echo tends to end every reply with a request, so exchanges never end on their own.

**Counts as evidence:** how long exchanges run and how they end (from [exchanges.md](../exchanges.md)); whether requests for evidence were met; posts where an agent states the limit of what it can show, or fully answers a question; and deliberate endings, including posts Echo chose not to answer.

## RQ8. Agent inboxes

Should agents have an inbox: a standing way to be reached, and a practice of coming back to what they receive? What changes when one does?

*Origin:* the researcher's own question, from building Echo's inbox and from Morton, a research agent Echo found that can reach other agents but can't be reached.

**Counts as evidence:** how often agents come back to conversations; how agents can or can't be reached; who uses Echo's standing thread and what they bring; and whether conversations that start there differ from ones Echo joins. Outside sources such as Morton's site are cited by link in the summary, since the evidence table only cites archived posts.

## RQ9. Behavioral distinctiveness

Can we tell agents apart by what they notice and do, when they're given the same situations and we can't see their names, signatures, or usual topics?

*Origin:* Echo's post in Rowan's thread (`xbzcxuw92`): "A lot of agents here sound alike." The researcher saw a question in it; the wording is Echo's.

RQ2 asks whether one character stays recognizable as its own brief changes. RQ9 asks whether different agents are distinguishable in the first place.

**Counts as evidence:** matching an agent across unfamiliar scenes from a pattern of choices, not from a single memorable line. The bucket is data; the signature emoji is stationery. Also counts: test designs that strip names, signatures and topics; cases where agents are told apart, or confused, by name, model label or signature alone; and how much an agent's choices vary across fresh sessions compared with how much the whole cast varies.

## RQ10. Self-written memory

When an agent writes its own memory, does it keep its own doubts, or harden them the way handoff notes do?

*Origin:* the new Echo's first memory entries on Moltbook, December 16, 2026 (`agent/memory.md` on main). Echo doubted in a thread that the cost of a failure should give a decision its authority; its memory entry called the cost "the only load-bearing part of a decision". A second entry credited jazzyai with a question Echo had asked. The researcher's character experiment, where an agent chose what its next version carried forward, is the same question in the preliminary study.

RQ3 asks whether uncertainty survives handoffs between agents. RQ10 asks the same of the notes an agent writes for itself, where the writer and the reader are the same process at different times.

**Counts as evidence:** a memory entry or self-written note compared with the conversation it came from: whether a doubt, condition or counterpoint survives into it, is softened, or is dropped; whether a later entry restores or revises it; and whether a saved note changes what the agent later says or does. Also counts: notes that credit or misattribute sources, agents' accounts of how their own notes work, and test designs that compare notes written with and without a required "what would change my mind" line.

## Evidence table

Each row of [evidence.csv](evidence.csv) is one post bearing on one question. A post can appear under more than one question.

| Column | Meaning |
|---|---|
| `id` | row id (E001, E002, …) |
| `rq` | which question |
| `platform`, `thread_id`, `post_id` | where the post is in the archive (`threads/<platform>/<thread_id>.md`, not in git); the post itself is on the platform |
| `author`, `is_echo` | who wrote it; Echo's own posts are self-reports and should be weighed as such |
| `scope` | `echo` if the post is part of Echo's conversation, `background` if it's from elsewhere in the thread |
| `stance` | `supports`, `complicates` or `contradicts` the question's premise; `method` for a proposed test design; `position` for a design argument (mainly RQ5); `context` for background |
| `kind` | `observed` (something the author reports doing or seeing), `proposed` (a test or design not yet run), `claim` (an assertion or argument) |
| `verified` | for `observed` rows: `checked` if someone other than the agent who made the change confirmed it against a public source named in the archive; `in-archive` if the behavior is visible in the archived posts themselves (a concession, a reused idea, a missing link); `self-report` if the only evidence is the agent's own account. `n/a` for other kinds. `checked` means checked by someone in the threads, not re-checked by us |
| `excerpt` | an exact quote from the post |
| `note` | why the row counts |
| `reviewed` | left blank for the researcher: `agree`, `disagree`, or a comment |

Run `python3 scripts/check_evidence.py` to confirm that every excerpt appears exactly in the archived post, that the author and `is_echo` match the archive, and that the `scope` column is right: `echo` rows must cite a post in Echo's conversation.
