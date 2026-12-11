# Testing the rules against replications: the plan

Status: **written before any prediction was made or any outcome read.** This
run is a pilot; a larger confirmatory draw follows (see "What happens
afterwards"). The plan is frozen when Alex Bristow says the method is settled,
by running `checkable freeze --confirm --by "Alex Bristow"`. That writes
`validation/freeze.yaml`, which records the date and fingerprints the
rulebook, the code that applies and scores it, this file, the corpus the
predictions come from (`validation/corpus/`) and the sample
(`validation/sample.csv`). That file sits in a repository its author
controls, so its sha256 is also posted on OSF when it's written, which gives
the freeze a date nobody can change afterwards. While that record exists and still matches, none of
them can change without starting again on a fresh draw. Until it exists,
`checkable score` refuses to run, and nobody reads a replication outcome.

## The question

When these rules give a published finding a confidence, does that number tell
us anything about whether the finding will hold up when someone repeats the
study?

If the rules work, findings with higher confidence should replicate more often
than findings with lower confidence. That needs to be true of predictions made
*before* each replication, using only what was published before it.

## Where the outcomes come from

**FReD**, the FORRT Replication Database. It pairs original findings in
psychology with replications of them, with both effect sizes and sample sizes.

- We pin one release: the Zenodo version and the sha256 of its `fred.csv`.
  Both are written into `validation/sample.yaml` when the sample is drawn.
- **The main outcome** is FReD's own `significance_r` criterion, computed by
  the FReD R package at that release. A replication counts as a success when
  its effect is significant (p < .05) and points the same way as the original.
  Otherwise it counts as a failure.
- **Two outcomes are reported alongside, but don't decide anything:**
  - the replication authors' own verdict (`reported_success`)
  - FReD's "small telescopes" criterion, which asks whether the replication
    effect is big enough that the original study had a fair chance of
    detecting it
- **Both effect sizes, as r** (`es_o` and `es_r`, the original's direction
  positive, as FReD aligns them), for the shrinkage outcome below.

**Exactly how the outcomes are computed.** These commands run only after the
freeze and the predictions (steps 4 and 5 below). They use the FReD R package
(version 0.2.0) at commit `b8e12bd5f977e209afe18943f3edb5f777d9689c` of
github.com/forrtproject/FReD, the code `src/checkable_findings/fred.py` was
ported from. They follow its `load_fred_data()` step by step, except that they
read only the pinned file. `load_fred_data()` falls back to the data bundled
with the package if the file can't be read, and a different release must not
slip in that way. From the repository root, in R 4.3 or later:

```r
remotes::install_github("forrtproject/FReD@b8e12bd5f977e209afe18943f3edb5f777d9689c")
stopifnot(file.exists("validation/freeze.yaml"))       # the method is frozen first
stopifnot(file.exists("validation/predictions.csv"))   # then the predictions are made
fred_file <- ".cache/fred/2026.11.2/fred.csv"
stopifnot(unname(tools::md5sum(fred_file)) == "f62b5d9047e17d9d25972db233b0fa3c")  # the pinned release
fred <- FReD:::read_fred_file(fred_file)
fred <- FReD:::normalize_fred_data(fred, retain_es_as_character = TRUE)
fred <- FReD:::clean_variables(fred)
fred <- FReD:::add_common_effect_sizes(fred)
fred <- FReD:::align_effect_direction(fred)
fred <- FReD:::add_uncertainty(fred)
fred <- FReD:::add_replication_power(fred)
fred <- FReD:::code_replication_outcomes(fred)
sample <- read.csv("validation/sample.csv", colClasses = "character")
rows <- fred[match(sample$effect_uid, fred$effect_uid), ]
stopifnot(identical(rows$effect_uid, sample$effect_uid))
judge <- function(criterion, ...) {
  FReD::assess_replication_outcome(rows$es_o, rows$n_o, rows$es_r, rows$n_r, criterion, ...)$outcome
}
outcomes <- data.frame(
  case = sample$case,
  outcome = judge("significance_r"),
  small_telescopes = judge("small_telescopes"),
  reported_success = judge("reported_success", reported_success = rows$reported_success, result = rows$result),
  es_o = rows$es_o,
  es_r = rows$es_r
)
write.csv(outcomes, "validation/outcomes.csv", row.names = FALSE)
```

- `outcome` is the main outcome: `success` or `failure`, exactly as FReD
  returns it.
- A case whose `outcome` comes back as anything else is dropped from scoring
  and listed with the value. That would be "OS not significant", where the R
  package disagrees with the port about the original, or a missing value,
  where the replication's effect can't be converted to r.

## Which findings

1. **Eligible.** A FReD row is eligible when all of these hold:
   - the original effect was significant (FReD doesn't code it "OS not
     significant")
   - both effect sizes and both sample sizes are present
   - the original paper can be read in full, so every extracted number can be
     checked against its words
2. **One replication per finding.** Where a finding has several replications,
   only the earliest counts. Later ones would already know about the earlier
   ones.
3. **The draw.** 150 eligible rows, drawn at random with seed 20261209, before
   anything is extracted. If fewer than 100 can be extracted, we report that
   instead of topping up from a second draw. Every row dropped after the draw
   is listed with its reason before scoring.
4. **Collection closes at the freeze.** Originals that arrive before it are
   extracted, the same way and blind. Nothing is added after it, even if more
   originals turn up. A copy counts as readable only if it prints the result
   FReD lists, so its numbers can be checked against the paper's words;
   `validation/corpus/cases.csv` gives each case's status and reason.

**How the draw was done (10 December 2026).** `checkable draw` drew from FReD
2026.11.2 (Zenodo record 24475962). `validation/sample.yaml` records the file's
sha256, the counts at each step and the 150 findings.

- **No outcome was read.** Only the original's columns were read.
  `es_value_r` and `n_r` were read only to check that they are filled in, and
  `year_r` and `entry_id` only to order the replications.
- **The earliest replication was picked first, then checked.** If a finding's
  earliest replication lacks an effect size or sample size, the finding is out.
  A later replication doesn't stand in for it.
- **"Significant" means what FReD's own outcome code needs.** Its
  `significance_r` criterion, as the FReD Explorer calls it, tests p < .05
  from the original's effect size converted to r and its n.
  `src/checkable_findings/fred.py` ports that conversion from the FReD R package.
  - 736 originals are out because FReD can't convert their effect size to r
    (standardised betas and partial eta squared, for example), so it can't
    score them either.
  - 182 are out because FReD codes them "OS not significant".
  - 867 findings were eligible.
- **The 150 findings come from 123 papers.** Twenty papers give more than one
  finding, up to four. Findings from one paper aren't independent, so every
  interval below resamples papers.

**The readable findings against the rest of the draw.** Only findings whose
original could be read are scored, and free copies are commoner for some
papers than others. So `checkable cases` compares the readable findings with the
rest of the draw on what FReD records of the original: its n, its p (worked out
as the draw did) and its year. No outcome column is read. On 11 December 2026,
with 63 findings readable and 87 not:

| | Readable (63) | The rest (87) | Chance a readable one is higher |
| --- | ---: | ---: | ---: |
| n, median | 102 | 98 | 0.51 |
| p, median | 0.0022 | 0.0017 | 0.58 |
| Year, median | 2014 | 2008 | 0.69 |

The readable findings are much the same size, a little less significant, and
newer: free copies are commoner for recent papers. If newer findings replicate
differently, the pilot's result may not carry over to the whole draw.
`checkable cases` reruns the comparison on the final set before the freeze, and it is
reported with the scores.

## What is predicted

- **The unit is the original finding**, not a conclusion. It is the record of
  the effect that FReD says was replicated.
- **Its prediction is the finding's confidence under the frozen rules**, after
  contradictions. The literature is taken as of the year before the
  replication was published (`--as-of`), with the replication itself left out.
- `checkable predict` writes these predictions to a file, and stamps each one with
  the fingerprints of the rules and the corpus it used. It never reads
  outcomes.

## Keeping the predictions blind

- Extraction works from the original paper only. Nobody extracting opens the
  replication or looks at its outcome in FReD.
- One gap can't be closed: a language model may have read about a famous
  replication during training. To see how much that matters, the scores below
  are also reported separately for findings whose replication appeared after
  the extracting model's training cut-off. (For the 63 findings readable on
  11 December 2026 that subset is empty: the extracting model, Claude Opus 5.5,
  has a June 2026 cut-off, and the latest replication is from 2025. See "What
  we expect".)

## How it is scored

All of these are computed by `checkable score`, which refuses to run unless the
freeze record still matches, every prediction was made under the frozen rules
from the frozen corpus, and the predictions cover exactly the frozen sample.
Every interval is a 95% bootstrap interval from 2,000 resamples (seed 1) that
draw whole papers, with replacement, and take every finding of each paper
drawn. Findings from one paper aren't independent (decided by Alex, 10
December 2026).

### The main test: discrimination

**AUC**: the chance that a finding that replicated got a higher confidence
than one that didn't. 0.5 is a coin toss; ties count half. It asks only
whether the rules put findings in the right order, which is what they were
built to do. Their numbers weren't built to be probabilities, so the main test
doesn't treat them as ones.

### The comparisons, fixed in advance

- **Sample size alone.** The original study's n as FReD records it (`n_o`),
  as a ranking, larger first.
- **p-value alone.** The original study's p, as a ranking, smaller first. It is
  the p the draw used to decide the original was significant: worked out from
  the effect size as r and `n_o`, as FReD's `significance_r` criterion does,
  and written to 12 significant figures. FReD's printed p (`pval_value_o`)
  isn't used. For 34 of the 61 findings readable on 10 December it is only a
  bound, such as p < .001, and 2 are blank, so it can't rank them.

Both come from the original study's columns, which the draw already reads, so
no replication column is opened for them. `checkable cases` writes them into
`validation/sample.csv`, and `checkable predict` copies them beside each confidence,
so all three rankings are written down before any outcome is read. Each is
scored by its AUC on the same cases, and the gap between the rules' AUC and
each comparison's gets its own interval.

### What counts as a pass

The rules pass the pilot only if **both** of these hold:

1. **The AUC's interval lies above 0.5.**
2. **The AUC is above both the sample-size and p-value rankings**, on the same
   cases. Equal is not above.

Anything else is a fail, reported the same way, with the same table.
`checkable score` prints both criteria and the verdict. The code that decides is in
`validation.py`, which the freeze pins.

Whether the rules add to each comparison beyond chance is reported too, from
the gap's interval: "yes" when it lies above zero, "no" when it lies below,
"can't tell" otherwise. The pilot isn't sized to settle that; the confirmatory
draw is.

### Secondary outcomes

These are reported whatever they show, and decide nothing.

- **Brier score after recalibration.** A raw Brier score would mostly measure
  how far the confidence numbers are from probabilities, which they weren't
  built to be. So each finding's confidence is first turned into a
  probability by a logistic fit of outcome on confidence, made on the *other*
  papers' findings only (leave one paper out; the fit is held towards zero by
  0.001 so it always converges). The comparison is the base rate worked out
  the same way: the share of the other papers' findings that replicated. The
  improvement on the base rate gets an interval. The Brier score of the
  confidence read as a probability, and the log loss after recalibration, are
  reported as well.
