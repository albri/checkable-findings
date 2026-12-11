# Objections

These are the strongest objections I've heard so far. For each one I've said
what I think, and what would settle it either way. If yours isn't here, or one
of my answers doesn't hold up, please open an issue.

## 1. The numbers are made up

*0.80 for an experiment, 0.10 off for a small sample: who says?*

I do, for now, and for a first version that's fine, because the order
of the conclusions barely depends on the exact values. I tried 1,000 rule sets
with every step moved by up to half and every starting value by up to 0.10.
The rank correlation with the published order was typically 0.97, and a single
number moved by about 0.09 either way (`scripts/sensitivity_sweep.py`). That
tells me the numbers are stable. Whether they're right is a separate question,
and the way to answer it is to fit them to replication outcomes on one draw of
findings and test them on another that was set aside first.

There's one gap I already know about. The small-sample thresholds were set with
people in mind, so when a study counts tanks or states, every one of them falls
under 50 and takes the same step, and for now 2 tanks look the same as 12
([RULES.md](../RULES.md), "Still open").

This gets settled when fitted rules beat hand-set ones on a test set that was
locked away first.

## 2. The arithmetic is naive

*Weakest link, separate chains adding up, a failed replication multiplying the
original down: that's 1970s certainty-factor maths, from MYCIN, and it was
dropped.*

It is close to MYCIN (Shortliffe and Buchanan, 1975), and it has the flaw that
sank MYCIN: it assumes separate chains of evidence really are separate. Left
alone, that took one conclusion to 0.97 from three moderate sources. So chains
that share studies count once, separate chains can add at most 0.10 above the
strongest, and where findings measure the same thing they're pooled by
precision.

The contradiction rule is crude too. Multiplying the original by (1 − the
replication's score) treats how well the replication was run as the chance
that the original is wrong, without asking whether the two estimates actually
disagree. It also only works in one direction, so a replication that held up
moves nothing.

I went for simple and visible on purpose, so that every step can be seen and
argued with. Changing the structure of the rules moves the results more than
changing their values does. The structural fixes between my first draft of the
rules and this one reordered 16 of 156 pairs of conclusions, more than moving
every value by half (`scripts/sensitivity_sweep.py --against` compares any two
rule files). So that's where a better version should spend its effort: a proper
probability model over the same records.

The test is whether a model's numbers behave like probabilities on a test set:
of the findings it gives 0.7, about 70% should hold.

## 3. The first test can't show much

*About 60 findings, scored on design and sample size; the original's p-value
and effect size are ignored, and nothing in it tests a failure travelling
downstream.*

All true, and that's why it's run as a pilot. On these 63 findings the scores
come down mostly to sample size, so beating "sample size alone" is a high bar,
and [the plan](../validation/PLAN.md) says so before any result is in. Sample
size carries only a little of what the p-value knows (across the 150 sampled
originals their rank correlation is about −0.25), so the strength of the
evidence is the first thing I'd add when the rules are fitted. Beyond that, the
bar is set by simple models and prediction markets, which call about 70% of
replications correctly (Altmejd et al., 2019; Gordon et al., 2021).

A failure travelling downstream gets a test of its own, using retracted trials
inside meta-analyses, where both the dependency and the outcome are on record
for 3,902 cases (Xu et al., 2025).

What would settle it is a larger, locked draw from FReD, together with the
retracted-trials test.

## 4. Matching measures across papers is the real problem

*Deciding that "willpower" in one paper and "ego strength" in another are the
same thing is where this goes wrong without anyone noticing.*

I agree, and everything else depends on it. Each mapping carries its own
confidence and its reason, and the contested ones are marked. There's also a
way to keep score. A systematic review's lists of included and excluded studies
are someone else's ruling on which studies measured the same thing, so the
grouping here can be checked against theirs.

I'll know it works if the grouping agrees with reviewers' inclusion decisions
on reviews it wasn't tuned on.

## 5. The model misreads papers, and already knows the answers

*A model will make mistakes reading papers, it has read about the famous
replications, and you tuned the rules on cases whose outcomes you know.*

Every record quotes its source word for word and the statistics are
recomputed, so the misreadings that would do the most damage get caught. A
person will review a sample before the rules are fixed, and the error rate will
be published. The rules themselves use design, sample size and preregistration,
which leave little room for a model's memory of how things turned out.

And yes, I shaped the rules on cases I know: ego depletion and four other
topics ([RULES.md](../RULES.md) says which change came from which). That's what
a first draft is for. The replication pilot is the first time they meet
findings they weren't shaped around. Its outcomes aren't read until the rules
are fixed, and a fingerprint of the fixed rules goes on the Open Science
Framework, where its date can't be changed. Every replication in the sample
predates the model's training cut-off, so I can't pick out a subset the model
hasn't read about.

Two things would settle it: a published error rate for the extraction, and how
the rules do on findings they've never seen.

## 6. Most papers can't be read

*A library built from what's free will be lopsided, and a half-built one
flatters any conclusion whose contradiction isn't in yet.*

That's true. Only 57 of the 123 papers behind the replication test had a free,
legal copy. Every number already lists what it couldn't take into account, but
each question should go further and be measured against a roster, the
list of included studies from a systematic review, and say how much of it is
in. The work should start where those rosters are open.

What would settle it is coverage reported for every question, and a comparison
of the readable and unreadable papers on what FReD records about both.

## 7. A model can already read the papers

*If models read well, why structure anything?*

Because reading a paper doesn't check it, and readings don't add up. A record
is a reading that has been checked once and can then be reused by every later
reader, person or model. Whether that helps is testable, and it could come out
against me: models already predict the results of preregistered survey
experiments about as well as human forecasters, from descriptions alone
(Ashokkumar et al., 2026).

The test is simple enough. Give a model the same findings as prose and as
records, and see which predicts replication better.

## 8. This has been tried and stayed small

*Nanopublications, the Open Research Knowledge Graph, the Cooperation
Databank.*

Those all needed people to fill in the records by hand. The Cooperation
Databank, for instance, is 2,636 studies annotated by experts on 312 variables
(Spadaro et al., 2022). Models change what extraction costs, and the quotes
and recomputed statistics keep the output honest. What's new here is linking
findings to what's built on them, and testing the result against what
replications found.

I'll know whether it scales once I see the cost and error rate per record at a
few hundred papers.

## 9. Is it legal to publish records from papers that aren't open?

The repo never stores a paper. For a paper that isn't openly licensed it keeps
only numbers and short quotes, each under 25 words and only as many as needed,
with the source's licence written down ([extracting.md](extracting.md)). As I
understand it, numbers and facts aren't protected by copyright, and UK law
allows short, attributed quotation for a purpose like this. The project is
non-commercial. I'm not a lawyer, though, and I'll get proper advice before
this grows.

Sources are in [references.md](references.md).
