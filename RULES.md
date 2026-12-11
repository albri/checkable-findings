# The rules (11 December 2026)

These rules turn evidence into a confidence between 0 and 1. Every number is in
[`rules/rules.yaml`](rules/rules.yaml), and every one can be traced and
challenged. They are a starting point, not something already tested: the test
against replications ([validation/PLAN.md](validation/PLAN.md)) is how to find
out whether they tell us anything. Until that test is frozen they can still
change; after it, a change means a new test on a fresh sample.

To try rules of your own, copy the file, change it, and pass it in:

```bash
uv run cfx confidence --rules my-rules.yaml
uv run cfx why lurquin2016.c2 --rules my-rules.yaml
```

Each rule below has its own key in the file, so a copy can also leave any of
them out.

**Where the rules came from.** A first draft was written on 9 December 2026,
before any number had been worked out. It was then run on eight ego-depletion
papers, on four other fields (minimum wage, ocean acidification, ivermectin,
LK-99) and on the README's own sources, and changed where it gave answers that
were plainly wrong. Each change is explained below, with the case that showed
the need for it. No replication outcome from the test's sample was looked at.
The earlier drafts are in the repository's history.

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

**The design is judged against the question.** Those starting points are for a
claim that one thing changes another, where only assigning the thing at random
rules out the other explanations. When the claim is how often, how much or how
many, observing is the right design: nobody can randomise which trials get
published or which papers get cited. So a finding recorded as descriptive
(`design.question: descriptive`) and observational starts at 0.80. GRADE does
the same for questions of prognosis, where observational evidence starts high
(Iorio et al., 2015). A finding is descriptive only when the source reports a
rate, a count, a share or a trend as that, and nothing built on it reads it as
a cause. A question left out is causal.

Then step down:

