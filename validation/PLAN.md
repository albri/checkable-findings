# Testing the rules against replications: the plan

Status: **written before any prediction was made or any outcome read.** This
plan is frozen together with rules v0 (not the proposed v1) once collection
closes on 17 December 2026, when Alex Bristow runs
`cfx freeze --rules v0 --confirm --by "Alex Bristow"`. That writes
`rules/v0.freeze.yaml`, which records the date and fingerprints this file, the
rules and the code. While that record exists and still matches, nothing here
can change without starting again under a new name. Until it exists,
`cfx score` refuses to run.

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

**Exactly how the outcomes are computed.** These commands run only after the
predictions are written (step 5 below). They use the FReD R package (version
0.2.0) at commit `b8e12bd5f977e209afe18943f3edb5f777d9689c` of
github.com/forrtproject/FReD, the code `src/checkable_findings/fred.py` was ported
from. They follow its `load_fred_data()` step by step, except that they read
only the pinned file. `load_fred_data()` falls back to the data bundled with
the package if the file can't be read, and a different release must not slip
in that way. From the repository root, in R 4.3 or later:

```r
remotes::install_github("forrtproject/FReD@b8e12bd5f977e209afe18943f3edb5f777d9689c")
stopifnot(file.exists("validation/predictions-v0.csv"))  # predictions come first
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
  reported_success = judge("reported_success", reported_success = rows$reported_success, result = rows$result)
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
4. **Collection closes on 17 December 2026.** Originals that arrive by then
   are extracted, the same way and blind, before the freeze. Nothing is added
   after the freeze, even if more originals turn up. A copy counts as readable
   only if it prints the result FReD lists, so its numbers can be checked
   against the paper's words; `validation/corpus/cases.csv` gives each case's
   status and reason.

**How the draw was done (10 December 2026).** `cfx draw` drew from FReD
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
  finding, up to four. Findings from one paper aren't independent, so the
  bootstrap resamples papers (see "What counts as a pass").

## What is predicted

- **The unit is the original finding**, not a conclusion. It is the record of
  the effect that FReD says was replicated.
- **Its prediction is the finding's confidence under the frozen rules**, after
  contradictions. The literature is taken as of the year before the
  replication was published (`--as-of`), with the replication itself left out.
- `cfx predict` writes these predictions to a file, and stamps each one
  with the fingerprint of the rules it used. It never reads outcomes.

## Keeping the predictions blind

- Extraction works from the original paper only. Nobody extracting opens the
  replication or looks at its outcome in FReD.
- One gap can't be closed: a language model may have read about a famous
  replication during training. To see how much that matters, the scores below
  are also reported separately for findings whose replication appeared after
  the extracting model's training cut-off. (For the 61 findings readable on
  10 December 2026 that subset is empty: the extracting model, Claude Opus 5.5,
  has a June 2026 cut-off, and the latest replication is from 2025. See "What
  we expect".)

## How it is scored

All of these are computed by `cfx score`, which refuses to run unless
the freeze record still matches the rules, the code and this plan.

- **Brier score.** The average squared gap between the confidence and what
  happened (1 if it replicated, 0 if not). Lower is better.
- **Discrimination (AUC).** The chance that a finding that replicated got a
  higher number than one that didn't. 0.5 is a coin toss.
- **Calibration.** In each band of confidence (0–0.2, 0.2–0.4 and so on), how
  often findings actually replicated. Reported, but not a pass or fail for v0:
  the v0 numbers were not built to be probabilities.
- **Log loss.** Reported for completeness.

### The comparisons, fixed in advance

- **A constant.** Every finding gets 0.36, the share of significant results
  that replicated in the Open Science Collaboration's 2015 project. The figure
  comes from an earlier sample, so it can't have peeked at this one.
- **Sample size alone.** The original study's n as FReD records it (`n_o`),
  as a ranking, larger first (AUC only).
- **p-value alone.** The original study's p, as a ranking, smaller first (AUC
  only). It is the p the draw used to decide the original was significant:
  worked out from the effect size as r and `n_o`, as FReD's `significance_r`
  criterion does. FReD's printed p (`pval_value_o`) isn't used. For 34 of the
  61 findings readable on 10 December it is only a bound, such as p < .001,
  and 2 are blank, so it can't rank them.

Both come from the original study's columns, which the draw already reads, so
no replication column is opened for them. `cfx cases` writes them into
`validation/sample.csv`, and `cfx predict` copies them beside each confidence,
so all three rankings are written down before any outcome is read. In every
AUC, ties count half.

### What counts as a pass

v0 passes only if **both** of these hold:

1. **Brier.** Its Brier score beats the constant 0.36. The 95% bootstrap
   interval for the improvement (2,000 resamples, seed 1) must lie above zero.
   Each resample draws whole papers, with replacement, and takes every finding
   of each paper drawn. Findings from one paper aren't independent (decided by
   Alex, 10 December 2026).
2. **AUC.** Its AUC is above 0.5 and above both the sample-size and p-value
   rankings, on the same cases. Equal is not above.

Anything else is a fail. It gets reported the same way, with the same table.
`cfx score` prints both criteria and the verdict. The code that decides is in
`validation.py`, which the freeze pins.

## What we expect

Written on 10 December 2026, after the originals were extracted and before any
prediction was made or any outcome read. No confidence has been computed for
any sampled finding; these follow from the rules and from what the extraction
recorded about the designs.

- **v0's numbers on these findings come down mostly to sample-size bands.**
  Each prediction is a single lab study's own confidence. That is its starting
  value (0.80 for an experiment, 0.60 if correlational), minus 0.20 under 50
  people or 0.10 under 100, minus 0.10 when preregistration isn't stated, and
  minus 0.20 if a printed p doesn't recompute and changes the conclusion. Of
  the 61 readable findings, 53 are coded as randomised experiments. None has a
  p that fails to recompute, and none is contradicted by another finding in
  the corpus. So the predictions will sit on a few values, set almost entirely
  by n. Criterion 2, beating "sample size alone" on AUC, may well fail: that
  ranking uses the same n, more finely.
- **n is counted in people, which may rank well-powered designs backwards.**
  At least 11 of the 61 compare conditions within the same people, and 19
  have fewer than 50 people. A within-person experiment with 15 people can be
  well powered, yet v0 marks it as the weakest evidence. If such designs
  replicate more often, v0's AUC could fall below 0.5 for a reason the rules
  can't see.
- **Preregistration is rarely stated: 57 of the 61 don't say.** The
  preregistration step therefore barely separates findings.
- **The training cut-off split will be empty.** Every replication of the 61
  is dated before the extracting model's cut-off, so the scores can't be
  checked separately for findings the model couldn't have read about.
- **Rules v1 would predict almost the same numbers.** Its changes act on
  conclusions, on findings that contradict each other, and on meta-analyses.
  Only one of the 61 is a meta-analysis. That is why v0, the rule set written
  before the draw, is the one frozen.

## What happens afterwards

The scores are published whatever they are. Rules that take account of design
(a v2: within-person comparisons, n in the right unit, starting points for lab
work rather than clinical trials) may be shaped by what we learn. They are
tested on a fresh FReD draw later, never on this sample. The proposed v1 isn't
tested here either.

## Steps

1. Draw the sample from the pinned FReD release, and write
   `validation/sample.yaml` with the release, its sha256 and the seed. *Done
   10 December 2026. `validation/collection.csv` lists where each original's
   free copy came from. The copies themselves stay private, in
   `.cache/originals/`. Search agents fetched a free, legal copy of 31 of the
   123 papers. Alex's agents then collected 25 more, each checked the same
   way, which makes 56 papers and 66 of the 150 findings. The other 67 papers
   (84 findings) are listed for people to find in `validation/not-found.csv`.
   Alex's own agents may fetch those too, under the same robots.txt and
   licence rules, with `collected_by` saying so (decided by Alex, 10 December
   2026). Under 100 readable findings means reporting that, not topping up from a
   second draw (see "The draw" above).*
2. Extract the original papers into the corpus, then review them
   (`cfx review`). *Extracted 10 December 2026, into
   `validation/corpus/` (its own corpus). 61 of the 66 findings collected are
   readable; `validation/corpus/cases.csv` gives each case's finding, or why
   there is none.*

   **Review by a person.** Alex Bristow reviews 18 cases before the freeze
   (`cfx --root validation/corpus review <source> --by AB`), listed in
   `validation/corpus/review.csv`:
   - the 8 cases that are uncertain matches or not readable: P1-014, P1-016,
     P1-025, P1-072, P1-135, P1-136, P1-142, P1-145;
   - 10 more drawn at random from the other 58 readable cases, sorted by case
     id, with Python's `random.Random(20261210).sample(cases, 10)`: P1-032,
     P1-047, P1-066, P1-081, P1-091, P1-101, P1-120, P1-143, P1-144, P1-146.

   Cases extracted from originals that arrive by 17 December join the review
   if they are uncertain or not readable. The random ten aren't redrawn.
3. `cfx cases --fred .cache/fred/2026.11.2/fred.csv` writes
   `validation/sample.csv`: each readable case's finding, its replication's
   year (FReD's `year_r`, read only to date the prediction), and the original's
   n and p for the comparisons. Rerun it after the last extraction.
4. **Freeze**, after collection closes on 17 December 2026:
   `cfx freeze --rules v0 --confirm --by "Alex Bristow"`.
5. `cfx --root validation/corpus predict --sample validation/sample.csv --out validation/predictions-v0.csv`
6. Only now compute the outcomes, with the R commands under "Where the
   outcomes come from", into `validation/outcomes.csv`.
7. `cfx score --outcomes validation/outcomes.csv --predictions validation/predictions-v0.csv --constant 0.36`
