# The proof of concept: what's built and what it found

This is the practical companion to the essay in the [README](../README.md): what
the code does, what it found on its first eight papers, how to run it, and the
choices made where the design was silent.

## What it found in its first paper

The worked example is Lurquin et al. (2016), *No Evidence of the Ego-Depletion
Effect across Task Characteristics and Individual Differences* (PLOS ONE,
CC BY 4.0). It's a preregistered study of 200 people that tried and failed to
find "ego depletion", the idea that using self-control tires it out.

From that paper it recorded 19 findings, 4 conclusions, the 2 figures drawn
from those findings, and 20 links: which findings each conclusion rests on, and
which other papers it leans on or goes against. Then it checked them:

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
- **One conclusion went beyond its evidence, until its sources arrived.** "Ego
  depletion may not be a reliable effect" is about people and self-control in
  general; this study measured undergraduates, one task and one kind of memory
  test. The authors hedge it themselves ("suggesting") and lean on four other
  papers. With only Lurquin in the corpus, the checker flagged the claim as
  broader than its evidence. Three of those four papers are now in, and one of
  them, a review pooling 198 published tests, is as broad as the claim, so the
  flags are gone.

None of this changes the paper's conclusions. It's the kind of thing a careful
reader might catch, done every time and written down.

Confidence under the rules: the main finding (no effect) scores 0.80. So does
the general conclusion, whether one of its five supports is read or four: they
share studies, so they count once, at the strongest (see below for how that
came about). The conclusion that the working memory test measures self-control
can't be scored until the papers it relies on are added.

## What it found across eight papers on one question

The corpus now holds eight papers on one question: **does using
self-control on one task make people give up sooner on the next?** They are
two reviews that pool many studies (Carter and McCullough 2014, Dang 2018),
four small experiments (Carter and McCullough 2013, Xu et al. 2014, Lurquin et
al. 2016, Boat et al. 2020), a reanalysis of data from a 20-lab project (Vadillo et
al. 2018) and a preregistered test run in 36 labs (Vohs et al. 2021). From
them it recorded 74 findings and 21 conclusions.

- **All 165 quotes** were found word for word in the published texts, and
  **118 checks passed**.
- **Six numbers don't add up**: Lurquin's five, and one of Xu et al.'s p-values
  (.993, where the F statistic gives .97 to .98).
- **Small slips the extraction caught**: Dang's Table 2 says 39 effects where
  Table 1 adds up to 40; Xu et al. give their combined samples as 102 and 83
  people, where 101 and 84 were analysed.

**Pooling the findings that answer the question** (`checkable lineup`): five
findings measure persistence after a self-control task. Together they give
d = +0.09, 95% interval −0.05 to +0.23: close to zero. The 36-lab study, the
only preregistered one, gives d = +0.12 (−0.00 to +0.24) on its own. Beside the
pool, the reviews tell the history. The 198 published tests average d = +0.68.
Corrected for the bias towards publishing small studies with big effects,
that falls to between −0.10 and
+0.50, depending on the method. Dang's review finds 0.38. Fifty-five other
findings were left out, each with the reason (a different outcome, the same
people counted twice, or no effect size).

