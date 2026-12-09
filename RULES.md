# Rules, version 0 (9 December 2026)

These rules turn evidence into a confidence between 0 and 1. They were written
before any outcome was looked at, and they're meant to be argued with. To change
them, add a new dated file in `rules/` instead of editing `rules/v0.yaml`, so
results under each version can still be compared.

The numbers are a starting point, not a finding. The point of version 0 is that
every number can be traced and challenged.

## 1. A result's starting confidence comes from how it was measured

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
- Nothing goes below 0.05. A retracted paper's results are set to 0.02.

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
wasn't fitted on?) starts at 0.60 like any observational result, and loses 0.20
if it doesn't beat the baseline forecast in most places, reliably. These rules for links were
added on 9 December 2026, the same day as the rest, before any freeze. No
earlier number changed.

These loosely follow GRADE, the system medicine uses to rate evidence.

## 2. A chain is as strong as its weakest link

A claim rests on one or more routes. A route needs all of its premises, so it
takes the lowest of them and of its own step:

```
route = min(step, premise 1, premise 2, ...)
```

How strong a step is depends on what kind of step it is, unless someone has
judged a particular step and written down why (`steps:` in the rule file):

| Role | Meaning | Step |
| --- | --- | ---: |
| supports | the claim restates the evidence | 1.0 |
| assumes | the claim takes this as given | 1.0 |
| extends | the claim goes a step beyond it | 0.8 |
| applies | the claim uses it somewhere new | 0.8 |

A citation that only **mentions** a paper moves nothing.

## 3. Independent routes add up

Two separate ways of supporting a claim make it stronger than either alone:

```
confidence = 1 − (1 − route A) × (1 − route B) × ...
```

Routes count as independent only if they don't share a sample, a lab or a
dataset. Routes that do share one count once, at the strongest of them.

## 4. Failures travel downstream

When a result contradicts another, the contradicted result's confidence is
multiplied by (1 − the contradicting result's starting confidence). A large
preregistered replication starting at 0.80 takes a 0.60 result to 0.12.
Everything resting on it is then recomputed with no extra step.

The contradicting result's *starting* confidence is used, so two results that
contradict each other can't loop.

## What version 0 deliberately doesn't do

- **Scope is flagged, not scored.** A claim about "people" resting on
  undergraduates gets a flag, not a lower number. Deciding how much to lower it
  is the obvious next rule to argue about.
- **Unread premises are skipped.** If a claim rests on a paper not yet in the
  corpus, the number uses only what can be read, and says how much that is.
  This flatters claims that lean on a lot of unread work; the flag is there so
  nobody mistakes it for a full picture.
- **No decay with age.** An old result carries the date it was measured; it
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
- How should a person contest a score, and how is that recorded?
