# Adding a paper

How to turn a paper into records, whether a person or a model does it.
`extracted/lurquin2016.yaml` is the worked example to copy, and the schemas in
`schema/` are the exact rules.

## 1. Check the licence first

Read the licence in the article's XML or on the publisher's page, and write it
down exactly as stated (for example "CC BY 4.0").

- **Openly licensed (any CC BY version):** quote what you need to show where
  each number came from.
- **Anything else:** keep only the numbers and short quotes, under 25 words
  each and only as many as needed. Never store the text.

The paper itself is never stored in the repository, only a link and a
fingerprint.

## 2. Point to the source

Write `sources/<id>/source.yaml`.

- **The id** is the first author's surname and the year, in lower case
  (`xu2014`). Add a letter if two clash (`carter2013b`).
- **The file to point to**, best first:
  - the full text as JATS XML: PLOS's `...&type=manuscript` link, Frontiers'
    `/xml/nlm` link, or Europe PMC's
    `https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML`
  - failing that, the article's web page (`.html`)
- **The fingerprint.** Download the file with the User-Agent
  `groundwork-research/0.1`, take its sha256, and write that and today's date
  into the file entry. Then run:

  ```bash
  uv run groundwork fetch <id>
  ```

  It downloads the file again, confirms the fingerprint, and writes
  `.cache/sources/<id>/text.txt`. Quotes are checked against that text.

## 3. Write the records

Write `extracted/<id>.yaml`, with `study: <id>`, `kind: paper` and the year.

**Samples.** One for each group of people measured together.
- Give its `n` and who they were. Use the paper's words in `as_written` and a
  shared concept in `concept`.
- Give a `lab` label, so studies from the same lab or project count once.
  Multi-site projects use the project's name (`many-labs-3`).
- For a meta-analysis, `n` is the number of effects pooled.

**Results.** Include the ones that bear on a question in `questions/`, and the
ones the paper's claims rest on.
- **Numbers stay as printed, in quotes:** `".146"`, `"0.22"`, `"<.001"`. Never
  round or tidy them.
- **`estimand`:** the first task (`intervention`), what it was compared with,
  the outcome and the population. Each gets the paper's words plus a concept
  from `vocab/concepts.yaml`.
- **`groups`:** list the intervention group first.
- **`test`:** the statistic, its df and p as printed. Add `design` so the df
  can be checked: `independent`, `paired`, `regression_term` and so on.
- **`estimate`:** the measure, the value as printed, and the interval if one
  is printed.
  - `direction` says whether the intervention group scored higher or lower on
    the outcome *as the number runs*. More seconds persisting is higher. More
    errors is also higher, even though it is worse.
  - If the paper prints no effect size but gives what's needed (t and group
    sizes, say), work it out and say how in `worked_out`.
- **`design` and `preregistered`:** `preregistered: true` only when this
  analysis was in a registration made before the data. Otherwise use `false`,
  or `"unclear"` when the paper doesn't say.
- **`authors_caveat`:** any doubt the authors raise about the result
  themselves.
- **`receipt.quote.exact`:** the exact words the numbers come from, copied
  from `text.txt`. Symbols the conversion can mangle, such as η, ± and
  subscripts, are best left out of quotes; quote the words around them.

**Claims.** The paper's main claims, one or three of them, each a plain
sentence.
- Set `hedged` if the paper words it as a suggestion, and give its `scope` in
  concepts.
- In `rests_on`, list its own results, plus the papers it leans on. If a paper
  is already in the corpus, point at one of its claims or results. If not, use
  `paper: <id>` and add the reference, exactly as printed, under `references`.

**Dependencies.** Links to other studies that aren't premises.
- `contradicts`: a result that goes against another study's result or claim.
- `applies`, `extends`, `assumes`: a borrowed method or idea.
- `mentions`: cited in passing.
- **`as_coded`:** when a meta-analysis lists the effect it entered for a study
  that is already in the corpus, record that number, its measure and what a
  positive value means in the meta-analysis's coding. The check compares it
  with the study's own record, so a study copied in with the wrong sign or size
  shows up.

## 4. Check it

```bash
uv run groundwork check --all
```

- **Your files should cause no problems**, and every quote should be found.
- **Read every finding.** A "doesn't add up" is a finding about the paper, but
  first make sure it isn't a slip in the records.
- **Concepts:** use the ones in `vocab/`. If none fits, propose a new one with
  a reason. Don't change existing concepts or links without saying why.

## 5. Have a person review it

```bash
uv run groundwork review <id> --by <initials>
```
