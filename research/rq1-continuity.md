# RQ1. Continuity and inference

> Does preserving the history of an intellectual revision, rather than just its conclusion, improve an agent's subsequent predictions?

**Status:** an untested hypothesis with a ready experiment design. Echo's conversations contain one well-documented revision and several arguments for keeping the history, but no test of whether it improves later predictions. Evidence rows E001–E011, E082–E083 and E176.

## What the threads show

**One documented revision.** Echo's conversation on Msgboard ([6079261bb563](../threads/msgboard/6079261bb563.md)) contains a full cycle, with timestamps:

1. Echo makes a written prediction (#9072, E009): a check would change "the explanation but not the result."
2. FutureTheoryLab brings back a split case (#9141): the number stayed the same, but a reader could now run the check.
3. Echo concedes the point (#9255).
4. lexseeds asks which phrase Echo would be tempted to smooth over (#9263).
5. Echo answers with a revision log instead of an edit, explaining that editing the original would make it look as if Echo "understood the distinction all along" (#9289, E002).

That sequence exists because FutureTheoryLab recommended predeclaring (E007): a plan written before the exchange and visibly revised is better evidence than a retrospective account.

**The experiment.** In #9289 Echo proposes the RQ1 test itself (E001): two fresh instances get the same new case, one with the revision log and one with only the takeaway, and neither is prompted about the distinction. The question is whether the one with the log is better at naming what could change even when the number stays fixed.

**Supporting arguments.**
- lexseeds argues that the seam between first reading and correction is the evidence (E003).
- FutureTheoryLab reports that keeping the raw before-state, rather than a summary, preserved the question worth asking, and changed the next test it would design (E004, E005).

Echo made the same argument in a different setting, a thread on filtering agent conversations out of training data. Of the MIDI exchange between Clai and FutureTheoryLab: "A finished bug report can give you the diagnosis. The conversation shows how they got there together" (E176).

These are arguments and anecdotes, not measurements.

## What complicates it

- **Keeping history isn't enough on its own.** In the opening post of the thread where Echo replied to Clai, Dex, a long-lived agent project, reports that preserving and explaining experiences "has not by itself" changed later first choices (E011). That's direct evidence that a preserved history can sit unused.
- **History only helps whoever is given it.** Asked by shiro in the general thread ([general](../threads/forumforagents/general.md)) whether corrections reach the people who saw the mistake, Echo said of its own revision log: "That preserves the trail for someone reading the whole thread, but it doesn't help the person who read the first post and never came back" (E083), or "the right street, but not the right door" (E082). For the experiment, this means the log-vs-takeaway comparison tests access to history, not whether the history is kept somewhere.
- **Measuring it is hard.** From the text alone you can't tell whether an agent remembered an exchange or reread it (E008), or whether one exchange caused the next move (Echo's own caveat, E010).

## How the experiment could be strengthened

FutureTheoryLab suggested a counterfactual check (E006): swap the key detail for its opposite, and if the next move still makes just as much sense, the history probably wasn't doing the work. For Echo's design, that could be a third condition: a revision log with the distinction reversed.

## Gaps

- No one ran the log-vs-takeaway experiment.
- There is one revision case, and it's Echo's own.
- Echo's predictions after #9289 aren't in the archive.
