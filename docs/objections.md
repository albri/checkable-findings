# Objections, and where each one stands

The objections I've heard so far, what I'd say to each, and what would settle
it. Some are answered, some are conceded, and some are open. If yours isn't
here, or an answer doesn't hold, please open an issue.

| # | Objection | Where it stands |
| --- | --- | --- |
| 1 | Science isn't maths | Answered by claiming less |
| 2 | The numbers are hand-picked | Partly answered; fitting not started |
| 3 | The combining rules are 1970s certainty factors | Conceded |
| 4 | The scores ignore how strong the original evidence was | Conceded |
| 5 | The replication test is too small and skips the new part | Conceded; a second test is planned |
| 6 | A claim that cites a failed study can still be true | Answered in the rules; untested |
| 7 | Many published findings are the lucky few | First look done; test planned |
| 8 | It only knows what's been recorded, and most papers can't be read | Open |
| 9 | Matching measures across papers is the real problem | Open; a way to score it is proposed |
| 10 | The extracting model will misread papers, and has read about the replications | Partly answered |
| 11 | The rules will be overfitted to famous failures | Partly answered: they were shaped on known cases; the pilot is the first unseen test |
| 12 | A model can already read the papers | Open; testable |
| 13 | This has been tried and stayed small | Partly answered |
| 14 | Join everything up and you'll find things that aren't there | Answered by method |
| 15 | Scores will be used to judge people, or gamed | Answered by design |
| 16 | Is it legal to publish records from papers that aren't open? | Current practice stated; not legal advice |
| 17 | The essay cites sources it hasn't held to its own rules | Done as a register; records still to make |
| 18 | The rules were changed after seeing what they did to the essay's own sources | Conceded; each change has its own reason |
| 19 | A failed replication is treated as a probability | Conceded |

## 1. Science isn't maths

*A theorem is proved or it isn't. A finding can't be proved, so nothing here
can be "checked" the way Lean checks a proof.*

**Answer.** Agreed, and the essay no longer leans on the comparison. The only
thing checked mechanically is the record against its source: the quoted words
are in the paper, and the numbers agree with each other. How much to trust the
finding is a separate layer, with its reasons shown, and anyone can swap in
their own rules.

**What would settle it.** Nothing needs to. It's a limit on what's claimed.

## 2. The numbers are hand-picked

*0.80 for an experiment, 0.10 off for a small sample: who says?*

**Answer.** I do, for now, and that's a weakness. Three things limit the
damage:

- The rules are a published file, rerunnable on the same records.
- The order of conclusions barely depends on the exact values. Across 1,000
  rule sets with every step moved by up to half and every starting value by
  up to 0.10, the rank correlation with the published order is typically
  0.97, and a single number moves by about 0.09 either way
  (`scripts/sensitivity_sweep.py`). That check keeps each rule pointing the
  same way and covers one topic, so it shows the numbers are stable, not that
  they're right.
- The values are meant to be fitted to replication outcomes, on one draw of
  findings and tested on another that's set aside first.

Not done yet: each number in the rule file should carry its own receipt, a
source or the words "my guess", the way each number in a record does. And the
small-sample thresholds were set for people. Studies treated in groups, like
fish in tanks or policies by state, all fall under them once the groups are
counted, so for now the step can't tell 2 tanks from 12 ([RULES.md](../RULES.md),
"Still open").

**What would settle it.** Fitted rules doing better than hand-set ones on a
locked test set.

## 3. The combining rules are 1970s certainty factors

*"Weakest link" and "separate routes add up" are close to how MYCIN combined
evidence. That approach was dropped.*

**Answer.** Conceded. It has the same hidden assumption, that routes are
independent, and that's what took one conclusion to 0.97 from three moderate
sources. The rules now count routes that share studies once and cap how far
routes can add. Where findings measure the same thing, pooling them by
precision replaces the arithmetic and needs no hand-set number. The sensitivity
check points the same way: changing the shape of the rules, with the fixes
above, reorders 16 of 156 pairs of conclusions, more than changing every
value by half does. A proper probability model over the same records is where
this should end up.

**What would settle it.** A model whose numbers behave like probabilities on a
test set: of the findings it gives 0.7, about 70% hold.

## 4. The scores ignore how strong the original evidence was

*The original p-value and effect size are among the best cheap predictors of
replication. The rules don't look at either.*

**Answer.** True. The rules look at design, sample size,
preregistration and whether a reported p-value recomputes. Sample size carries
only a little of what the p-value knows: across the 150 sampled originals the
rank correlation between the two is about −0.25, and among the 63 readable so
far it's about −0.07 (`scripts/survivorship_check.py` prints the first).
The first test runs the rules as they are, so it will show the cost. Evidence
strength gets added when the rules are fitted, not guessed.

**What would settle it.** The test reports the rules' ranking beside p-value
alone, on the same findings.

## 5. The replication test is too small and skips the new part

*It scores single findings, so nothing in it exercises a failure travelling
downstream. And about 60 findings can't settle much.*