- **Too small a sample, or too wide an interval:** −0.10 under 100 (or a 95%
  interval for d or g wider than 0.8); −0.20 under 50 (or wider than 1.2).
  Only one of these applies, because sample size and interval width measure
  the same thing.
  - **The sample size counts what got the treatment independently.** That is
    people, or animals, when each was treated on its own. When the treatment
    went to a group, it is the groups: fish that share a tank share its water,
    so a study of 2 tanks per treatment has 4 independent units, however many
    fish were in them. The sample records them as `experimental_unit` (ARRIVE
    2.0's term), for example `{unit: tanks, n: 4}`; tanks, plots, classrooms
    and sites are all counted this way. Without it, n is what the sample counts:
    people, unless `unit` says otherwise. The case that showed the need: in an
    ocean-acidification test corpus, recording the fish as the unit raised 30
    of 56 findings and lowered none, and Jutfelt et al.'s (2015) conclusion
    that young cod behave normally at near-future CO2, resting on 2 tanks per
    treatment, rose to 0.70.
  - **The experimental unit is the level at which the treatment was set
    independently.** When the CO2 is set per sump or header tank and several
    aquaria draw from it, the sump is the unit, not each aquarium.
  - **A study of animals that doesn't say how they were housed is read as
    the worst case.** A sample of non-human animals names its `species`, and
    gives its `experimental_unit`: the tanks, or the animals themselves when
    each was treated on its own (`{unit: fish, n: 24}`). Without it, the
    record can't show that n counts independent animals: 270 fish could be
    270 units or 4 tanks. So its imprecision is read as a very small sample
    (−0.20), whatever the animal n, and the finding is flagged "housing not
    reported". That replaces the step its n would get, so there is still only
    one imprecision step. Not saying never scores better than saying "a few
    tanks". The case: once tanks were recorded in the ocean test corpus, the
    studies that didn't say how their fish were kept scored above the ones
    that did. Duteil et al. (2016), 270 fish, went from 0.70 to 0.50, level
    with Jutfelt et al. (2015) and its 4 tanks.
  - **A sample of research is judged by its interval alone.** A meta-analysis's
    n is a count of studies or effects, and some studies count trials, papers
    or replications (`unit` on the sample; the rule file lists which units
    count as research). Each of those carries its own uncertainty, and the
    thresholds are for people and animals. A study of 74 drug trials isn't
    "74 people": 12,564 patients were in those trials. With no interval
    recorded, precision isn't judged, and the finding lists that among what
    isn't known.
  - **A case report isn't marked down again for being one case.** Its starting
    point already allows for that.
- **Not preregistered:** −0.10. "Unclear" counts as not preregistered, and is
  flagged.
- **A reported p-value that doesn't recompute and lands on the other side of
  .05:** −0.20. Smaller arithmetic slips are reported but don't change the
  number.
- **Risk of bias judged high:** −0.10 for the worst area judged `high` (RoB 2)
  or `serious` (ROBINS-I), −0.20 for `critical`. Only the worst area counts.
  The area "selection of the reported result" is skipped when the finding
  already lost 0.10 for not being preregistered, so the same worry isn't
  counted twice. No record has these judgements yet.
- Nothing goes below 0.05.
- **Retracted:** a finding is set to 0.02 when a retraction notice links to it
  or to its source (`<notice> retracts <source>`). Corrections and expressions
  of concern are recorded but move nothing.

**Funding, conflicts of interest, and whether data and code are shared** are
recorded as facts, with the source's own words, and not counted
(`declared: {}`). They may matter, but by how much is a question for a test,
not something to assume.

**Each step is filed under one of GRADE's five reasons** for trusting evidence
less, so the report can show them that way:

| GRADE reason | Steps |
| --- | --- |
| Risk of bias | not preregistered; a p-value that changes the conclusion; risk-of-bias judgements; for a link found in data, the placebo check and the tool's warnings |
| Inconsistency | for a link found in data, the early and late halves; for a question's pooled findings, I² |
| Indirectness | a route whose evidence is narrower than its conclusion (section 2) |
| Imprecision | too few people, animals, groups or places, or too wide an interval; animals whose housing isn't reported |
| Publication bias | for a question's pooled findings, papers chosen by hand (section 4) |

**Every finding also lists what isn't known about it**: risk of bias not
assessed, preregistration not stated, funding or conflicts not stated, how many
analyses were tried, precision not judged. A conclusion lists the premises not
read yet. The number is only as complete as that list allows.

### Links found in data

For a link found in data (such as linkfinder's), the sample is the number of
held-out places, so 40 counties count like 40 people. Two more steps apply:

- **Not at least twice as strong as the placebo** (the same pair with the
  months shifted): −0.20. Slow trends could explain it.
- **Points different ways in the early and late halves of the period:** −0.20.

A link that passes both loses nothing for them. A check that couldn't be run
(too few months for the placebo, say) costs 0.10, half the cost of failing it.
A control, such as rain, is shown beside the number but doesn't change it. A
link that loses more than half its strength once the control is removed is
flagged.

The tool that found a link may raise warnings about it: one side is a share of
a whole, looks smoothed, is modelled, shares a yardstick with the other, or is
recorded as made from the other side's source. Only the last costs anything
(−0.30), because then the link may be built in. The rest are shown.

A link used as a forecast (does knowing X improve a forecast of Y in places it
wasn't fitted on?) starts at 0.60 like any observational finding, and loses
0.20 if it doesn't beat the baseline forecast in most places, reliably.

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
it or retract it, but can't add to its support. Later evidence counts through a
question's pooled findings instead (section 4).

**A route narrower than its conclusion steps down.** This is GRADE's
indirectness. Where all of a route's evidence is known to be narrower than the
conclusion on a dimension (population, intervention, exposure or outcome), the
route loses 0.10 for one dimension and 0.20 for two or more. Xu et al.'s
general claim, through their own studies of undergraduates on one task, goes
from 0.50 to 0.30. Two cases cost nothing and stay a flag:

- **A missing link.** Sometimes the vocabulary has no link between the
  conclusion's concept and its evidence's: a review's "published studies" and
  the people its conclusion is about, for example. Then nobody knows whether
  the evidence is narrower, so the number isn't lowered, and the scope flag
  asks for a mapping. Charging an unknown as if it were known indirectness
  would be the same mistake as counting "unclear" preregistration as "not
  preregistered".
- **A conclusion that denies something**: "did not", "no reliable effect",
  "ruled out" (`denies: true`, or an answer of `no_reliable_effect`). Showing
  that a necessary property is missing settles a claim directly, and narrow
  evidence then isn't indirect at all, as when the LK-99 samples were
  insulators with no transition. The vocabulary can't yet say which evidence is
  necessary for a claim, so for now no denial is charged. The cost is an
  asymmetry: Lurquin's "ego depletion may not be a reliable effect" keeps its
  own narrow study at 0.80, where Dang's "the effect is real" would be stepped
  down for the same kind of evidence.

## 3. Independent routes add up, but only so far

Two separate ways of supporting a conclusion make it stronger than either
alone:

```
confidence = 1 − (1 − route A) × (1 − route B) × ...
```

Routes count as independent only if they don't share a sample, a lab or a
dataset. Routes that do share one count once, at the strongest of them.

Together, routes can raise a conclusion at most 0.10 (one GRADE step) above its
strongest route. Without that limit a few moderate routes took Lurquin's
general claim to 0.97. GRADE doesn't raise the certainty of a body of evidence
for having more studies in it; this keeps a little of that, and no more. In the
field guide's toy literature, "fatigue lowers diligence" has two routes, 0.60
and 0.50, which would add up to 0.80; it comes to 0.70.

## 4. The findings that answer a question count for or against what's said about it

A question in `questions/` fixes what is being estimated, and `cfx lineup`
pools the findings that estimate it. The pool gets a certainty, the way GRADE
rates a body of evidence:

| Step | |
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

This is how evidence counts when no paper cites the other. The 36-lab
preregistered test of ego depletion (Vohs et al., 2021) cites none of the
corpus's papers and none of them could cite it, yet when it enters, the pool
grows more certain of no effect and Dang's review, which says there is one,
goes from 0.49 to 0.35. Only findings go into a pool, never conclusions, so a
study built on a conclusion can't count twice for it. Which conclusions answer
a question, and which way, is a judgement made during extraction; seven are
tagged so far.

## 5. Failures travel downstream

When a finding contradicts another finding or a conclusion, the contradicted
one's confidence is multiplied by (1 − the contradicting finding's
confidence). A large preregistered replication at 0.80 takes a 0.60 finding to
0.12. Everything resting on it is then recomputed with no extra step.

A replication counts the same way when its authors say the original didn't
hold (`replicates` with `verdict: did_not_hold`). One that held, or gave mixed
results, is recorded but moves nothing.

**A contradicting finding counts at its confidence after its own
contradictions**, so a rebuttal helps what it defends. In the minimum-wage
test, Neumark and Wascher's payroll finding contradicts Card and Krueger's
conclusion. Card and Krueger's 1998 reply contradicts the payroll finding,
which drops from 0.60 to 0.36. Counted at its starting 0.60, the payroll
finding would still hold Card and Krueger at 0.24, below Neumark and Wascher,
the reverse of where that exchange landed; counted at 0.36, it leaves them at
0.38. `why` shows both numbers ("0.36 after its own contradiction; it started
at 0.60"), and `enters` says which contradictor moved.

Findings that contradict each other, directly or through others, would go
round in circles, so within such a loop each counts at its starting confidence
against the others, and each gets a note saying so. Everything else is settled
in order: a finding only after every finding that contradicts it. That order
doesn't depend on the order the files are read in. No corpus here has a loop.

## What the rules deliberately don't do

- **Unread premises are skipped.** If a conclusion rests on a paper not yet in
  the corpus, the number uses only what can be read, and says how much that
  is. This flatters conclusions that lean on a lot of unread work; the list of
  what isn't read is there so nobody mistakes it for a full picture.
- **No decay with age.** An old finding carries the date it was measured; it
  doesn't lose confidence for being old.
- **No authority.** Citation counts, journals and prestige never enter. They're
  a baseline to beat, not an input.
- **Funding, conflicts and shared data aren't counted** (section 1).

## What they do to the ego-depletion corpus

`judged/REPORT.md` has every number, and `uv run cfx why <id>` the chain behind
one. A few that show the rules at work:

| Conclusion or finding | Confidence | Why |
| --- | ---: | --- |
| Lurquin: ego depletion may not be a reliable effect | 0.80 | Its routes and the pooled findings share studies, so they count once, at the strongest: its own study (a denial, so not stepped down) |
| Dang: the effect is real, small to medium | 0.35 | 0.70, set against the nine findings that answer the question, which pool to d = +0.01 (−0.10 to +0.12) with certainty 0.50 |
| Vadillo: ego depletion may not be a real effect | 0.70 | Its routes share studies, so they count once, at the strongest |
| Xu: depletion may have more limited effects than published studies imply | 0.79 | Its own studies are narrower than the claim (0.50 to 0.30); with Carter and McCullough's review the routes add up to 0.79 |
| Dang: the effect with Stroop as the depleting task | 0.21 | 0.70 (a meta-analysis with a tight interval, not preregistered), until Vadillo et al.'s reanalysis of Many Labs 3 contradicts it: 0.70 × (1 − 0.70) |

In the field guide's toy literature, a large preregistered replication takes
the theory from 0.60 to 0.12, and the three conclusions built on it with it; the
scheduling advice (about employees, from evidence about undergraduates) is a
flag, not a step, because the vocabulary doesn't link the two. "Fatigue lowers
diligence" goes from 0.70 to 0.56, because one of its two routes never rested
on the theory.

## Still open

- **Are these the right starting numbers and steps?** The test against
  replication outcomes (FReD) is how to find out. On that sample the numbers
  come down mostly to sample size, counted in people, which may rank
  well-powered within-person experiments as the weakest evidence.
- **Meta-analyses are left out of a question's pool**, because they contain
  the same studies. So Dang's review of 142 effects counts for nothing against
  nine studies chosen by hand; the "chosen by hand" step is a blunt answer to
  that. How a review could count without counting its studies twice is open.
- **Should a finding feel the pool?** A study far from the pooled estimate may
  be less likely to replicate.
- **The pool mixes designs.** Boat et al. (2020) tested the same 29 people
  under both conditions, and its d comes from the paired test; the others
  compared separate groups.
- **The pool's thresholds** (half the weight, I² of 50%, 0.2 as the smallest
  effect that matters) are common conventions, not tested ones.
- **A rebuttal of a conclusion doesn't reach back.** What happens to a
  contradicting *finding* is passed on. When a reply disputes another paper's
  conclusion rather than its numbers (Clements et al. 2023 on Munday et al.
  2022, in the ocean-acidification test), the finding under that conclusion
  still counts in full against whatever it contradicts.
- **Which denials should be charged for indirectness**, once the vocabulary can
  say which evidence is necessary for a claim (section 2).
- **Descriptive findings: do the things counted stand for the things the claim
  is about?** A survey of one publisher's readers and a random sample of
  researchers start the same.
- **Should 40 places count like 40 people?** Each place adds many months of
  data, and the placebo and halves checks already guard against some of what a
  small sample risks.
- **Should 4 tanks count like 4 people?** The sample-size thresholds (under
  100, under 50) were set for people. Counted in the units that were really
  treated, every fish study in the ocean-acidification test corpus has fewer
  than 50, mostly 2 to 12 tanks or sumps, so all of them take the same −0.20
  and the step no longer tells 2 tanks from 12. Policy studies treated by
  state would go the same way: recording that the New Jersey minimum-wage
  studies compare 2 states takes Card and Krueger's conclusion from 0.38 to
  0.30, and every state-level study would lose 0.20. Groups probably need
  thresholds of their own, or to be judged by their interval alone when the
  analysis allows for the grouping. Until that's settled, the minimum-wage
  test corpus doesn't record its states.
- **Should a confidence carry its own interval** instead of a single number?
- **Should undeclared funding, a declared conflict, or unavailable data lower a
  finding?** The fields are there so a test can say.
- **How should a person contest a score**, and how is that recorded?
