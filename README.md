# groundwork

**Check what scientific claims stand on.**

A paper says something, and other papers build on it. Today a small, shaky
study looks just as solid as a large, careful one once it has been cited, and
when it later fails, nothing downstream notices. groundwork turns papers into
records that say exactly what was measured, point back to the words they came
from, and carry a confidence anyone can recompute. When a foundation weakens,
everything built on it is recomputed too.

This is a first working version: the record format, a checker, the confidence
rules, and one real paper worked through end to end. The same format also holds
links found in data, such as linkfinder's; see
[docs/datasets.md](docs/datasets.md).

## What it found in its first paper

The worked example is Lurquin et al. (2016), *No Evidence of the Ego-Depletion
Effect across Task Characteristics and Individual Differences* (PLOS ONE,
CC BY 4.0). It's a preregistered study of 200 people that tried and failed to
find "ego depletion", the idea that using self-control tires it out.

From that paper groundwork recorded 19 results, 4 claims, 2 figures and the
papers it leans on. Then it checked them:

- **All 38 quotes** in the records were found word for word in the published
  text, so every record can be traced to its source.
- **55 checks passed**: p-values recomputed from the test statistics, effect
  sizes from the means, degrees of freedom from the sample size, and the error
  bars in Figure 1 are standard errors, as the caption says.
- **Figure 4 doesn't match the paper's own table.** In the bar chart, both bars
  for the group told to ignore the words sit almost exactly 1 point higher than
  Table 1 and the text say (3.20 vs 2.19, and 8.26 vs 7.26, on a 0 to 9 scale).
  The table and the tests agree with each other, so the chart is probably the
  one that's off, perhaps drawn on a 1 to 10 scale. A quick search found no
  correction notice.
- **Small arithmetic slips:** two p-values (.362 and .454) are about .007
  higher than their F statistics give; one effect size (0.22) is 0.01 higher
  than its t statistic gives; two ANOVA results report degrees of freedom that
  don't quite fit the design described.
- **One claim goes beyond its evidence.** "Ego depletion may not be a reliable
  effect" is about people and self-control in general; this study measured
  undergraduates, one task and one kind of memory test. The authors hedge it
  themselves ("suggesting") and lean on four other papers not yet in the corpus.

None of this changes the paper's conclusions. It's the kind of thing a careful
reader might catch, done every time and written down.

Confidence under the version 0 rules: the main finding (no effect) scores 0.80;
the general claim scores 0.80 but with three scope flags and four of its five
supports unread; the claim that the working memory test measures self-control
can't be scored until the papers it relies on are added.

## How it works: four layers

```
  layer 3  judgement      how much to trust each claim, under named rules   judged/, rules/
             ▲
  layer 2  normalisation  the paper's words mapped to shared concepts       vocab/
             ▲
  layer 1  extraction     results, claims, figures, each quoting its source extracted/
             ▲
  layer 0  source         the paper as published: a link and a fingerprint  sources/
```

Each layer only adds to the one below. The source never changes. Extraction
can be redone by a better model. Concepts and their links grow as more papers
come in. Judgement can be redone under different rules, side by side.