- **Calibration.** In each band of confidence (0–0.2, 0.2–0.4 and so on), how
  often findings actually replicated.
- **Shrinkage.** Replications usually find smaller effects than the
  originals. If the rules work, findings with higher confidence should keep
  more of their effect. Measured as the rank correlation (Spearman) between
  the confidence and the replication's effect over the original's, both as r,
  with an interval. Cases where the original's effect is zero or missing are
  left out and counted.
- **The readable findings against the rest** (see "Which findings").
- **The training cut-off split** (see "Keeping the predictions blind").

## What we expect

Written on 10 and 11 December 2026, after the originals were extracted and
before any prediction was made or any outcome read. No confidence has been
computed for any sampled finding; these follow from the rules and from what
the extraction recorded about the designs.

- **The rules' numbers on these findings come down mostly to sample-size
  bands.** Each prediction is a single lab study's own confidence. That is its
  starting value (0.80 for an experiment, 0.60 if correlational), minus 0.20
  under 50 people or 0.10 under 100, minus 0.10 when preregistration isn't
  stated, and minus 0.20 if a printed p doesn't recompute and changes the
  conclusion. Of the 63 readable findings, 53 are coded as randomised
  experiments. None has a p that fails to recompute, and none is contradicted
  by another finding in the corpus. So the predictions will sit on a few
  values, set almost entirely by n. Criterion 2, beating "sample size alone",
  may well fail: that ranking uses the same n, more finely.
