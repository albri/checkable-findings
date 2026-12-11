# Data this needs, and what each piece would show

The essay makes claims. This page lists, for each claim, the data that would
back it or sink it, where that data is, and what has been collected. It also
says what to collect first.

"Checked" means the source was looked at on 10 December 2026 and says what's
written here. "To confirm" means it's listed from memory and should be checked
when it's collected.

## The claims and their data

### 1. A finding sounds surer each time it's repeated

The essay cites two measurements of this, none of them its own: how often a
citation misstates its source (Jergas and Baethge, 2015) and how press
releases go beyond their papers (Sumner et al., 2014). It names one that points
the other way: journalists tend to tone certainty down (Pei and Jurgens,
2021). Two more were found and read to the abstract, and aren't cited in the
essay: how misstatements carry through later papers (Chen et al., 2025) and
how hedging falls as citations build up (Small et al., 2019). None measures
the exact thing in the essay's picture: whether the citing sentence is surer
than the sentence it cites.

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| Citing sentences next to the sentences they cite, along chains of papers | How often the citing sentence is surer than its source | PubMed Central's open-access subset has full text with in-text citations. Hsiao and Schneider (2021) pulled 48,134 citation contexts from it, and Chen et al. (2025) paired about 13 million citing sentences with the claims they cite (checked) | Not started |
| Whether citing sentences get more cautious after a failure | The same question for failed findings | Guo and Li (2026), a preprint: 15,467 citing sentences for 110 findings from three replication projects; certainty was the same whether the finding later failed or held (checked; not peer reviewed, so not cited in the essay) | To read |

### 2. When a finding fails, what's built on it doesn't find out

Cited in the essay: Hsiao and Schneider (2021) on retractions, Serra-Garcia
and Gneezy (2021) on which findings get cited more, and Clark et al. (2023) as
the evidence that some correction does happen. Found and not cited: von Hippel
(2022) on psychology, which shares Serra-Garcia and Gneezy's 2015 replication
project, and Ankel-Peters et al. (2025) on economics.

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| Citations to retracted papers, before and after | How rarely a later paper notices | Hsiao and Schneider (2021): of 13,252 citation contexts written after a retraction, 722 (5.4%) acknowledged it (checked) | Cited |
| Citations after negative replications in economics | The same outside psychology | Coupé and Reed (2022), a working paper: 204 replicated studies and matched controls; no sign of a citation penalty (checked; not peer reviewed, so not cited in the essay) | To read |
| Every retraction, with dates and reasons | Which sources in the corpus have a notice against them | The Retraction Watch database. Crossref has published it openly since September 2023, as a CSV and through its API (checked). `docs/standards.md` already plans a lookup command | Not built |
| Who cites whom | The downstream of any finding | OpenAlex. The data is free, and since February 2026 the API needs a free key with a daily allowance (checked) | Not started |

### 3. A record can be checked, and extraction is accurate

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| Quotes and recomputed statistics | That records match their sources | This repo: 165 quotes found word for word, 118 checks passed, 6 mismatches | Done for eight papers |
| A person's review of a sample | The extraction error rate | `validation/corpus/review.csv`: 18 cases | Before the freeze |
| Effect sizes already coded by hand | An error rate without rereading papers | FReD's own coding of each original (already compared in `validation/corpus/cases.csv`). The Cooperation Databank: 13,959 effects from 2,636 studies (checked; licence to confirm) | Partly done |

### 4. A record's confidence predicts replication (test 1)

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| The 150 sampled findings | Whether the rules' scores rank findings better than chance, sample size or p-value | FReD 2026.11.2, drawn 10 December 2026. 63 readable so far | Freeze once the rules are settled |
| The 66 papers not yet found | A bigger, less lopsided sample | `validation/not-found.csv` | Open for anyone to find |
| The 717 eligible findings not drawn | A locked test set and a training set for fitted rules | Same FReD release (867 eligible, 150 drawn) | Lock a test draw before fitting anything |
| A model built on sample size and effect size | A baseline to beat | Altmejd et al. (2019): 70% correct in cross-validation, 71% out of sample; data and code on OSF (checked) | Not collected |
| Forecasts by researchers | A second baseline | Gordon et al. (2021): prediction markets called 73% of 103 replications; the data is in an R package (checked; package name to confirm) | Not collected |

### 5. A failure matters in proportion to what it was holding up (test 2)

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| Retracted trials and the meta-analyses that pooled them | Whether records can pick out which pooled results change | Xu et al. (2025): 1,330 retracted trials, 847 reviews, 3,902 meta-analyses re-run. Direction or significance changed in 20.6%. Core data on OSF, full data from the first author on request (checked; what the core files contain is to confirm) | Not started |
| The reviews and trials themselves | Records to run the rules on | PubMed Central where open | Not started |
| Retraction notices | The link from notice to trial | Retraction Watch, as above | Not built |

### 6. The luck in a set of findings can be estimated (test 3)

