# Standards used

This proof of concept invents as little as it can. Where
an existing standard already names something, the records use that standard's
idea, and often its words. This page lists each standard, the fields that
follow it, and what isn't done yet.

The records stay in YAML, which is easy for a person to read and correct. The
standards come in at three points: the field names, the export
(`checkable export`), and the identifiers that tie a record to the wider
world.

## The four objects

Everything is one of four things:

- **Source:** something published. A paper, preprint, registration,
  replication report, systematic review or meta-analysis, notice (retraction,
  correction or expression of concern), regulator review, peer review or
  comment, textbook or encyclopedia entry, news story or policy document, or a
  dataset. `sources/<id>/source.yaml`.
- **Finding:** something measured. What, on whom, where and when, how, and how
  precisely. Every finding says where in its source it came from and in what
  form: text, table, figure, data file or supplement.
- **Conclusion:** something a source asserts, with what it is about (its
  scope).
- **Link:** how one item bears on another, read as a sentence: "finding X
  *supports* conclusion C", "conclusion C *assumes* conclusion D", "finding R
  *replicates* finding O". The roles are supports, contradicts, assumes,
  extends, applies, replicates, retracts, corrects, raises_concern and
  mentions.

Findings, conclusions and links live in `extracted/<source>.yaml`. Their ids
start with their source's id: `lurquin2016.f1`, `.c1`, `.l1`, and `.s1` for a
sample.

## PICO: what a finding estimates

PICO is how medicine states a question: population, intervention, comparison,
outcome.

| PICO | Field |
| --- | --- |
| Population | finding `estimand.population`, and its sample's `population` |
| Intervention (or exposure) | `estimand.intervention`; `estimand.exposure` for a link found in data |
| Comparison | `estimand.comparison` |
| Outcome | `estimand.outcome` |

Each part keeps the source's own words (`as_written`) beside a shared concept
(`concept`). A conclusion's `scope` uses the same four parts, as concepts, so
the checker can say when a conclusion reaches beyond what its evidence
measured. A question in `questions/` fixes a PICO, and `checkable lineup`
pools the findings that match it.

## SKOS: shared concepts and how they relate

SKOS is the W3C standard for vocabularies. Concepts live in `vocab/`, each with
an id, a label and, once checked, a Wikidata id (exported as
`skos:exactMatch`).

Mappings between concepts use SKOS's four relations:

| Relation | Meaning |
| --- | --- |
| `exactMatch` | the same idea |
| `closeMatch` | close enough to use in place of each other here |
| `broadMatch` | the object is the broader idea: `persistence broadMatch self-control-performance` |
| `narrowMatch` | the object is the narrower idea |

SKOS has no confidence. Here each mapping also carries a confidence and a
reason (`receipt`), because "is a handgrip task a measure of self-control?" is
a judgement that should be visible and arguable. A finding lines up with a
question when its concepts are the same as, or narrower than, the question's.

## W3C Web Annotation: where the words came from

Every finding, conclusion, sample and quoted link carries a receipt. A
sample's `experimental_unit` can carry one of its own, so the words for its n
and the words for how it was housed are both kept. Each quote follows the Web
Annotation **TextQuoteSelector**:

| Web Annotation | Field |
| --- | --- |
| `exact` | `receipt.quote.exact` |
| `prefix`, `suffix` | `receipt.quote.prefix`, `receipt.quote.suffix` (optional, to pin down a quote that appears twice) |

`checkable check` looks for every quote in the source's text, word for word.
The `where` list (section, table and cell, figure, file) is a readable
pointer, not a selector: it says where a person should look.

## W3C PROV: who made each record, and from what

| PROV | Field |
| --- | --- |
| `prov:wasDerivedFrom` | the source a record came from |
| `prov:wasAttributedTo` | `receipt.by`, or the file's `extracted.by` (a person's initials or a model's name) |
| `prov:generatedAtTime` | `receipt.date`, or `extracted.date` |
| `prov:Activity` | a run receipt (`receipt.run`): the command that produced a finding from data |
| `prov:used` | the run's `data`: each dataset with the sha256 of the file read |

