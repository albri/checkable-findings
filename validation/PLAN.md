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
2. **AUC.** Its AUC is above 0.5 and above both the sample-size and p-value
   rankings.

Anything else is a fail. It gets reported the same way, with the same table.

## What happens afterwards

The scores are published whatever they are. New rules (v1) may be shaped by
what we learn, but they must be tested on a fresh draw, never on these
findings.

## Steps

1. Draw the sample from the pinned FReD release, and write
   `validation/sample.yaml` with the release, its sha256 and the seed.
2. Extract the original papers into the corpus, then review them
   (`groundwork review`).
3. **Freeze**: a person picks v0 or v1 and runs
   `groundwork freeze --rules v0 --confirm --by NAME` (or `--rules v1`).
4. `groundwork predict --sample validation/sample.csv`
5. Only now fetch FReD's outcomes for the sample, into
   `validation/outcomes.csv`.
6. `groundwork score --outcomes validation/outcomes.csv --constant 0.36`
