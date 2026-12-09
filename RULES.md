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
contradict each other can't loop.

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
  preregistered test (Vohs et al. 2021) moves no conclusion at all, because
  nobody in the corpus could cite it and it cites none of them.
- Do independent routes add up too fast? Lurquin et al.'s "ego depletion may
  not be a reliable effect" reaches 0.97 from its own study (0.80), a
  bias-corrected review (0.70, counted once with a small study from the same
  lab) and another small study (0.50). Each route alone is moderate. Their absences of an effect are also not quite
  independent, since all of them depend on the tasks used to cause and measure
  depletion.
- Should two conclusions that say opposite things about the same question be
  set against each other when no paper links them? Dang's review ("the effect
  exists, small to medium", 0.70) and Lurquin's general claim (0.97) are both
  high. A lineup already knows which findings answer the same question; a rule
  could use it.
- Should undeclared funding, a declared conflict, or unavailable data lower a
  finding? The fields are there so the test can say.
- How should a person contest a score, and how is that recorded?
