# Rules, version 0 (9 December 2026)

These rules turn evidence into a confidence between 0 and 1. They were written
before any outcome was looked at, and they're meant to be argued with. To change
them, add a new dated file in `rules/` instead of editing `rules/v0.yaml`, so
results under each version can still be compared.

The numbers are a starting point, not something already tested. The point of version 0 is that
every number can be traced and challenged.

## 1. A finding's starting confidence comes from how it was measured

Start from the design:

| Design | Start |
| --- | ---: |
| Randomised experiment | 0.80 |
| Meta-analysis | 0.80 |
| Quasi-experiment | 0.70 |
| Observational study | 0.60 |
| Link found in place data and tested on held-out places | 0.60 |
| Case report | 0.30 |

Then step down:

- **Too few people, or too wide an interval:** −0.10 under 100 people (or a 95%
  interval for d wider than 0.8); −0.20 under 50 people (or wider than 1.2). Only
  one of these applies, because sample size and interval width measure the same
  thing.
- **Not preregistered:** −0.10. "Unclear" counts as not preregistered, and is
  flagged.
- **A reported p-value that doesn't recompute and lands on the other side of
  .05:** −0.20. Smaller arithmetic slips are reported but don't change the number.
- **Risk of bias judged high:** −0.10 for the worst area judged `high` (RoB 2)
  or `serious` (ROBINS-I), −0.20 for `critical`. Only the worst area counts.
  The area "selection of the reported result" is skipped when the finding
  already lost 0.10 for not being preregistered, so the same worry isn't
  counted twice. No record has these judgements yet, so this moves no number
  today.
- Nothing goes below 0.05.
- **Retracted:** a finding is set to 0.02 when a retraction notice links to it
  or to its source (`<notice> retracts <source>`). Corrections and expressions
  of concern are recorded but move nothing in version 0.

**Funding, conflicts of interest, and whether data and code are shared** are
recorded as facts, with the source's own words. Version 0 doesn't count them
(`declared: {}` in the rule file). They may matter, but by how much is a
question for the test against replications, not something to assume.

**Each step is filed under one of GRADE's five reasons** for trusting evidence
less, so the report can show them that way:

| GRADE reason | Steps in version 0 |
| --- | --- |
| Risk of bias | not preregistered; a p-value that changes the conclusion; risk-of-bias judgements; for a link found in data, the placebo check and the tool's warnings |
| Inconsistency | for a link found in data, the early and late halves |
| Indirectness | a conclusion reaching beyond its evidence: flagged, not scored (see below) |
| Imprecision | too few people or places, or too wide an interval |
| Publication bias | not assessed in version 0 |

**Every finding also lists what isn't known about it**: risk of bias not
assessed, preregistration not stated, funding or conflicts not stated, how many
analyses were tried. A conclusion lists the premises not read yet. The number
is only as complete as that list allows.