A second question is the one most of these papers' general conclusions are
about: **does using self-control lower performance on any later task that
needs it**, not only persistence? Nine findings answer it (working memory,
persistence and Stroop tasks, through the vocabulary's mappings). They pool to
d = +0.01, 95% interval −0.10 to +0.12, which rules out even a small effect
either way. Its pool is `checkable lineup --question depletion-performance`.

**When a replication enters** (`checkable enters`):
- *Vadillo et al. (2018)* reanalyse Many Labs 3, a 20-lab project whose random
  task order put the Stroop colour-naming task before an unsolvable anagram for
  some people and after it for others, and set their null result against Dang's estimate
  for Stroop studies: they had the power to detect even its low end. When
  Vadillo enters, confidence in Dang's Stroop-only estimate falls from 0.70 to
  0.21, and in Dang's general conclusion from 0.42 to 0.35.
- *Vohs et al. (2021)*, the largest study, and the only preregistered one among
  the five pooled, moves the pooled estimate and narrows its interval (from
  −0.18 to +0.32, to −0.05 to +0.23). Through the pool it also lowers Dang's
  general conclusion, which says the effect is real, from 0.49 to 0.35. It
  moves no finding, because it doesn't say it supports or contradicts any of
  the other papers, and the older papers can't cite it.
- *Carter and McCullough (2014)*, the review, raises two conclusions in other
  papers that rest on it: Xu et al.'s "depletion may have more limited effects
  than published studies imply", from 0.30 to 0.79, and one of Carter and
  McCullough's own from 2013, from 0.60 to 0.70. Two more read it but don't
  move, because something at least as strong already holds them up.

The results are in `judged/lineup/` and `judged/enters-*.md`.

**What these papers taught the rules.** They exposed two flaws, both fixed
before any test ([RULES.md](../RULES.md) has each change and the case behind
it):
- **Separate lines of support added up too quickly.** Lurquin's general claim
  rests on its own null study and on three small or bias-corrected sources.
  Adding them up took it to 0.97, while Dang's review, which says the
  opposite, sat at 0.70, and nothing joined the two. Now routes that share
  studies count once, a route whose evidence is narrower than its conclusion
  steps down (GRADE's indirectness), and routes add at most 0.10 above the
  strongest. Lurquin's claim scores 0.80.
- **Evidence flowed only along stated links.** The largest study in the corpus
  changed no conclusion: two papers could measure the same thing and never
  affect each other's numbers. Now the pooled findings that answer a question
  count for or against every conclusion that says it answers that question.
  Here they pool to no reliable effect, with certainty 0.50, so Dang's review
  scores 0.35 (0.70 × (1 − 0.50)), and the 36-lab test moves it when it
  enters.

A smaller one: a meta-analysis is judged by its interval, not by counting its
effects as people, so seven review findings start at 0.70 rather than 0.50.

## What it records: four things

- **Sources:** anything published. A paper, a preprint, a registered plan, a
  replication, a review that pools many studies, a retraction notice, a
  textbook entry, a news story, or a dataset. Each source is stored as a link
  and a fingerprint, never the thing itself.
- **Findings:** something measured. What was compared, in whom, when and how,
  how big the difference was and how sure. Each finding says where in the
  source it came from (a sentence, a table cell, a chart, a data file) and
  quotes the words.
- **Conclusions:** something a source asserts, such as "ego depletion may not
  be a reliable effect", with what it is about.
- **Links:** how one item bears on another, written as a short sentence:
  "this finding *supports* that conclusion", "this conclusion *assumes* that
  one", "this replication *did not repeat* that finding", "this notice
  *retracts* that paper". A link can join two items in the same paper or in
  different papers.

Two papers that never cite each other can still be compared, as soon as their
findings measure the same thing.

## How much to trust each one

Each finding gets a confidence between 0 and 1. It starts from how the finding
was produced (a randomised experiment starts higher than an observational
study) and steps down for the reasons medicine uses to rate evidence: risk of
bias (for example, no plan written down in advance), inconsistency,
indirectness, imprecision (too few people, or other independent units) and
publication bias. Every step is shown with its reason.

A conclusion's confidence comes from what it rests on. A chain is only as
strong as its weakest link, separate lines of support add up, and when a
finding fails, everything resting on it drops too. [RULES.md](../RULES.md) has the
rules and their numbers.

**Every score also says what it doesn't cover.** Beside each number is a list
of what nobody has recorded yet: whether the risk of bias was assessed, who
funded the work, whether the data are available, how many analyses were tried,
and which supporting papers haven't been read. A high number with a long list
is weaker than it looks.

The records follow existing standards wherever one fits, such as PICO for what
a finding measures, GRADE and Cochrane's risk-of-bias tools for judgement, and
W3C's standards for quotes and provenance. [docs/standards.md](standards.md)
lists them, field by field.

## How it's built: four layers

```
  layer 3  judgement      how much to trust each item, under named rules     judged/, rules/
             ▲
  layer 2  normalisation  the sources' words mapped to shared concepts        vocab/
             ▲
  layer 1  extraction     findings, conclusions and links, each with a quote extracted/
             ▲
  layer 0  source         the source as published: a link and a fingerprint  sources/
```

Each layer only adds to the one below. The source never changes. Extraction
can be redone by a better model. Concepts and their links grow as more papers
come in. Judgement can be redone under different rules, side by side.

## Try it

You need [uv](https://docs.astral.sh/uv/), and the command is `checkable`.

```bash
uv sync
uv run checkable fetch lurquin2016      # download a source, check its fingerprints
uv run checkable check                  # recompute what the sources report
uv run checkable confidence             # a confidence for every finding and conclusion
uv run checkable why lurquin2016.c2     # the chain behind one number
uv run checkable lineup --by-year       # pool the findings that answer each question
uv run checkable links                  # which sources build on, or go against, which
uv run checkable enters <source>        # what changes when one source enters the corpus
uv run checkable review <source>        # a person confirms or corrects each record
uv run checkable export                 # each finding and conclusion as a nanopublication
uv run checkable upgrade                # move records written in the first format to this one
uv run checkable confidence --rules my-rules.yaml  # the same under a rule file of your own (why and enters take --rules too)
uv run pytest
```

Each command is explained below.

- **`lineup`** takes each question in `questions/` (or one, with `--question`) and gathers every finding
  that measures the same thing in the same direction. It pools them into one
  estimate, using the standard way of combining studies that may differ
  (random effects). It says why each other finding was left out. `--as-of 2015`
  shows the picture as it stood in 2015, and `--preregistered-only` keeps only
  findings whose plan was written down in advance. Reviews that pool studies
  themselves are shown beside the pool, not in it, because they already
  contain the same studies.
- **`enters`** compares the corpus with and without one source. It shows every
  number that moves and why, for example when a large replication goes
  against an older finding.
- **`review`** shows a person one record at a time: the words it came from,
  what was recorded, and what the checker found. The person confirms it or
  types a correction. Each decision is saved in `reviews/`, and the record is
  marked as checked by a person.
- **`export`** writes each finding and conclusion as a nanopublication: a small,
  standard file holding one statement, where it came from and who recorded it,
  so it can be shared and cited on its own.
- **`upgrade`** rewrites records made in the first version of the format
  (results, claims, figures and dependencies) as findings, conclusions and
  links. Nothing about their checks or numbers changes.
- **`freeze`**, **`predict`** and **`score`** are the test against
  replications, described in [validation/PLAN.md](../validation/PLAN.md). `score`
  refuses to run until a person has frozen the rules. Nothing is frozen yet.

The invented literature from the field guide is in `tests/fixtures/toy`:

```bash
uv run checkable confidence --root tests/fixtures/toy --leave-out rep2016   # before the replication
uv run checkable confidence --root tests/fixtures/toy                       # after it
uv run checkable why studyr2017.c1 --root tests/fixtures/toy
```

## Words used here

- **Finding:** one thing measured: what was compared, in whom, how big the
  difference was, and how many people. The basic unit.
- **Conclusion:** a sentence a source asserts. What it rests on is written as
  links.
- **Link:** a short sentence joining two items: supports, contradicts,
  assumes, extends, applies, replicates, retracts, corrects, or just mentions.
- **Receipt:** who or what recorded an item, the exact words it came from, and
  whether a person has checked it.
- **Concept:** a shared name for an idea, so "willpower" in one paper and
  "self-control" in another can line up. Each paper's own words are kept.
- **Route:** one line of support for a conclusion. A route is only as strong as
  its weakest part; separate routes add up.
- **Preregistered:** the researchers wrote down their plan before collecting
  data, so they couldn't quietly change it after seeing the results.
- **Risk of bias:** whether something about how a study was run could have
  pushed its result one way, judged area by area (how people were assigned,
  who dropped out, how the outcome was measured, and so on).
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
| `sources/` | Layer 0: one folder per source with its licence, file links and fingerprints. Papers are downloaded into `.cache/`, never committed; datasets aren't downloaded at all. |
| `extracted/` | Layer 1: one YAML file per source, holding its samples, findings, conclusions and links. |
| `vocab/` | Layer 2: concepts and how they relate, each relation with a confidence and a reason. |
| `rules/`, `RULES.md` | Layer 3's rules (`rules/rules.yaml`), dated, and why each is there. |
| `judged/` | Layer 3's output: `checks.yaml`; `confidence.yaml` with every confidence, a readable `REPORT.md`, and `enters-*.md`, what changes as each source enters; `lineup/` with the pooled estimates. Under a rule file of your own, confidence goes in `judged/<its name>/`. Written by the commands; don't edit by hand. |
| `schema/` | JSON Schema for every kind of record. |
| `extract/` | Tools for extraction; so far a bar-chart reader. |
| `src/checkable_findings/` | The checker and the rules engine. |
| `tests/` | Tests, and the field guide's toy literature as a fixture. |
| `examples/county-floods/` | A link linkfinder found in US county data, in the same format, as a small corpus of its own. |
| `docs/` | How to add a paper (`extracting.md`), how datasets are recorded (`datasets.md`), and the standards followed (`standards.md`). |
| `questions/` | The questions the corpus is gathered around; `lineup` pools the findings that answer each one. |
| `reviews/` | What people decided about each record in `review`, with who and when. |
| `validation/` | The plan for testing the rules against replications, and later its predictions and scores. |

`export/`, written by `checkable export`, isn't kept in the repository.

## Design choices

- **Python, three dependencies**: PyYAML, jsonschema, and ruamel.yaml, which
  lets `review` and `upgrade` edit a record without losing the file's
  comments. The statistics, including the pooling, are written out in plain
  Python and cross-checked against SciPy in the tests, so the checker stays
  small and readable.
- **Numbers are stored exactly as printed** (`"1.46"`, `".146"`, `"<.001"`),
  because rounding matters: every check works with the range a rounded number
  allows, so it never flags a difference rounding could explain.
- **Checking and judging are separate commands.** `check` does arithmetic,
  figures, scope and quotes; `confidence` applies the rules, and `why` explains
  a number. The replication test is split into `freeze`, `predict` and
  `score`, so the order can be enforced. Model extraction isn't built yet.
- **Figures aren't records of their own.** A bar in a chart is one more place a
  finding was reported, so each bar sits on its finding, with what the error
  bars show. The checker compares the bar with the finding's own numbers.
- **A conclusion's support comes only from its own source.** What a paper says
  its conclusion rests on is recorded in that paper's file. Another paper can
  go against it, replicate it or retract it, but can't add to its support.
- **Concepts sit beside the source's words in layer 1**; the relations between
  concepts live in layer 2.
- **A conclusion's premises form one route unless marked otherwise**, so the
  default is the cautious weakest-link reading. Independent support has to be
  declared, and routes sharing a sample, lab or dataset count once anyway.
- **Funding and conflicts of interest are recorded, not penalised.** Whether
  they should count, and how much, is for the rules to test.
- **Judged step strengths live in the rule file, not the extraction,** because
  they're judgement.
- **A contradicting finding counts at its confidence after its own
  contradictions,** so a rebuttal helps what it defends. Findings that
  contradict each other in a loop count at their starting confidence, so the
  sums can't go round in circles.
- **Receipts use a `date` field, not `on`:** YAML reads a bare `on` as "true".

## The replication test's sample

`checkable draw` took 150 findings from FReD 2026.11.2 without reading any
replication outcome; [validation/PLAN.md](../validation/PLAN.md) says how. 867
of FReD's 1,866 original findings were eligible. Most of the rest report an
effect size FReD can't convert to r, so it can't score them either.

The 150 findings come from 123 papers. Search agents that saw only each
paper's citation and DOI looked for a free, legal copy, on routes robots.txt
allows. They found one for 57 papers, covering 68 findings:
- 47 from the publisher's version
- 14 from accepted manuscripts
- 7 from preprints, whose numbers may differ from the published version

Most of the rest are behind a paywall, and a few open ones sit behind bot
checks, which the agents respected. Google Scholar wasn't used, because its
robots.txt bars automated searching. `validation/not-found.csv` lists the 66
papers still missing, and `validation/collection.csv` where each copy came
from. The copies are kept out of the repository.

**Extracting the originals.** The 57 papers are in `validation/corpus/`, a
corpus of its own so the ego-depletion numbers above don't move. Claude Opus
5.5 extracted them from the originals alone, with no web access and nothing
about any replication. No person has reviewed them yet.
- 192 findings and 107 conclusions; all 494 quotes are found in the papers'
  text.
- 63 of the 68 sampled findings are readable: the copy prints the result FReD
  lists. Three of those are uncertain matches. The other five aren't in the
  copy (a working paper without that study, numbers only in a supplement, or a
  FReD row attached to the wrong paper). `validation/corpus/cases.csv` says
  which finding is each case, or why there is none.
- 52 of the 57 copies are PDFs, whose text layers often drop "=" and "<".
  Every test value was read off the page image.
- Of the 63, 53 are coded randomised experiments, 59 don't say whether they
  were preregistered, and 19 have fewer than 50 people. At least eleven
  compare conditions within the same people.

The plan asks for 100; the first run is a pilot on these 63.

## What's next

1. **The replication test.** Freeze the rules, the code, the plan, the corpus
   and the sample together, put the freeze's fingerprint on OSF, then score the
   63 findings against what their replications found. The plan says what to
   expect before any prediction. A larger, locked draw follows.
2. **More of the ego-depletion literature.** Nine contradictions are still
   waiting for the papers they point at, most often Hagger et al. (2010) and
   Schmeichel (2007).
3. **Extraction by a model end to end,** spot-checked by people, with its error
   rate published.
4. **A clickable graph** of confidence in ego depletion before and after 2016.

## Funding and interests

The format asks every source what funded it and what conflicts its authors
declare. This project's own answers, as Alex Bristow states them:

- **Funding:** self-funded.
- **Conflicts of interest:** none.

## Licences

The repository has two parts under two licences.

- **The code is under the MIT licence** (see [LICENSE](../LICENSE)). That covers
  the program and its tests (`src/`, `tests/`), the extraction tools
  (`extract/`) and the record formats (`schema/`).
- **The records, rules and writing are under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** That covers:
  - what was recorded from each source: `sources/`, `extracted/` and `vocab/`
  - the judgement layer and its output: `rules/`, `judged/`, `questions/` and
    `reviews/`
  - the worked examples, the plans and the explanations: `examples/`,
    `validation/`, `docs/`, `README.md` and `RULES.md`

  Anyone can reuse and adapt them, including commercially, as long as they
  credit "the contributors to this repository" and link back.

**Quoted words stay under their own licence.** The records quote the papers and
datasets they come from. Those quotes keep their authors' licence and credit,
which each source's `source.yaml` names. Papers that aren't openly licensed are
represented only by numbers and short quotes, never their full text, and no
paper or dataset is stored here: only links and fingerprints.

## Credits

The records quote short passages from these papers. Each `sources/*/source.yaml`
gives the full author list and the licence as the publisher states it.

- Lurquin, Michaelson, Barker, Gustavson, von Bastian, Carruth and Miyake
  (2016), PLOS ONE 11(2): e0147770, <https://doi.org/10.1371/journal.pone.0147770>,
  CC BY 4.0. Figure values were measured from its published images.
- Carter and McCullough (2013), BMC Psychology 1: 22,
  <https://doi.org/10.1186/2050-7283-1-22>, CC BY 2.0.
- Carter and McCullough (2014), Frontiers in Psychology 5: 823,
  <https://doi.org/10.3389/fpsyg.2014.00823>, CC BY 3.0.
- Xu, Demos, Leahey and others (2014), PLOS ONE 9(10): e109950,
  <https://doi.org/10.1371/journal.pone.0109950>, CC BY 4.0.
- Dang (2018), Psychological Research 82: 645–651,
  <https://doi.org/10.1007/s00426-017-0862-x>, CC BY 4.0.
- Vadillo, Gold and Osman (2018), Royal Society Open Science 5: 180390,
  <https://doi.org/10.1098/rsos.180390>, CC BY 4.0.
- Boat, Hunte, Welsh and others (2020), Frontiers in Neuroscience 14: 571312,
  <https://doi.org/10.3389/fnins.2020.571312>, CC BY 4.0.
- Vohs, Schmeichel, Lohmann and others (2021), Psychological Science 32(10):
  1566–1581, <https://doi.org/10.1177/0956797621989733>. Free to read but not
  openly licensed, so only numbers and short quotes are kept.

The dataset example describes files built by linkfinder from Wikimedia pageview
counts (CC0), FEMA's OpenFEMA flood insurance claims and NOAA's GHCN-Daily
records (both US government works, public domain).