- **n is counted in people, which may rank well-powered designs backwards.**
  At least 11 of the 63 compare conditions within the same people, and 19
  have fewer than 50 people. A within-person experiment with 15 people can be
  well powered, yet the rules mark it as the weakest evidence. If such designs
  replicate more often, the AUC could fall below 0.5 for a reason the rules
  can't see.
- **Preregistration is rarely stated: 59 of the 63 don't say.** The
  preregistration step therefore barely separates findings.
- **The training cut-off split will be empty.** Every replication of the 63
  is dated before the extracting model's cut-off, so the scores can't be
  checked separately for findings the model couldn't have read about.
- **The rules were revised after the draw, but not in ways that reach these
  findings.** Between 9 and 11 December the rules were changed after running
  them on other corpora ([RULES.md](../RULES.md) says how), with no outcome
  from this sample read. On these 63 findings the revisions can change at most
  one number: one is a meta-analysis (pigott2013.f1), now judged by its
  interval rather than its count of effects. None is recorded as descriptive,
  counts something other than people, is a case report, or is contradicted.

## What happens afterwards

The scores are published whatever they are. Sixty-three findings from 54 papers
can show whether the rules put findings in the right order at all, but not
reliably whether they do better than sample size or p alone. So this run is a
pilot. A **confirmatory draw** follows: a fresh FReD draw, never this sample,
large enough to settle the gaps to the two comparisons, with its method frozen
the same way before any of its outcomes is read. Rules that take more account
of design (within-person comparisons, n in the right unit, starting points for
lab work rather than clinical trials) may be shaped by what the pilot shows,
and are tested only there.