For a link found in data (such as linkfinder's), the sample is the number of
held-out places, so 40 counties count like 40 people. Two more steps apply:

- **Not at least twice as strong as the placebo** (the same pair with the months
  shifted): −0.20. Slow trends could explain it.
- **Points different ways in the early and late halves of the period:** −0.20.

A link that passes both loses nothing for them. A check that couldn't be run
(too few months for the placebo, say) costs 0.10, half the cost of failing it. A
control, such as rain, is shown beside the number but doesn't change it. A link
that loses more than half its strength once the control is removed is flagged.

The tool that found a link may raise warnings about it: one side is a share of a
whole, looks smoothed, is modelled, shares a yardstick with the other, or is
recorded as made from the other side's source. Only the last costs anything
(−0.30), because then the link may be built in. The rest are shown.

A link used as a forecast (does knowing X improve a forecast of Y in places it
wasn't fitted on?) starts at 0.60 like any observational finding, and loses 0.20
if it doesn't beat the baseline forecast in most places, reliably. These rules for links were
added on 9 December 2026, the same day as the rest, before any freeze. No
earlier number changed.

These loosely follow GRADE, the system medicine uses to rate evidence.

## 2. A chain is as strong as its weakest link

A conclusion rests on one or more routes. A route needs all of its premises,
so it takes the lowest of them and of its own step:

```
route = min(step, premise 1, premise 2, ...)
```

How strong a step is depends on what kind of step it is, unless someone has
judged a particular step and written down why (`steps:` in the rule file):

| Role | Meaning | Step |
| --- | --- | ---: |
| supports | the conclusion restates the evidence | 1.0 |
| assumes | the conclusion takes this as given | 1.0 |
| extends | the conclusion goes a step beyond it | 0.8 |
| applies | the conclusion uses it somewhere new | 0.8 |

A link that only **mentions** a paper moves nothing.

**A conclusion's premises are the links recorded in its own source's file:**
what its authors say it rests on. Another source can go against it, replicate
it or retract it, but can't add to its support. (Whether later supporting
evidence should count is an open question below.)

## 3. Independent routes add up

Two separate ways of supporting a conclusion make it stronger than either alone:

```
confidence = 1 − (1 − route A) × (1 − route B) × ...
```

Routes count as independent only if they don't share a sample, a lab or a
dataset. Routes that do share one count once, at the strongest of them.

## 4. Failures travel downstream

When a finding contradicts another finding or a conclusion, the contradicted
one's confidence is multiplied by (1 − the contradicting finding's starting
confidence). A large preregistered replication starting at 0.80 takes a 0.60
finding to 0.12. Everything resting on it is then recomputed with no extra
step.

A replication counts the same way when its authors say the original didn't
hold (`replicates` with `verdict: did_not_hold`). One that held, or gave mixed
results, is recorded but moves nothing in version 0.

The contradicting finding's *starting* confidence is used, so two findings that
contradict each other can't loop. (Version 1 changes this; see change 6
below.)

## What version 0 deliberately doesn't do

- **Scope is flagged, not scored.** A conclusion about "people" resting on
  undergraduates gets a flag, not a lower number. Deciding how much to lower it
  is the obvious next rule to argue about.
- **Unread premises are skipped.** If a conclusion rests on a paper not yet in
  the corpus, the number uses only what can be read, and says how much that
  is. This flatters conclusions that lean on a lot of unread work; the list of
  what isn't read is there so nobody mistakes it for a full picture.
- **No publication bias.** Whether studies with null results went unpublished
  can only be judged across many studies on one question, so it waits for a
  rule that works on a lineup.
- **No decay with age.** An old finding carries the date it was measured; it
  doesn't lose confidence for being old.
- **No authority.** Citation counts, journals and prestige never enter. They're
  a baseline to beat, not an input.

## Version 1 (proposed, 10 December 2026)

Running version 0 on eight ego-depletion papers showed five things wrong with
it, and a test on four other fields (minimum wage, ocean acidification,
ivermectin, LK-99) showed a sixth. Running it over the README's own sources
on 11 December 2026 showed three more (changes 7 to 9): those sources are
mostly observational studies of papers and trials, and version 0 was written
for experiments on people. Version 1
(`rules/v1.yaml`) keeps every version 0 number and adds nine changes, one for
each. Nothing is frozen and no replication outcome has been looked at. Version 0 stays as it was, so the two can be compared side by side:

```bash
uv run cfx confidence --rules v1
uv run cfx why lurquin2016.c2 --rules v1
uv run cfx enters vohs2021 --rules v1
```

**Which changes the replication test would see.** The test scores findings,
not conclusions (see [validation/PLAN.md](validation/PLAN.md)). Changes 1
and 2 change a finding's number. Change 6 can too, but only when a finding that
contradicts another is itself contradicted, which no finding in the corpus is.
Changes 3 to 5 are about conclusions, so freezing version 0 or version 1 makes
little difference to the test, and a lot to what a reader sees. Changes 7 to 9
change a finding's number only when it is recorded as descriptive, counts
something other than people, or is a case report. The frozen test uses version
0, which has none of them.

### 1. A meta-analysis is judged by its interval, not its count of effects

A meta-analysis's sample is the number of effects it pools, not people.
Version 0 treated that as people, so a review pooling 39 effects with an
interval 0.19 wide lost 0.20 as "imprecise (39 people)". Version 1 judges a
meta-analysis by the width of its interval alone, with the same thresholds as
any other finding. A meta-analysis with no interval isn't judged for
imprecision, and its "not known" list says so.

