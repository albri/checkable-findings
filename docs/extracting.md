# Adding a source

How to turn a paper (or any other published source) into records, whether a
person or a model does it. `extracted/lurquin2016.yaml` is the worked example
to copy, and the schemas in `schema/` are the exact rules.
[standards.md](standards.md) says which standard each field follows.

## 1. Check the licence first

Read the licence in the article's XML or on the publisher's page, and write it
down exactly as stated (for example "CC BY 4.0").

- **Openly licensed (any CC BY version):** quote what you need to show where
  each number came from.
- **Anything else:** keep only the numbers and short quotes, under 25 words
  each and only as many as needed. Never store the text.

The source itself is never stored in the repository, only a link and a
fingerprint.

## 2. Point to the source

Write `sources/<id>/source.yaml`.

- **The id** is the first author's surname and the year, in lower case
  (`xu2014`). Add a letter if two clash (`carter2013b`).
- **The kind**, one of:
  - `paper`, `preprint`, `registration` (a preregistered plan),
    `replication_report`
  - `systematic_review` (including a meta-analysis)
  - `notice`: a retraction, correction or expression of concern, with
    `notice: {type, about}` naming the source it is about
  - `regulator_review`, `comment` (a peer review or a post-publication
    comment), `reference_work` (a textbook or encyclopedia entry), `news`,
    `policy_document`
  - `dataset`, described in [datasets.md](datasets.md)

  Papers, preprints, systematic reviews and notices need a DOI, or, when the
  version you read has none (a working paper, a report, an old journal
  article), another identifier under `ids`. Never borrow the DOI of another
  version, such as the later journal article: the fingerprint and the quotes
  belong to the version you read.
- **Other identifiers, when you have them:** `ids: {openalex, pmid, pmcid,
  arxiv, ssrn, handle, isbn, jstor}`; a working paper as `working_paper:
  {series, number, doi, url}`; anything else as `other: [{scheme, value}]`. An
  author as `{name, orcid}`; `institutions: [{name, ror}]`.
- **The file to point to**, best first:
  - the full text as JATS XML: PLOS's `...&type=manuscript` link, Frontiers'
    `/xml/nlm` link, or Europe PMC's
    `https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML`
  - failing that, the article's web page (`.html`)
  - failing that, the PDF. It is turned into text with pdftotext (from
    poppler). PDF text layers often drop "=", "<", "η" and minus signs, so read
    every test value off the page image, and quote the words around symbols.
- **The fingerprint.** Download the file with the User-Agent
  `checkable-findings/0.1 (+https://github.com/albri/checkable-findings)`, take its sha256,
  and write that and today's date into the file entry. Some pages differ on
  every download (a session token, a tracking id) though their text doesn't. For those, add `fingerprint: text`
  and take the sha256 of the converted text instead. Then run:

  ```bash
  uv run checkable fetch <id>
  ```

  It downloads the file again, confirms the fingerprint, and writes
  `.cache/sources/<id>/text.txt`. Quotes are checked against that text.
- **What a script may fetch.** `checkable fetch` reads the site's robots.txt
  first and stops if it says no. A robots.txt it can't read (403, an error, no
  answer) counts as a no; only a missing one (404 or 410) sets no rules. Never
  get around a no or a bot check. Two ways are left:
  - The publisher issued a key for scripts, such as a text-and-data-mining
    key. Record it on the file entry as `credential: {issued_by, what, header,
    env}`: the publisher's permission then stands in for robots.txt. The key
    itself goes only in the environment variable that `env` names, never in a
    file.
  - Fetch it by hand and record `retrieved_by: person`.
- **An archived copy.** If the page has gone or changed, an Internet Archive
  capture will do. Point `url` at the capture with its 14-digit timestamp,
  `https://web.archive.org/web/20210701000000id_/https://...`, never the
  undated `/web/<url>` form, which moves to the newest capture. Add
  `archived: {original_url, captured}`.
- **Who fetched it:** `retrieved_by` is `script` (`checkable fetch`), `agent`
  (a model working for the project) or `person`. The project's own agents may
  fetch items routed to people, under the same rules; record `retrieved_by:
  agent`.

## 3. Write the records