## Try it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run groundwork fetch lurquin2016      # download a paper, check its fingerprints
uv run groundwork check                  # recompute what the papers report
uv run groundwork confidence             # a confidence for every claim
uv run groundwork why lurquin2016.c2     # the chain behind one number
uv run groundwork lineup --by-year       # pool the results that answer the same question
uv run groundwork links                  # which studies build on, or contradict, which
uv run groundwork enters <study>         # what changes when one study enters the corpus
uv run groundwork review <study>         # a person confirms or corrects each record
uv run pytest
```

Each command is explained below.

- **`lineup`** takes a question from `questions/` and gathers every result
  that measures the same thing in the same direction. It pools them into one
  estimate, using the standard way of combining studies that may differ
  (random effects). It says why each other result was left out. `--as-of 2015`
  shows the picture as it stood in 2015, and `--preregistered-only` keeps only
  studies whose plan was written down in advance. Meta-analyses are shown
  beside the pool, not in it, because they already contain the same studies.
- **`enters`** compares the corpus with and without one study. It shows every
  number that moves and why, for example when a large replication contradicts
  an older finding.
- **`review`** shows a person one record at a time: the words it came from,
  what was recorded, and what the checker found. The person confirms it or
  types a correction. Each decision is saved in `reviews/`, and the record is
  marked as checked by a person.
- **`freeze`**, **`predict`** and **`score`** are the test against
  replications, described in [validation/PLAN.md](validation/PLAN.md). `score`
  refuses to run until a person has frozen the rules. Nothing is frozen yet.

The invented literature from the field guide is in `tests/fixtures/toy`:

```bash
uv run groundwork confidence --root tests/fixtures/toy --leave-out rep2016   # before the replication
uv run groundwork confidence --root tests/fixtures/toy                       # after it
uv run groundwork why studyr2017.c1 --root tests/fixtures/toy
```

## Words used here

- **Result:** one measured finding: what was compared, in whom, how big the
  difference was, and how many people. The basic unit. Two papers that never
  cite each other can be compared as soon as their results measure the same
  thing.
- **Claim:** a sentence the paper asserts, with a list of what it rests on.
- **Receipt:** who or what recorded an item, the exact words it came from, and
  whether a person has checked it.
- **Concept:** a shared name for an idea, so "willpower" in one paper and
  "self-control" in another can line up. Each paper's own words are kept.
- **Route:** one way of supporting a claim. A route is only as strong as its
  weakest part; separate routes add up.
- **Preregistered:** the researchers wrote down their plan before collecting
  data, so they couldn't quietly change it after seeing the results.
- **p-value, t, F, df:** the standard numbers a statistical test reports. They
  depend on each other, so one can be recomputed from the others to catch slips.
- **Effect size (d):** how big a difference is, in units of how much people
  vary. 0.2 is small, 0.5 medium, 0.8 large.
- **Error bar:** the line on top of a bar in a chart. It can show three quite
  different things (standard error, standard deviation, or a 95% interval), and
  charts often don't say which.

## Folders

| Folder | What's in it |
| --- | --- |
| `sources/` | Layer 0: one folder per paper or dataset with its licence, file links and fingerprints. Papers are downloaded into `.cache/`, never committed; datasets aren't downloaded by groundwork at all. |
| `extracted/` | Layer 1: one YAML file per study, either a paper or an analysis such as a linkfinder run. |
| `vocab/` | Layer 2: concepts and the links between them, each link with a confidence and a reason. |
| `rules/`, `RULES.md` | Layer 3's rules, dated. |
| `judged/` | Layer 3's output: `checks.yaml`, and `v0/` with every confidence and a readable `REPORT.md`. Written by the commands; don't edit by hand. |
| `outcomes/` | Retractions and replication results from outside sources (empty so far). |
| `schema/` | JSON Schema for every kind of record. |
| `extract/` | Tools for extraction; so far a bar-chart reader. |
| `src/groundwork/` | The checker and the rules engine. |
| `tests/` | Tests, and the field guide's toy literature as a fixture. |
| `examples/county-floods/` | A link linkfinder found in US county data, in the same format, as a small corpus of its own. |
| `docs/` | `datasets.md`: how datasets and links found in them are recorded. |
| `questions/` | The questions the corpus is gathered around; `lineup` pools the results that answer each one. |
| `reviews/` | What people decided about each record in `groundwork review`, with who and when. |
| `validation/` | The plan for testing the rules against replications, and later its predictions and scores. |

## Choices made where the design doc was silent

- **Python, three dependencies**: PyYAML, jsonschema, and ruamel.yaml, which
  lets `review` edit a record without losing the file's comments. The
  statistics, including the pooling, are written out in plain Python and
  cross-checked against SciPy in the tests, so the checker stays small and
  readable.
- **Numbers are stored exactly as printed** (`"1.46"`, `".146"`, `"<.001"`),
  because rounding matters: every check works with the range a rounded number
  allows, so it never flags a difference rounding could explain.
- **The doc's `check` is split in two.** `check` does arithmetic, figures, scope
  and quotes; `confidence` applies the rules. `why` is built. The frozen
  replication test is split into `freeze`, `predict` and `score`, so the order
  can be enforced. `extract` (model extraction) is not built yet.
- **Concepts sit beside the paper's words in layer 1**, following the doc's
  example; the links between concepts live in layer 2.
- **A claim's premises form one route unless marked otherwise**, so the
  default is the cautious weakest-link reading. Independent support has to be
  declared, and routes sharing a sample, lab or dataset count once anyway.
- **Judged step strengths live in the rule file, not the extraction,** because
  they're judgement.
- **Contradictions use the contradicting result's starting confidence,** so
  mutual contradictions can't loop.
- **Receipts use a `date` field, not `on`:** YAML reads a bare `on` as "true".

## What's next

Following the design doc's milestones:

1. ✅ Record format, rules, a checker that runs, one real paper.
2. Ten to fifty ego-depletion papers, extracted by a model and spot-checked by
   people, so the contradictions now waiting (Schmeichel 2007, Healey et al.
   2011) can take effect.
3. A clickable graph showing confidence before and after 2016.
4. The real test: 100 to 200 findings from FReD, with confidence frozen before
   each replication, compared with what the replication found.

## Licences

The repository has two parts under two licences.

- **The code is under the MIT licence** (see [LICENSE](LICENSE)). That covers
  the program and its tests (`src/`, `tests/`), the extraction tools
  (`extract/`) and the record formats (`schema/`).
- **The records, rules and writing are under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** That covers:
  - what was recorded from each source: `sources/`, `extracted/`, `vocab/` and
    `outcomes/`
  - the judgement layer and its output: `rules/`, `judged/`, `questions/` and
    `reviews/`
  - the worked examples, the plans and the explanations: `examples/`,
    `validation/`, `docs/`, `README.md` and `RULES.md`

  Anyone can reuse and adapt them, including commercially, as long as they
  credit "the groundwork contributors" and link back.

**Quoted words stay under their own licence.** The records quote the papers and
datasets they come from. Those quotes keep their authors' licence and credit,
which each source's `source.yaml` names. Papers that aren't openly licensed are
represented only by numbers and short quotes, never their full text, and no
paper or dataset is stored here: only links and fingerprints.

## Credits

The worked example quotes short passages from Lurquin, Michaelson, Barker,
Gustavson, von Bastian, Carruth and Miyake (2016), PLOS ONE 11(2): e0147770,
<https://doi.org/10.1371/journal.pone.0147770>, published under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Figure values were
measured from its published images.

The dataset example describes files built by linkfinder from Wikimedia pageview
counts (CC0), FEMA's OpenFEMA flood insurance claims and NOAA's GHCN-Daily
records (both US government works, public domain).