### 2. Hedges' g intervals count too

Version 0 judged the interval of Cohen's d only. Hedges' g is the same kind of
number (d with a small-sample correction), so version 1 judges its interval
too.

### 3. A route narrower than its conclusion steps down

This is GRADE's indirectness. Version 0 flagged a conclusion broader than its
evidence, and only when none of its evidence matched it. Version 1 looks at
each route on its own. Where all of the route's evidence is known to be
narrower than the conclusion on a dimension (population, intervention,
exposure or outcome), the route steps down: 0.10 for one dimension, 0.20 for
two or more. Xu et al.'s general claim, through their own studies of
undergraduates on one task, goes from 0.50 to 0.30.

Two exceptions, decided by Alex on 10 December 2026 after the test on four
other fields:

- **A missing link is a flag, not a step.** Sometimes the vocabulary has no
  link between the conclusion's concept and its evidence's. A review's
  "published studies" and the people its conclusion is about are one example.
  Then nobody knows whether the evidence is narrower, so the number isn't
  lowered. The scope flag asks for a mapping instead. Charging an unknown as
  if it were known indirectness is the same mistake as counting "unclear"
  preregistration as "not preregistered".
- **A conclusion that denies something isn't charged.** That covers "did not",
  "no reliable effect" and "ruled out": a conclusion with `denies: true`, or
  one that answers a question with `no_reliable_effect`. Showing that a
  necessary property is missing settles a claim directly. Narrow evidence
  then isn't indirect at all, as when the LK-99 samples were insulators with
  no transition. The vocabulary can't yet say which evidence is necessary for
  a claim, so for now no denial is charged.
  - The cost is an asymmetry. Lurquin's "ego depletion may not be a reliable
    effect" keeps its own narrow study at 0.80. Dang's "the effect is real"
    would be stepped down for the same kind of evidence.
  - A necessary-evidence relation in the vocabulary would let the rule
    charge only denials that don't rest on one.

### 4. Routes add up, but at most one step above the strongest

Separate routes still add up (`1 − (1 − A) × (1 − B)`), but together they can
raise a conclusion at most 0.10 above its strongest route. In version 0 a few
moderate routes took a general claim to 0.97. GRADE doesn't raise the
certainty of a body of evidence for having more studies in it; this keeps a
little of that, and no more.

### 5. The findings that answer a question count for or against what's said about it

A question in `questions/` fixes what is being estimated, and `cfx
lineup` pools the findings that estimate it. Version 1 gives the pool a
certainty, the way GRADE rates a body of evidence:

| Step | Version 1 |
| --- | ---: |
| Start: the weakest design among the pooled findings | 0.80 for randomised experiments |
| More than half the weight from findings not preregistered (risk of bias) | −0.10 |
| I² above 50%: the findings disagree more than chance allows (inconsistency) | −0.10 |
| More than half the weight lines up only through a concept mapping held below 1 (indirectness) | −0.10 |
| Pooled interval wider than 0.8 (imprecision) | −0.20 |
| Pooled interval takes in both a trivial effect and one of 0.2 (imprecision) | −0.10 |
| Papers chosen by hand, not by a systematic search (publication bias) | −0.10 |

The pool shows an effect when its 95% interval is above zero, and no reliable
effect otherwise. A conclusion that says it answers the question
(`answers: {question, stance}` in its record) is then:

- **supported** when it agrees: the pool joins as one more route. The pool
  shares studies with most other routes, so it usually counts once with them.