Write `extracted/<id>.yaml`, with `source: <id>`, the same `kind` as in
`source.yaml`, and the year. Every id starts with the source's id: samples
`<id>.s1`, findings `<id>.f1`, conclusions `<id>.c1`, links `<id>.l1`.

**What the source declares about itself** (`declared`, optional, once per
file). Write down what it says, with its words, and judge nothing:
- `funding`: `funded` (with `funders: [{name, ror, grant}]`), `none`, or
  `not_stated`
- `conflicts`: `none_declared`, `declared` (with `detail`), or `not_stated`
- `data` and `code`: whether they can be had, and `where`

**Samples.** One for each group of people measured together.
- Give its `n` and who they were. Use the source's words in `as_written` and a
  shared concept in `concept`.
- Give a `lab` label, so studies from the same lab or project count once.
  Multi-site projects use the project's name (`many-labs-3`).
- When `n` doesn't count people, say what it counts in `unit`, in the
  plural: `fish`, `mice`, `plots`, `trials`, `papers`. For a meta-analysis,
  `n` is the number of studies or effects pooled; say which in `unit`.
- When the treatment went to groups rather than to each one (fish in tanks
  with the CO2 set per tank, pupils in classrooms, fields in plots), give the
  groups as `experimental_unit`, counted across the sample, with a quote of
  its own. The rules judge the sample's size by these, not by `n`.
  ```yaml
  experimental_unit:
    unit: tanks
    n: 4
    receipt: {quote: {exact: "duplicate tanks"}}
  ```
  The experimental unit is the level at which the treatment was set
  independently. When the CO2 is set per sump or header tank and several
  aquaria draw from it, it is the sump, not each aquarium.
- For non-human animals, give the `species` by its scientific name (a list
  if there are several), and always say how they were housed in
  `experimental_unit`. Animals each treated on their own are recorded that
  way too: `{unit: fish, n: 24}`, with the quote that says so. If the source
  doesn't say, leave `experimental_unit` out: the rules then flag "housing
  not reported" and judge the sample as if it were very small.
- When a source analyses two of its samples together, give the pooled analysis
  its own sample with `combines: [<id>, <id>]`. A subgroup or subset gets
  `part_of: <id>`. Never file a pooled finding under one of its parts: the
  check refuses groups that add up to more people than their sample. Findings
  on overlapping samples count once for confidence, and the lineup takes only
  one of them.

**Findings.** Include the ones that bear on a question in `questions/`, and
the ones the source's conclusions rest on.
- **Numbers stay as printed, in quotes:** `".146"`, `"0.22"`, `"<.001"`. Never
  round or tidy them.
- **`estimand`:** the first task (`intervention`), what it was compared with
  (`comparison`), the `outcome` and the `population`. Each gets the source's
  words plus a concept from `vocab/concepts.yaml`.
- **`groups`:** list the intervention group first.
- **`test`:** the statistic, its df and p as printed. Add `design` so the df
  can be checked: `independent`, `paired`, `regression_term` and so on.
- **`estimate`:** the measure, the value as printed, and the interval if one
  is printed.
  - `direction` says whether the intervention group scored higher or lower on
    the outcome *as the number runs*. More seconds persisting is higher. More
    errors is also higher, even though it is worse.
  - If the source prints no effect size but gives what's needed (t and group
    sizes, say), work it out and say how in `worked_out`.
- **`design`:** how the finding was produced.
  - `kind`: `randomised_experiment`, `quasi_experiment`, `observational`,
    `meta_analysis`, `case_report`, or for data `panel_link` and
    `panel_forecast`.
  - `preregistered`: `true` only when this analysis was in a registration made
    before the data. Otherwise `false`, or `"unclear"` when the source doesn't
    say. Don't guess `false` from silence.
  - `deviations`: anything the source says it did differently from its
    registration.
  - `analyses_tried`: how many comparisons were looked at before this one was
    reported, when the source says.
  - `risk_of_bias`: only when someone has judged it, domain by domain, with the
    tool (`rob2` for randomised studies, `robins-i` otherwise), who judged it
    (`by`), and for each domain a judgement, a reason and the source's words.