These are the literatures where the real denominator is known, so an estimate
made from published results alone can be marked.

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| Every experiment run under one funding scheme | What happens to null results | Franco, Malhotra and Simonovits (2014): 221 studies. Strong results were 40 percentage points more likely to be published than null ones (checked) | Not collected |
| Follow-ups of approved or registered studies | How much is never published | Schmucker et al. (2014): 39 follow-up projects; about half of studies published; significant results more likely to be (checked) | Not collected |
| Antidepressant trials as the regulator saw them | Published results against the full set | Turner et al. (2008): 74 trials of 12 drugs. Of 38 the regulator judged positive, 37 were published. Of 36 it judged negative or questionable, 22 weren't published and 11 were published as positive (checked). A regulator's review is already a kind of source in the schema | Not started |
| Registered Reports against ordinary papers | The gap when publication doesn't depend on the result | Scheel et al. (2021): 71 Registered Reports and 152 ordinary papers; 44% against 96% positive. Dataset published by the authors (checked) | Not collected |
| Candidate gene-by-environment studies | First reports against attempts to repeat them | Duncan and Keller (2011): 103 studies, 96% against 27% significant, free to read. Border et al. (2019) is the large later test (checked) | Not started |
| The p-values of the 150 sampled originals | A first look, reading no outcome | `scripts/survivorship_check.py` | Done |

### 7. Which findings measure the same thing can be scored

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| A systematic review's included and excluded studies | Whether the concept mappings group studies the way reviewers did | Any review that lists both. Start with the reviews behind tests 2 and 3 | Not started |

### 8. A model does better with records than with prose

| Data | What it would show | Where | Status |
| --- | --- | --- | --- |
| The same findings in two forms, with a model's prediction for each | Whether structure helps a model judge a finding | The test-1 findings: the paper's own words, and the record. Outcomes from FReD | After the frozen test, so no outcome is read early |

Background already found: Thelwall et al. (2025) and Labenbacher et al. (2026)
on retractions, and Ashokkumar et al. (2026), which cuts the other way. Two
more on retractions were found and not used, because they were read only
through a news report or are preprints: a study of 21 chatbots (Metze et al.,
2025) and one of three open models (Thelwall, 2026).

How many researchers meet papers through AI is known only from surveys. The
essay cites two: Chugunova et al. (2026) and Springer Nature (2025). A larger
publisher survey, run in March 2026 with 10,480 responses, reports that
nearly half use AI often for gathering information and editing. It was seen
only as a press release, so it isn't cited.

### 9. One shape helps find what nobody has connected

Not planned yet. Swanson's cases (1986 onwards) are known connections that
could be hidden and looked for.

## Questions that come with a full list of papers and a later verdict

A systematic review's list of included studies is a full set of papers on one
question, made by someone else. Where a large, preregistered test came later,
the records as they stood before it can be asked what they'd have predicted
(`--as-of`).

| Question | The list | The later test | Status |
| --- | --- | --- | --- |
| Ego depletion | Hagger et al. (2010); Dang (2018) | Hagger et al. (2016), 23 labs; Vohs et al. (2021), 36 labs | Eight papers in |
| A gene, stress and depression | Risch et al. (2009); Karg et al. (2011) | Border et al. (2019) | Checked; not started |
| Facial feedback | Coles, Larsen and Lench (2019) | Wagenmakers et al. (2016); Coles et al. (2022) | To confirm |
| Stereotype threat in girls' maths | Flore and Wicherts (2015) | Flore, Mulder and Wicherts (2018) | To confirm |
| Growth mindset | Sisk et al. (2018) | Yeager et al. (2019) | To confirm |
| Verbal overshadowing, which held up | Meissner and Brigham (2001) | Alogna et al. (2014) | To confirm |

At least one in the list should be a finding that held. A set made only of
failures teaches the rules that everything fails.

## What to collect first

1. **Finish the replication test.** Nothing new to collect. Settle the rules,
   freeze them, then run it. Pull request 1 added the two comparison rankings.
2. **Lock a test draw from the 717.** Before any rule is fitted, draw a test
   set from the eligible findings that weren't sampled, record its fingerprint,
   and don't open its outcomes. Then draw a training set from what's left.
   Sample size, effect size and year are in FReD already; design and
   preregistration need the paper.
3. **Download the retracted-trials data.** See what the core files hold. Pick
   about twenty affected meta-analyses whose review and trials are free to
   read, and record review, trials and notice for each. That's a pilot of
   test 2.
4. **Enter the 74 antidepressant trials.** Each as a regulator's review, plus
   the publication where there is one. That's the first known denominator.
5. **Start a roster for each question.** See below.
6. **Run the prose-against-records experiment** once the frozen test has
   reported.

None of steps 2 to 5 reads an outcome from the frozen sample.

## A roster for each question

One file per question, `questions/<question>.roster.csv`, with the same habits
as `validation/collection.csv`:

| Column | Meaning |
| --- | --- |
| `doi`, `citation`, `year` | The paper |
| `listed_by` | The review that lists it |
| `listed_as` | `included` or `excluded` |
| `review_effect` | The effect size the review coded for it, where published |
| `status` | `found`, `not found` or `extracted` |
| `licence`, `url`, `collected_by` | As in `collection.csv` |
| `source` | Its id under `sources/` once extracted |

Each question then reports one line: how many of the included papers are
extracted. A pooled number that rests on a quarter of its literature should
say so.

Sources are in [references.md](references.md).
