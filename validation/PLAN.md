# Testing the rules against replications: the plan

Status: **a draft, not frozen.** Nothing has been scored. This plan and the
rules are frozen together, by a person, with
`groundwork freeze --rules v0 --confirm --by NAME` (or `--rules v1`, the
proposed revision; see RULES.md). After that, neither can
change without starting again under a new name, and scoring is allowed. Until
then, `groundwork score` refuses to run.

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

**How the draw was done (10 December 2026).** `groundwork draw` drew from FReD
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
  `src/groundwork/fred.py` ports that conversion from the FReD R package.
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
- `groundwork predict` writes these predictions to a file, and stamps each one
  with the fingerprint of the rules it used. It never reads outcomes.

## Keeping the predictions blind

- Extraction works from the original paper only. Nobody extracting opens the
  replication or looks at its outcome in FReD.
- One gap can't be closed: a language model may have read about a famous
  replication during training. To see how much that matters, the scores below
  are also reported separately for findings whose replication appeared after
  the extracting model's training cut-off.

## How it is scored

All of these are computed by `groundwork score`, which refuses to run unless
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
- **Sample size alone.** The original study's n, as a ranking (AUC only).
- **p-value alone.** The original study's p, as a ranking (AUC only).

### What counts as a pass

v0 passes only if **both** of these hold:

1. **Brier.** Its Brier score beats the constant 0.36. The 95% bootstrap
   interval for the improvement (2,000 resamples, seed 1) must lie above zero.
   Each resample draws whole papers, with replacement, and takes every finding
   of each paper drawn. Findings from one paper aren't independent (decided by
   Alex, 10 December 2026).
2. **AUC.** Its AUC is above 0.5 and above both the sample-size and p-value
   rankings.

Anything else is a fail. It gets reported the same way, with the same table.

## What happens afterwards

The scores are published whatever they are. New rules (v1) may be shaped by
what we learn, but they must be tested on a fresh draw, never on these
findings.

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
   (`groundwork review`). *Extracted 10 December 2026, into
   `validation/corpus/` (its own corpus). 61 of the 66 findings collected are
   readable; `validation/corpus/cases.csv` gives each case's finding, or why
   there is none. Not yet reviewed by a person.*
3. **Freeze**: a person picks v0 or v1 and runs
   `groundwork freeze --rules v0 --confirm --by NAME` (or `--rules v1`).
4. `groundwork predict --sample validation/sample.csv`
5. Only now fetch FReD's outcomes for the sample, into
   `validation/outcomes.csv`.
6. `groundwork score --outcomes validation/outcomes.csv --constant 0.36`