- **contradicted** when it doesn't: its confidence is multiplied by
  (1 − the pool's certainty), the same rule as a contradicting finding.

This is how evidence counts when no paper cites the other. Only findings go
into a pool, never conclusions, so a study built on a conclusion can't count
twice for it. Which conclusions answer a question, and which way, is a
judgement made during extraction; seven are tagged so far.

### 6. A rebuttal helps what it defends

In version 0 a contradicting finding counts at its *starting* confidence,
whatever has happened to it since. So a rebuttal never helps what it defends.
In the minimum-wage test, Neumark and Wascher's payroll finding contradicts
Card and Krueger's conclusion (0.60 → 0.24). Card and Krueger's 1998 reply then
contradicts the payroll finding, which drops to 0.36, yet it still counts
against Card and Krueger at 0.60. Card and Krueger ended up below Neumark and
Wascher, the reverse of where that exchange landed.

Version 1 counts a contradicting finding at its confidence *after* its own
contradictions. Card and Krueger's conclusion goes from 0.24 to 0.38. `why`
shows both numbers ("0.36 after its own contradiction; it started at 0.60"),
and `enters` says which contradictor moved.

Version 0 used starting values so that findings contradicting each other
can't loop. Version 1 keeps that rule for loops only. Findings that contradict
each other, directly or through others, count at their starting confidence
against each other, and each gets a note saying so. Everything else counts at
its current value, settled in order: a finding is settled only after every
finding that contradicts it. That order doesn't depend on the order the files
are read in. Iterating round a loop to a fixed point would converge for two
findings but can swing back and forth for longer loops, so it isn't used. No
corpus here has a loop.

### 7. A design is judged against the kind of question

Version 0 starts an observational study at 0.60 and an experiment at 0.80,
whatever is being asked. That is right when the claim is that one thing
changes another, because only assigning the thing at random rules out the
other explanations. It is wrong when the claim is how often, how much or how
many. Nobody can randomise which trials get published or which papers get
cited. Counting them is the design for that question.

So a finding recorded as *descriptive* (`design.question: descriptive`) and
observational starts at 0.80. Everything else still applies: the step for not
being preregistered, imprecision, risk of bias. GRADE does the same thing for
questions of prognosis, where a body of observational evidence starts as high
quality (Iorio et al., 2015).

A finding is descriptive only when the source reports a rate, a count, a share
or a trend as that, and the conclusion built on it doesn't read it as a cause.
An association offered as a reason is a causal claim and keeps the lower
start. A question left out is causal, so no existing record changes.

*Recorded:* `question` on the finding's design. *Not judged yet:* whether the
things counted stand for the things the claim is about. A survey of one
publisher's readers and a random sample of researchers start the same.

### 8. Only people are counted as a sample size

Version 0 takes 0.10 off for fewer than 100 people and 0.20 for fewer than 50.
It applied the same thresholds to anything a sample counted. A study of 74
drug trials was "74 people" and marked small, though 12,564 patients were in
those trials; a study of 70 experiments was small though 119,330 people took
part.

In version 1 the thresholds apply only when the sample counts people. A sample
with a `unit` (trials, papers, replications) is judged by the interval round
its estimate, the way change 1 judges a meta-analysis. If no interval is
recorded, precision isn't judged and the finding says so. That is lenient, on
purpose: nine tools is few, and version 1 won't say so without an interval.
It's listed under what isn't known, where version 0 would have guessed.

*Recorded:* `unit` on the sample.

### 9. A case report doesn't lose twice for being one case

A case report starts at 0.30 because it is one case. Version 0 then took
another 0.20 off for a sample under 50, which counts the same thing twice and
put a carefully traced case at the floor. Version 1 takes no imprecision step
from a case report. It still starts at 0.30.

### What version 1 does to the corpus

| Conclusion | v0 | v1 | Why |
| --- | ---: | ---: | --- |
| Lurquin: ego depletion may not be a reliable effect | 0.97 | 0.80 | Its routes and the pool share studies, so they count once, at the strongest: its own study (a denial, so not stepped down) |
| Dang: the effect is real, small to medium | 0.70 | 0.35 | The nine findings that answer the question pool to d = +0.01 (−0.10 to +0.12), certainty 0.50, which goes against it |
| Vadillo: ego depletion may not be a real effect | 0.91 | 0.70 | Its routes share studies, so they count once, at the strongest |
| Xu: depletion may have more limited effects than published studies imply | 0.85 | 0.79 | Its own studies are narrower than the claim (−0.20); with Carter and McCullough's review the routes add up to 0.79 |
| Dang: the attention video task doesn't reliably deplete | 0.50 | 0.70 | Change 1: its subgroups were marked imprecise for having few effects |

Six meta-analysis findings rise from 0.50 to 0.70 (change 1); Dang's Stroop
estimate, contradicted by Vadillo, goes from 0.15 to 0.21. Under version 1 the
36-lab test (Vohs et al. 2021) is no longer inert: when it enters, Dang's
review goes from 0.49 to 0.35.

In the field guide's toy literature, the scheduling advice (about employees,
from evidence about undergraduates) is unchanged: the vocabulary doesn't link
employees and undergraduates, so that is a flag, not a step. It goes from 0.60
to 0.12, as in version 0. "Fatigue lowers diligence" starts at 0.70 instead of
0.80, because its two routes (0.60 and 0.50) can add up only to 0.70; it still
ends at 0.56. linkfinder's links and the county-floods example don't change.