- **`where`:** a list of every place the finding is reported, each with its
  form:
  - `{form: text, section: Results}`
  - `{form: table, table: 1, cell: "Q3, depletion"}`
  - `{form: figure, figure: 4}`, with the bars read off the chart (below)
  - `{form: data, file: ...}` or `{form: supplement, file: ...}`
- **`authors_caveat`:** any doubt the authors raise about the finding
  themselves.
- **`receipt.quote.exact`:** the exact words the numbers come from, copied
  from `text.txt`. Symbols the conversion can mangle, such as η, ± and
  subscripts, are best left out of quotes; quote the words around them.

**Bars read off a chart.** When a figure shows a finding's numbers, add them to
its `where` entry so the checker can compare the picture with the text:
- `chart`: what the axes show, what the error bars are (`standard_error`,
  `standard_deviation`, `ci95`, `unlabelled` or `none`), how the bars were measured,
  and the caption as a receipt. When one figure shows several findings, write
  the chart once with a YAML anchor (`chart: &<id>-figure-4`) and refer to it
  from the others (`chart: *<id>-figure-4`).
- `rows`: one per bar, with `x`, `series` if there is one, the `group` it
  shows, the `mean` measured, and `error_half` (the length of the error bar
  above the mean).

**Conclusions.** The source's main conclusions, one to three of them, each a
plain sentence in `says`.
- Set `hedged` if the source words it as a suggestion, and give its `scope` in
  concepts.
- Set `denies: true` if it says something is not so: "did not", "no effect",
  "does not reliably", "ruled out". A conclusion that answers a question with
  `no_reliable_effect` counts as a denial without it.
- What it rests on is written as links, below.
- If it gives a general answer to a question in `questions/`, say so:
  `answers: {question: depletion-performance, stance: effect}`, or
  `stance: no_reliable_effect` for "may not be real", "not reliable" or "may be
  zero". Only for a general answer, not one about the source's own studies, and
  not for claims about something else (that published studies overstate an
  effect, say). Under the rules, the pooled findings that answer the question
  support or contradict it.

**Links.** Each link is a sentence: `<from> <role> <to>`.
- **What a conclusion rests on**, as its own authors say:
  - `<finding> supports <conclusion>`, or `<conclusion> supports <conclusion>`
  - `<conclusion> assumes <X>`, `extends <X>` or `applies <X>`: it leans on an
    idea or method
  - Only links in the conclusion's own file count as its premises.
- **Other sources.** If the source is already in the corpus, point at one of
  its findings or conclusions. If not, use the bare source id
  (`from: carter2015`) and add the reference, exactly as printed, under
  `references`.
- **Independent support.** Links to one conclusion form one route unless you
  give each a `route` name. Give separate routes only to lines of support that
  don't share a sample, lab or dataset.
- **Going against something:** `<finding> contradicts <finding or
  conclusion>`.
- **A replication:** `<finding> replicates <finding>`, with `verdict: held`,
  `did_not_hold` or `mixed`, as the replication's authors judge it.
- **A notice:** `<notice> retracts <source or finding>`, `corrects` or
  `raises_concern`.
- **Cited in passing:** `mentions`.
- **`receipt.quote.exact`:** the words that make the link, when the source
  states it.
- **`as_coded`:** when a meta-analysis lists the effect it entered for a study
  that is already in the corpus, record that number, its measure and what a
  positive value means in the meta-analysis's coding. The check compares it
  with the study's own record, so a study copied in with the wrong sign or size
  shows up.

## 4. Check it

```bash
uv run checkable check --all
```

- **Your files should cause no problems**, and every quote should be found.
- **Read every check result.** A "doesn't add up" is something about the
  source, but first make sure it isn't a slip in the records.
- **Concepts:** use the ones in `vocab/`. If none fits, propose a new one with
  a reason, and relate it to an existing one (`broadMatch` when the existing
  one is broader). Don't change existing concepts or relations without saying
  why.

## 5. Have a person review it

```bash
uv run checkable review <id> --by <initials>
```

## Records in the first format

Records written before the four-object format (with `study:`, `results:`,
`claims:`, `figures:` and `dependencies:`) are refused with a pointer to:

```bash
uv run checkable upgrade
```

It rewrites them in place, keeping comments, and changes no check or number.