## Steps

1. Draw the sample from the pinned FReD release, and write
   `validation/sample.yaml` with the release, its sha256 and the seed. *Done
   10 December 2026. `validation/collection.csv` lists where each original's
   free copy came from. The copies themselves stay private, in
   `.cache/originals/`. Search agents fetched a free, legal copy of 31 of the
   123 papers. Alex's agents then collected 25 more, each checked the same
   way, which makes 56 papers and 66 of the 150 findings. The other 67 papers
   (84 findings) are listed for people to find in `validation/not-found.csv`.
   On 11 December a second sweep found one more (W068, an author manuscript
   on PubMed Central), which makes 57 papers and 68 findings, with 66 papers
   (82 findings) still listed.
   Alex's own agents may fetch those too, under the same robots.txt and
   licence rules, with `collected_by` saying so (decided by Alex, 10 December
   2026). Under 100 readable findings means reporting that, not topping up from a
   second draw (see "The draw" above).*
2. Extract the original papers into the corpus, then review them
   (`checkable review`). *Extracted 10 December 2026, into
   `validation/corpus/` (its own corpus). W068 (`tullis2011`) arrived on
   11 December and was extracted the same way and blind; both its cases are
   readable. 63 of the 68 findings collected are readable;
   `validation/corpus/cases.csv` gives each case's finding, or why there is
   none.*

   **Review by a person.** Alex Bristow reviews 18 cases before the freeze
   (`checkable --root validation/corpus review <source> --by AB`), listed in
   `validation/corpus/review.csv`:
   - the 8 cases that are uncertain matches or not readable: P1-014, P1-016,
     P1-025, P1-072, P1-135, P1-136, P1-142, P1-145;
   - 10 more drawn at random from the other 58 readable cases, sorted by case
     id, with Python's `random.Random(20261210).sample(cases, 10)`: P1-032,
     P1-047, P1-066, P1-081, P1-091, P1-101, P1-120, P1-143, P1-144, P1-146.

   Cases extracted from originals that arrive before the freeze join the
   review if they are uncertain or not readable. The random ten aren't
   redrawn.
3. `checkable cases --fred .cache/fred/2026.11.2/fred.csv` writes
   `validation/sample.csv`: each readable case's finding, its replication's
   year (FReD's `year_r`, read only to date the prediction), and the original's
   n and p for the comparisons. It also prints the readable findings against
   the rest. Rerun it after the last extraction.
4. **Freeze**, when Alex says the method is settled:
   `checkable freeze --confirm --by "Alex Bristow"`.
5. `checkable --root validation/corpus predict --sample validation/sample.csv --out validation/predictions.csv`
6. Only now compute the outcomes, with the R commands under "Where the
   outcomes come from", into `validation/outcomes.csv`.
7. `checkable score --outcomes validation/outcomes.csv`