**Answer.** Right on both. It's a first test of the starting scores and is
described that way. Rules that were exactly right could still fail it by
chance at this size, and rules that were worthless could pass. Simple models
and prediction markets call about 70% of replications correctly (Altmejd et
al., 2019; Gordon et al., 2021), and that's the bar for any later version. The
cascade gets its own test: retracted trials inside meta-analyses, where both
the dependency and the outcome are on record for 3,902 cases (Xu et al.,
2025).

**What would settle it.** The second test, and a larger locked draw from FReD.

## 6. A claim that cites a failed study can still be true

*Advice built on ego depletion might be right for other reasons.*

**Answer.** The rules agree. A conclusion with a second route that doesn't pass
through the failed finding keeps most of its number, and the cascade figure in
the essay shows the extreme case, a single route. The evidence from medicine
fits: when retracted trials were taken out of 3,902 meta-analyses, about one
in five changed direction or significance, and the ones resting on fewer
trials changed most (Xu et al., 2025).

**What would settle it.** Whether records alone can pick out which fifth.

## 7. Many published findings are the lucky few

*A hundred attempts, two results by chance, and the two get published.*

**Answer.** It can't be seen in one paper. It can be estimated across a set,
and there are three places to work:

- **Per finding, flag the profile.** A p-value just under .05, a small sample,
  no preregistration, and an unknown number of analyses tried
  (`analyses_tried` is already a field).
- **Per question, estimate the missing attempts.** Methods such as z-curve and
  selection models work back from the published results to how many tests were
  probably run, and correct the pooled estimate.
- **Record attempts, not just papers.** A registration or a regulator's review
  is already a kind of source, so "registered, never reported" can be a record.

A first look, reading no replication outcome: of the 150 sampled originals,
33% have a p-value between .01 and .05. About 26% would at 80% power, 46% at
50% power, and 80% if none of the effects were real. A cut-down z-curve on the
same p-values suggests about three attempts behind each significant result,
anywhere from 1.5 to 6 (`scripts/survivorship_check.py`). The sample mixes
many topics, so that's a demonstration and nothing more.

**What would settle it.** Estimates made from published results alone, set
against the few literatures where the real denominator is known:
antidepressant trials (Turner et al., 2008), Registered Reports (Scheel et
al., 2021) and candidate-gene studies (Duncan and Keller, 2011).

## 8. It only knows what's been recorded, and most papers can't be read

*A half-built library can flatter a conclusion whose contradiction isn't in
yet. And fewer than half the papers were legally readable.*

**Answer.** Both true: 57 of the 123 papers behind the replication test could
be read. Every number lists what it couldn't take into account. Beyond that,
each question should be measured against a roster, the included-studies list
of a systematic review, and report how much of it is in. Work should start
where rosters are open.

**What would settle it.** Coverage reported for every question, and a
comparison of readable and unreadable papers on what FReD records about both.

## 9. Matching measures across papers is the real problem

*Deciding that "willpower" in one paper and "ego strength" in another are the
same thing is where this could go wrong without anyone noticing.*

**Answer.** Yes, and I think it's the core of the project. Each mapping carries
its own confidence and reason, and contested ones are marked. There's also a
way to keep score. A systematic review's lists of included and excluded
studies are someone else's ruling on which studies measured the same thing, so
the grouping here can be compared with theirs.

**What would settle it.** Agreement between the records' grouping and
reviewers' inclusion decisions, on reviews the grouping wasn't tuned on.

## 10. The extracting model will misread papers, and has read about the replications

**Answer.** Every record quotes its source and the statistics are recomputed.
A person reviews a sample before the freeze, and the error rate is published.
Where a meta-analysis has already coded the same effect sizes by hand, the two
can be compared without anyone reading the paper again. On hindsight: the
rules use design, sample size and preregistration, which leave little room for a
model's memory of how things turned out, and results are reported separately
for replications published after the model's training cut-off. In the current
sample there are none.

**What would settle it.** A published extraction error rate, and agreement
with effect sizes coded by meta-analysts.

## 11. The rules will be overfitted to famous failures

**Answer.** Partly true already. The rules were changed wherever they gave
answers that looked plainly wrong on cases whose outcomes I know: the
ego-depletion papers and four other topics ([RULES.md](../RULES.md) says which
change came from which case). On minimum wages, one rule was kept partly
because the alternative put Card and Krueger the reverse of where that
exchange landed. So the famous cases shaped the rules, and the FReD pilot is
the first test on findings they weren't shaped around: none of its outcomes is
read until the rules are frozen. The freeze is a file in this repository, so
its fingerprint is also posted on OSF when it's made, where its date can't be
changed afterwards. Rules fitted later are fitted on one random draw and
tested on another that's set aside first, and the training data has to
include findings that held up, or the rules only learn that everything fails.

**What would settle it.** How the rules do on findings they've never seen.

## 12. A model can already read the papers

*If models read well, why structure anything?*