Changes 7 to 9 move no number in this corpus, the toy one or the four test
fields: no finding is recorded as descriptive, no sample has a unit, and there
is no case report. What they do to the README's own sources is in the README
(`scripts/essay_audit.py --rules v1`).

Change 6 moves no number in this corpus or the toy one: no finding that
contradicts something is itself contradicted. Of the four test fields, it
moves one number, the minimum-wage conclusion above.

### Still open in version 1

- **Meta-analyses are left out of a question's pool**, because they contain
  the same studies. So Dang's review of 142 effects counts for nothing against
  nine studies chosen by hand; the "chosen by hand" step is a blunt answer to
  that. How a review could count without counting its studies twice is open.
- **Should a finding feel the pool?** A study far from the pooled estimate may
  be less likely to replicate. That would reach the replication test, so it
  isn't in version 1.
- **The pool mixes designs.** Boat et al. (2020) tested the same 29 people
  under both conditions, and its d comes from the paired test; the others
  compared separate groups.
- **The pool's thresholds** (half the weight, I² of 50%, 0.2 as the smallest
  effect that matters) are common conventions, not tested ones.
- **A rebuttal of a conclusion doesn't reach back.** Change 6 passes on what
  happens to a contradicting *finding*. When a reply disputes another paper's
  conclusion rather than its numbers (Clements et al. 2023 on Munday et al.
  2022, in the ocean-acidification test), the finding under that conclusion
  still counts in full against whatever it contradicts.

## Open questions

- Should 40 places count like 40 people? Each place adds many months of data,
  and the placebo and halves checks already guard against some of what a small
  sample risks.

- Are these the right starting numbers and steps? The planned test against
  replication outcomes (FReD) is how to find out.
- Should a confidence carry its own interval instead of a single number?
- Should later evidence that supports a conclusion count towards it, or only
  what its own authors cited? Counting it risks double-counting a study that
  was itself built on the conclusion. In the ego-depletion corpus, the 36-lab
  preregistered test (Vohs et al. 2021) moves no conclusion at all under
  version 0, because nobody in the corpus could cite it and it cites none of
  them. *Version 1's answer: later findings count through a question's pool;
  later conclusions don't.*
- Do independent routes add up too fast? Lurquin et al.'s "ego depletion may
  not be a reliable effect" reaches 0.97 from its own study (0.80), a
  bias-corrected review (0.70, counted once with a small study from the same
  lab) and another small study (0.50). Each route alone is moderate. Their
  absences of an effect are also not quite independent, since all of them
  depend on the tasks used to cause and measure depletion. *Version 1's answer:
  routes that share studies count once; routes known to be narrower than the
  conclusion step down, unless it denies something; and routes add at most
  0.10 above the strongest. Lurquin's claim comes to 0.80.*
- Should two conclusions that say opposite things about the same question be
  set against each other when no paper links them? Dang's review ("the effect
  exists, small to medium", 0.70) and Lurquin's general claim (0.97) are both
  high. A lineup already knows which findings answer the same question; a rule
  could use it. *Version 1's answer: both are set against the pooled findings
  that answer the question, rather than against each other.*
- Should undeclared funding, a declared conflict, or unavailable data lower a
  finding? The fields are there so the test can say.
- How should a person contest a score, and how is that recorded?