Whether a person has checked a record (`checked_by_person`) has no PROV term;
it is exported as `cf:checkedByPerson`.

## DCAT and schema.org Dataset: datasets

A dataset source (`kind: dataset` in `sources/<id>/source.yaml`) describes a
data file without storing it.

| DCAT / schema.org | Field |
| --- | --- |
| `dct:title` / `name` | `title` |
| `dct:publisher` / `publisher` | `publisher` |
| `dct:license` / `license` | `licence` |
| `dcat:Distribution` with `dcat:downloadURL` and `spdx:checksum` | each entry in `files`, with `url` and `sha256` |
| `dct:temporal` / `temporalCoverage` | `periods` |
| `dct:spatial` / `spatialCoverage` | `places` and `place_scheme` |
| `dct:accrualPeriodicity` | `frequency` |
| `prov:wasDerivedFrom` / `isBasedOn` | `made_from`, and a file's `built_from` |

The export doesn't write dataset records yet; the mapping is here so it can.
[datasets.md](datasets.md) explains the dataset fields.

## GRADE: how much to trust a finding

GRADE is how medicine rates a body of evidence. It starts from the study design
and moves down for five reasons. Every step the rules take is filed under one
of those five, and `REPORT.md` and `confidence.yaml` show them that way:

| GRADE reason | Steps filed under it |
| --- | --- |
| Risk of bias | not preregistered; a p-value that doesn't recompute and changes the conclusion; risk-of-bias judgements; for a link found in data, a failed placebo or a tool warning |
| Inconsistency | for a link found in data, pointing different ways in the early and late halves; for a question's pooled findings, I² above 50% |
| Indirectness | a route whose evidence is known to be narrower than its conclusion (where the vocabulary can't tell, a flag) |
| Imprecision | too few people, animals, groups or places, or too wide an interval; animals whose housing isn't reported |
| Publication bias | for a question's pooled findings, papers chosen by hand rather than by a systematic search |

A retraction is its own step: it sets a finding to the floor.

Where this differs from GRADE: the starting points are numbers, not four
levels, and a randomised experiment starts at 0.80 rather than "high". GRADE's
reasons to move up (a large effect, a dose-response pattern) aren't used yet.

**Every score says what it doesn't cover.** A finding's "Not known" list names
what nobody has recorded: risk of bias not assessed, a domain with no
information, preregistration not stated, funding or conflicts not stated,
analyses tried not known, publication bias not assessed. A conclusion's list
names the premises not read yet. A high number with a long "Not known" list is
weaker than it looks, and the report puts the two side by side.

## RoB 2 and ROBINS-I: risk of bias

Cochrane's tools for judging bias in a single study, domain by domain. They go
in a finding's `design.risk_of_bias`:

```yaml
design:
  kind: randomised_experiment
  preregistered: true
  risk_of_bias:
    tool: rob2            # rob2 for randomised studies, robins-i otherwise
    by: AB
    domains:
      missing_data: {judgement: low, why: "All 200 completed.", quote: "..."}
```

| Domain (field name) | RoB 2 | ROBINS-I |
| --- | :---: | :---: |
| Confounding (`confounding`) | | ✓ |
| Selection of participants (`selection`) | | ✓ |
| Classification of interventions (`classification`) | | ✓ |
| Randomisation (`randomisation`) | ✓ | |
| Deviations from intended interventions (`deviations`) | ✓ | ✓ |
| Missing outcome data (`missing_data`) | ✓ | ✓ |
| Measurement of the outcome (`measurement`) | ✓ | ✓ |
| Selection of the reported result (`reported_result`) | ✓ | ✓ |

Judgements are RoB 2's `low`, `some_concerns` and `high`, and ROBINS-I's
`low`, `moderate`, `serious` and `critical`, plus `no_information` for either.
Each can carry a reason and the source's words. Under the rules the worst domain
costs one step (`high` or `serious` 0.10, `critical` 0.20). "Selection of the
reported result" is skipped when the finding already lost 0.10 for not being
preregistered, so the same worry isn't counted twice. No record has these
judgements yet.

The rest of the `design` block records what the GRADE and RoB questions ask
about: `preregistered` (true, false or "unclear"), `deviations` from the
registered plan, and `analyses_tried` (how many comparisons were looked at
before this one was reported).

## CONSORT, PRISMA and ARRIVE: reporting checklists

CONSORT (for trials), PRISMA (for systematic reviews) and ARRIVE 2.0 (for
animal research) list what a report should say. They aren't run as checklists yet. The items that matter most for
trust are fields, and a missing one shows up in the "Not known" list:

| Checklist item | Field |
| --- | --- |
| Trial or review registration | source `preregistration`; finding `design.preregistered` and `deviations` |
| Sample size | the sample's `n`, and `experimental_unit` when the treatment went to groups (ARRIVE 2.0's experimental unit; the clusters of CONSORT's extension for cluster trials) |
| Species, and how the animals were housed (ARRIVE 2.0) | the sample's `species`; its `experimental_unit`, with a quote of its own, says whether the animals were treated one by one or in shared tanks, pens or cages |
| Randomisation, blinding, missing data | `design.risk_of_bias` domains |
| Funding | source-level `declared.funding`: funded, none or not stated, with funders (and their ROR ids) and grants |
| Competing interests | `declared.conflicts`: none declared, declared or not stated |
| Data and code availability | `declared.data` and `declared.code`, with where to find them |
| Risk of bias in included studies (PRISMA) | the included studies' own records, joined by links with `as_coded` |

Funding and conflicts of interest are recorded as facts, with the source's
words. The rules don't count them (`declared: {}` in the rule file). Whether
they should, and by how much, is for a test against outcomes to say, not to
assume.

## Nanopublications: the export

A nanopublication is the smallest unit of a scientific statement that can be
published and cited on its own: one assertion, with where it came from and who
recorded it, in separate named graphs.

```bash
uv run checkable export                 # writes export/nanopubs/<id>.jsonld
```

Each finding and each conclusion becomes one JSON-LD file:

| Graph | What's in it |
| --- | --- |
| Head | ties the other three together |
| Assertion | the finding (its PICO, sample size, design, estimate and test, as printed) or the conclusion (its words, scope and what it rests on) |
| Provenance | PROV: the source, who recorded it and how; the Web Annotation quote |
| Publication info | when the record was made, by whom, and its licence (CC BY 4.0) |

Addresses use `https://checkable-findings.invalid/` until the project has a
real one, so they are stable names but don't resolve. The files aren't signed
(no trusty URIs) or published to the nanopublication network yet.

## Identifiers: DOI, OpenAlex, Crossref, ORCID and ROR

| Identifier | Field |
| --- | --- |
| DOI | source `doi`; required for papers, preprints, systematic reviews and notices. The export names a source by `https://doi.org/<doi>` when it has one. |
| OpenAlex, PubMed, PubMed Central, arXiv | source `ids.openalex`, `ids.pmid`, `ids.pmcid`, `ids.arxiv` |
| ORCID | an author may be written `{name, orcid}` instead of a plain name |
| ROR | source `institutions: [{name, ror}]`, and funders in `declared.funding` |

Crossref and OpenAlex are where these come from. Looking them up isn't
automatic yet; a person or model fills them in from the publisher's page.

## Retraction Watch: retractions and corrections

A retraction, correction or expression of concern is a source of its own,
`kind: notice`, with `notice: {type, about}`. It needs a DOI. Its effect comes
through a link from the notice: `retracts`, `corrects` or `raises_concern`.
Under the rules, a retraction sets every finding of the retracted source (or the
one finding it names) to 0.02, and everything resting on them is recomputed.
Corrections and expressions of concern are recorded but move nothing yet.

Crossref publishes the Retraction Watch database openly. The plan is a command
that looks up every DOI in the corpus there and proposes notice sources for a
person to confirm. It isn't built yet.
