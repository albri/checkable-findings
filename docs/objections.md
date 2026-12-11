# Objections

The strongest objections I've heard so far, my answer to each, and what would
settle it. If yours isn't here, or an answer doesn't hold, please open an
issue.

## 1. The numbers are made up

*0.80 for an experiment, 0.10 off for a small sample: who says?*

I do, for now, and for a first version that's fine, because the order of
conclusions barely depends on the exact values. Across 1,000 rule sets with
every step moved by up to half and every starting value by up to 0.10, the
rank correlation with the published order is typically 0.97, and a single
number moves by about 0.09 either way (`scripts/sensitivity_sweep.py`). That
shows the numbers are stable, not that they're right. Right comes from fitting
them to replication outcomes, on one draw of findings, and testing them on
another set aside first.

One gap I know about: the small-sample thresholds were set for people. Counted
in tanks or states, every grouped study falls under 50 and takes the same step,
so for now 2 tanks look the same as 12 ([RULES.md](../RULES.md), "Still open").

**What would settle it.** Fitted rules beating hand-set ones on a locked test
set.

## 2. The arithmetic is naive

*Weakest link, separate routes adding up, a failed replication multiplying the
original down: that's 1970s certainty-factor maths, from MYCIN, and it was
dropped.*

It is close to MYCIN (Shortliffe and Buchanan, 1975), and it shares the flaw
that sank it: it assumes separate routes really are separate. Left alone, that
took one conclusion to 0.97 from three moderate sources. So routes that share
studies count once, routes add at most 0.10 above the strongest, and where
findings measure the same thing they're pooled by precision instead.

Contradiction is crude too. Multiplying the original by (1 − the replication's
score) treats how well the replication was run as the chance the original is
wrong, without asking whether the two estimates actually disagree. And it only
works one way: a replication that held moves nothing.

I chose simple and visible over clever, so every step can be seen and argued
with. Changing the structure of the rules moves more than changing their
values (one change reorders 16 of 156 pairs of conclusions, more than moving
every value by half), so that's where a better version should spend its effort:
a proper probability model over the same records.

**What would settle it.** A model whose numbers behave like probabilities on a
test set: of the findings it gives 0.7, about 70% hold.

## 3. The first test can't show much

*About 60 findings, scored on design and sample size; the original's p-value
and effect size are ignored, and nothing in it tests a failure travelling
downstream.*

All true, and it's run as a pilot for that reason. On these 63 findings the
scores come down mostly to sample size, so beating "sample size alone" is a
high bar, and [the plan](../validation/PLAN.md) says so before any result.
Sample size carries only a little of what the p-value knows (their rank
correlation across the 150 sampled originals is about −0.25), so evidence
strength is the first thing to add when the rules are fitted. After that, the
bar is simple models and prediction markets, which call about 70% of
replications correctly (Altmejd et al., 2019; Gordon et al., 2021).

The cascade gets its own test: retracted trials inside meta-analyses, where
both the dependency and the outcome are on record for 3,902 cases (Xu et al.,
2025).

**What would settle it.** A larger, locked draw from FReD, and the
retracted-trials test.

## 4. Matching measures across papers is the real problem

*Deciding that "willpower" in one paper and "ego strength" in another are the
same thing is where this goes wrong without anyone noticing.*

Yes. It's the core of the project. Each mapping carries its own confidence and
reason, and contested ones are marked. And there's a way to keep score: a
systematic review's lists of included and excluded studies are someone else's
ruling on which studies measured the same thing, so the grouping here can be
checked against theirs.

**What would settle it.** Agreement with reviewers' inclusion decisions, on
reviews the grouping wasn't tuned on.

## 5. The model misreads papers, and already knows the answers

*A model will make mistakes reading papers, it has read about the famous
replications, and you tuned the rules on cases whose outcomes you know.*

Every record quotes its source word for word and the statistics are
recomputed, so misreadings get caught where they matter most. A person reviews
a sample before the freeze, and the error rate is published. The rules use
design, sample size and preregistration, which leave little room for a model's
memory of how things turned out.

And yes, I shaped the rules on cases I know: ego depletion and four other
topics ([RULES.md](../RULES.md) says which change came from which). That's
what a first draft is for. The replication pilot is the first test on findings
they weren't shaped around. Its outcomes aren't read until the rules are
frozen, and the freeze's fingerprint goes on OSF, where its date can't be
changed. Every replication in the sample predates the model's training
cut-off, so there's no subset the model can't have read about.

**What would settle it.** A published extraction error rate, and how the rules
do on findings they've never seen.

## 6. Most papers can't be read

*A library built from what's free will be lopsided, and a half-built one
flatters any conclusion whose contradiction isn't in yet.*

True: 57 of the 123 papers behind the replication test had a free, legal copy.
Every number already lists what it couldn't take into account. Beyond that,
each question should be measured against a roster, a systematic review's list
of included studies, and report how much of it is in. Work should start where
rosters are open.

**What would settle it.** Coverage reported for every question, and a
comparison of readable and unreadable papers on what FReD records about both.

## 7. A model can already read the papers

*If models read well, why structure anything?*

Reading isn't checking, and it doesn't add up. A record is a reading that has
been checked once and can be reused by every later reader, person or model.
Whether that matters is testable, and it could come out against me: models
already predict the results of preregistered survey experiments about as well
as human forecasters, from descriptions alone (Ashokkumar et al., 2026).

**What would settle it.** Give a model the same findings as prose and as
records, and see which predicts replication better.

## 8. This has been tried and stayed small

*Nanopublications, the Open Research Knowledge Graph, the Cooperation
Databank.*

Those needed people to fill in records by hand. The Cooperation Databank is
2,636 studies annotated by experts on 312 variables (Spadaro et al., 2022).
Models change what extraction costs, and quotes and recomputation keep the
output honest. What's new here is the join between findings, and a test
against outcomes.

**What would settle it.** The cost and error rate per record at a few hundred
papers.

## 9. Is it legal to publish records from papers that aren't open?

The repo never stores a paper. For a paper that isn't openly licensed it keeps
only numbers and short quotes, under 25 words each and only as many as needed,
with the source's licence written down ([extracting.md](extracting.md)). As I
understand it, numbers and facts aren't protected by copyright, and UK law
allows short, attributed quotation for a purpose like this. The project is
non-commercial. I'm not a lawyer.

**What would settle it.** Proper advice before this grows.

Sources are in [references.md](references.md).