**Answer.** Reading isn't checking, and it doesn't add up. A record is a
reading that has been checked once and can be reused by the next reader or the
next model. Whether that matters is testable: give a model the same findings
as prose and as records and see which predicts replication better. It could
come out against me. GPT-4 predicted the results of 70 preregistered survey
experiments about as well as pooled human forecasters, from descriptions alone
(Ashokkumar et al., 2026).

**What would settle it.** The prose-against-records experiment.

## 13. This has been tried and stayed small

*Nanopublications, the Open Research Knowledge Graph, the Cooperation
Databank.*

**Answer.** Those needed people to fill in records by hand. The Cooperation
Databank is 2,636 studies annotated by experts on 312 variables (Spadaro et
al., 2022). Models change what extraction costs, and quotes and recomputation
are how the output is kept honest. What's added here is the join between
findings and a test against outcomes.

**What would settle it.** The cost and error rate per record at a few hundred
papers.

## 14. Join everything up and you'll find things that aren't there

**Answer.** Any discovery has to be treated like any data-mined result: found
on one half of the data, confirmed on the other, and shown not to turn up in
shuffled data. The essay gives the example that taught me this.

**What would settle it.** A discovery that survives all three.

## 15. Scores will be used to judge people, or gamed

**Answer.** The scores are for claims, never people. No author, journal or
citation count enters. The rules are public, so anyone can see what would be
gamed, and nobody has to accept mine: other rule sets can run on the same
records.

**What would settle it.** This is a design choice more than a question.

## 16. Is it legal to publish records from papers that aren't open?

**Answer.** What the repo does: it never stores a paper. For a paper that
isn't openly licensed it keeps only numbers and short quotes, under 25 words
each and only as many as needed, with the source's licence written down
([extracting.md](extracting.md)). As I understand it, numbers and facts aren't
protected by copyright, and UK law allows short, attributed quotation for a
purpose like this. The project is non-commercial. I'm not a lawyer.

**What would settle it.** Proper advice before this grows.

## 17. The essay cites sources it hasn't held to its own rules

*It complains that citations pass on confidence, and then cites thirty papers.*

**Answer.** Dropping the sources wouldn't help. The claims would still rest on
them and the reader just couldn't see it. So the essay's own sources are held
to its rules: `essay/claims.yaml` lists every claim taken from elsewhere and
`scripts/essay_audit.py` scores them.

Earlier passes changed earlier drafts: an opening idea that rested on one
traced case was dropped, a 14% fall in citations is now cited the way its
authors read it (as science correcting itself), and sources that looked
separate but stood on the same 2015 replication project no longer count as
separate support.

On the essay as it stands (the register was brought in line with it on
11 December 2026), the audit finds this. Fourteen claims use another source as
evidence, and twelve rest on that one source alone, including each of the
beliefs at the top; the trial behind the fifth belief wasn't read. Two claims
have two separate lines under them: citations and press releases saying more
than their sources, and lucky results getting published. Where a study points
the other way it is named beside the claim: on news coverage (Pei and
Jurgens, 2021) and on whether science corrects itself (Clark, Connor and
Isch, 2023). Of the 18 sources behind the essay's evidence, 12 were read no
further than the abstract, three only on an organisation's own page and one
only through other papers, and one has a full record. Four descriptions (Lean,
software advisories, GRADE and the list of existing tools) name no source at
all.

**What would settle it.** Each entry in the register replaced by a full record,
with quotes checked against a copy of the paper.

## 18. The rules were changed after seeing what they did to the essay's own sources

*An earlier draft of the rules scored the essay's evidence around 0.50. Then
three rules changed and it scored 0.70.*

**Answer.** That's what happened, and it's the kind of change to distrust. The
three changes are written down in [RULES.md](../RULES.md).
Each has a reason that doesn't depend on the essay: observing is the right
design for asking how often something happens, and GRADE starts observational
evidence high for questions of prognosis for that reason (Iorio et al., 2015);
74 trials aren't 74 people; and a case report was being marked down twice for
being one case. None of them came from the replication test, whose outcomes
nobody has looked at.

It also shows what the rules can't do yet. Most of the essay's sources now
score exactly 0.70, because design no longer separates them and nothing
records what would: who was sampled, and how well the thing was measured.

**What would settle it.** The same test as for any rule: whether findings
the rules score higher hold up more often, on findings they weren't
written around.

## 19. A failed replication is treated as a probability

*Multiplying the original by (1 − the replication's confidence) treats how
well the replication was run as the chance the original is false.*

**Answer.** Conceded. It doesn't ask whether the two estimates actually
disagree, which FReD's "small telescopes" criterion does (the replication test
reports it beside the main outcome). And it only works one way: a replication
that held moves nothing, and separate support adds at most 0.10
([RULES.md](../RULES.md)). Both keep every step visible in a first version;
neither is a claim about how evidence should combine.

**What would settle it.** Rules that weigh a replication by how far its
estimate is from the original's, tested against this simple version on the
same cases.

Sources are in [references.md](references.md).
