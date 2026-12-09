# Datasets and links found in them

This proof of concept started with papers. This page covers the second kind of
evidence: a **link found in data**, such as the ones linkfinder finds when the
same thing is measured in many places over many months. Writing these in the
same format as a paper's findings means the same checks and the same
confidence rules apply to both. It also means a link found in data and a paper
can one day support, or contradict, the same conclusion.

(A link found in data is a *finding*. It is a different thing from a *link*
record, which says how one item bears on another: `X supports C`.)

There are three pieces:

1. **A dataset source.** A pointer to a data file and its fingerprint, never
   the data itself. One folder per file: `sources/<id>/source.yaml`.
2. **A link found in data, written as a finding.** One file per run:
   `extracted/<run>.yaml`, with `kind: analysis`, holding one finding and one
   conclusion for each link, joined by a link record (`finding supports
   conclusion`).
3. **A run receipt.** A paper's findings point back to the words they came
   from. A link found in data points back to the command that found it and
   the fingerprints of the files it read, so anyone can run it again and tell
   whether the data has changed since.

The rules for each field live in the schemas. The ones that matter here are
`schema/source.schema.json` (the `dataset` part), `schema/finding.schema.json`
(`design.kind: panel_link` and the `panel` block) and
`schema/receipt.schema.json` (the `run` part).

## The worked example

[`examples/county-floods/`](../examples/county-floods/) holds one linkfinder
link in this format.

> In US counties, months when a county's Wikipedia article gets more views than
> usual tend to be months with more flood insurance claims than usual.

- **The data.** Monthly Wikipedia pageviews for 459 county articles, and FEMA
  flood insurance claims for 2,628 counties, from 2015 to 2026. Rain at one
  weather station per county is used as a control.
- **How it was found.** linkfinder split the counties at random into two
  halves. It searched one half for links, then tested each link it found on
  the other 40 counties, which it had never seen.
- **What it found.** On those 40 counties, r = 0.33: a modest link. The 95%
  interval is about 0.20 to 0.44.
- **The checks it passed.**
  - It points the same way in the early and late halves of the period (0.33
    and 0.33).
  - It is more than twice as strong as a placebo with the months shifted
    (0.12), so slow trends don't explain it.
  - It survives the limit on false finds across the 173 candidate links that
    were tested.
- **The control.** Taking rain out leaves r = 0.24. Rain explains part of the
  link, but about 70% of it is still there.

Run it yourself:

```bash
uv run groundwork --root examples/county-floods check --all
```

```bash
uv run groundwork --root examples/county-floods why linkfinder-r2-us-county.c1
```

The check redoes the link's arithmetic. It confirms:

- p from t (on 39 degrees of freedom)
- 39 degrees of freedom for 40 places
- the placebo, halves and false-find checks
- that each file the run read is the file its source describes

It adds one note: the interval was worked out afterwards, not reported by the
run.

**Confidence comes out at 0.30 under rules v0.** It starts at 0.60, because
this is observational data. Then:

- −0.20 because 40 places is a small sample
- −0.10 because the analysis wasn't fixed in advance

The checks it passed cost nothing. The control is shown but doesn't change the
number. All of this is in [`examples/county-floods/judged/`](../examples/county-floods/judged/).

## From a linkfinder receipt to this format

| linkfinder (`receipts/L0002.json`) | this format |
| --- | --- |
| `statement` | the conclusion's `says` |
| `a`, `b` (series, file) | `panel.x`, `panel.y` (`source`, `series`), and one `receipt.run.data` entry each |
| `a.sha256`, `b.sha256` | `receipt.run.data[].series_sha256` (a fingerprint of the series, not the file) |
| `lag` | `panel.lag` |
| `tested_on.r` | `estimate.value`, with `measure: correlation` |
| `tested_on.places` | the sample's `n`, and `panel.held_out.places` |
| `tested_on.place_periods` | `panel.held_out.place_periods` |
| `tested_on.t`, `tested_on.p` | `test`: `kind: t`, `df: [places − 1]`, `design: {kind: places}` |
| `tested_on.share_same_direction` | `panel.checks.share_same_direction` |
| `tested_on.q` | `panel.checks.fdr.q`; `limit` is `--fdr`; `pairs_tried` is the candidates tested on the held-out half, also written as `design.analyses_tried` |
| `found_on` | `panel.held_out.found_on` |
| `checks.r_early`, `checks.r_late` | `panel.checks.halves` |
| `checks.placebo_max` | `panel.checks.placebo.r_max`; `passed` means r is at least twice it |
| `checks.controls`, `checks.r_after_control` | `panel.checks.control` |
| `checks.period_from`, `checks.period_to` | `panel.period` |
| `recipe` (frequency, season, clip) | `panel.frequency`, `panel.transform` |
| `code_sha256` | `receipt.run.code_sha256` |
| the options in `run.json` | `receipt.run.command` |

And from a row of linkfinder's `data/sources.csv` to a dataset source:

| `sources.csv` | `source.yaml` |
| --- | --- |
| `file` | `files[].name`, plus a sha256 of the whole file |
| `source_url` | `files[].url` (the query goes in `files[].note`) |
| `licence` | `licence` |
| `places`, `periods`, `frequency` | `places`, `periods` (`from`, `to`, `count`), `frequency` (`month`, not `monthly`) |
| `made`, `made_from` | `made`, `made_from` |
| `unit` | `series[].unit` |
| `notes` | `files[].note` |
| the series names inside the file | `series[].name`, exactly as written |

Concept ids (`concept:`) are optional in an export. They are added when the
link is mapped onto shared concepts.

## What a linkfinder export should add

Done: linkfinder's export of 9 December fills all five of these (checked on
its 206 findings; forecasts have no interval for r and no candidate count,
which is right for them). The list stays as a record of why each is needed.

The example was written by hand from linkfinder's receipt. A few things could
not be filled in from that receipt alone:

1. **A fingerprint of each whole file it read, including the control.**
   linkfinder fingerprints each series, which is useful because it survives
   changes elsewhere in the file. But it doesn't fingerprint files, and it
   doesn't fingerprint the control at all. The example adds file fingerprints
   taken on 2026-12-09. The files were last changed before the run, so they
   are almost certainly the ones it read, but the receipt can't prove it.
2. **The 95% interval for r.** The run doesn't report one. The example's
   interval is an approximation from r and t (see `interval_method`). linkfinder
   has the 40 per-county correlations and can give a proper one.
3. **The exact command.** It can be rebuilt from `run.json`, but it is safer
   if the run writes it down.
4. **How many candidates the false-find limit covered** (`pairs_tried`). Here
   it is 173, worked out from `bar_p` = 0.05 × 144 / 173.
5. **`design.preregistered: false`**, unless the settings were fixed before any data
   was looked at. There are several round-two runs with different settings
   (loose, strict, with a control), so this one counts as not fixed in advance.

One more thing to know: linkfinder's code has changed since this run. Its
fingerprint no longer matches `code_sha256`, so linkfinder's own `verify`
would report that a rerun uses different code.

## Exporting

An export can live anywhere, laid out like a corpus:

```text
export/
  sources/<dataset id>/source.yaml    one per data file
  extracted/<run id>.yaml             one per run: kind analysis, a finding, conclusion and link record per link
```

To check it against the schemas and redo its arithmetic, run this from this
repository's folder. An export doesn't need its own rules: the repository's
are used.

```bash
uv run groundwork --root /path/to/export check --all
```

## What changed: four objects (9 December 2026, evening)

The record format was reworked around four objects: **sources**, and from each
source its **findings**, **conclusions** and **links**. The checks and the
numbers are unchanged: linkfinder's current export, upgraded, gives the same
997 check results and the same confidence for all 206 findings and
conclusions, apart from the renamed ids.

**The quickest way to update is to run the upgrade on an export, then change
the exporter to write what it produces:**

```bash
uv run groundwork --root /path/to/export upgrade
```

What changes in `extracted/<run>.yaml`:

| Before | Now |
| --- | --- |
| `study: <id>` | `source: <id>` |
| `results:` | `findings:` |
| ids `<run>.r1`, `<run>.r2` | `<run>.f1`, `<run>.f2` (same numbers) |
| `design: panel_link` and `preregistered: false` | one block: `design: {kind: panel_link, preregistered: false}` |
| `panel.checks.fdr.pairs_tried` | also `design.analyses_tried` (the same number) |
| `where` (optional, one place) | `where` (required, a list): `[{form: data}]` for a run's finding |
| `claims:` | `conclusions:`, without `rests_on` |
| a claim's `rests_on: [{result: X.r1, role: supports}]` | a link: `links: [{id: <run>.l1, from: <run>.f1, to: <run>.c1, role: supports}]` |
| `dependencies:` (ids `.d1`) | part of `links:` (ids `.l<n>`, numbered after the supports links) |

What changes in `vocab/`: mapping relations take SKOS names. `same_as` is
`exactMatch`, `narrower_than` is `broadMatch` (the object is the broader idea)
and `broader_than` is `narrowMatch`. `closeMatch` is new. linkfinder's
vocabulary has no mappings, so nothing changes there.

Nothing changes in `sources/<dataset>/source.yaml`, receipts, `panel` or
`test`. Optional new fields an exporter may fill: `declared` (data and code
availability, funding, conflicts), and `design.risk_of_bias`.

**Done (9 December, late evening):** linkfinder's exporter now writes this
shape directly, and its re-export loads with no problems and gives the same
997 check results. The one optional block it doesn't fill yet is `declared`.
Filling it (the data are public downloads; the code isn't published yet) would
shorten each finding's "not known" list.

## What changed after linkfinder's first export (9 December 2026)

linkfinder's list of gaps (`GROUNDWORK_GAPS.md` in its folder) asked for 12
things. All of them are resolved below, so linkfinder can re-export.

| # | Gap | What the format now does |
| --- | --- | --- |
| 1 | Place schemes beyond the fixed list | `place_scheme` is any short lower-case name. Use the registry below; a new scheme, or `other`, needs `place_scheme_detail` on the dataset. |
| 2 | LAD codes from mixed years | Use `uk-lad-2019`, `uk-lad-2023` and so on when the year is known, or `uk-lad` with a `place_scheme_detail` when it is mixed. If X and Y are coded differently from the link's `panel.scheme`, the check notes it. |
| 3 | Placebo or halves that couldn't run | Write `{computed: false, why: ...}`. It is flagged and costs 0.10, half the cost of failing. |
| 4 | linkfinder's warning flags | `panel.flags`: a list of `{kind, side, note}`, where `kind` is `share_of_whole`, `smoothed`, `not_measured`, `same_ruler`, `made_from_other_side` or `order_unclear`. All are shown; `made_from_other_side` costs 0.30 in v0. The checker also flags a side whose dataset says `made: modelled` or `calculated`, from the source alone. |
| 5 | What the t-test tests | `test.of`, for example "the held-out places' own correlations (Fisher z, one-sample t), not the pooled r". It is printed with the p check. |
| 6 | Forecast results | `design.kind: panel_forecast` with `estimate.measure: forecast_gain` (the typical share of error removed) and a `panel.forecast` block: `baseline`, `error`, `scored_on`, `split_after`, `gain_median`, `gain_pooled`, `places_improved`, `places_worse`, `p`, `q`, `fdr_limit`, and `beyond_shared` with the same numbers. `test.kind: wilcoxon`. `panel.checks` is optional for forecasts. Not beating the baseline in most places, reliably, costs 0.20. |
| 7 | Publisher labels | `series[].as_published` and `series[].publisher_code`. |
| 8 | Raw downloads behind a file | `files[].built_from`: a list of `{name, url, sha256, retrieved, note}`. |
| 9 | Data that grows | `files[].versions`: earlier fingerprints with their dates. A run that read one is reported as having read an earlier version, not a wrong file. |
| 10 | A sample across many countries | `sample.place` can be a list of codes, or left out for a panel. |
| 11 | Concepts that clash | Concepts from linkfinder's vocabulary take the prefix `lf-` (`lf-deaths`) and go in their own file, `vocab/linkfinder.yaml`. A concept defined twice is now an error. Saying `lf-deaths` means the same as a paper's `deaths` is a mapping with a reason, in `vocab/mappings.yaml`. |
| 12 | Several links from one file | Decided: routes to the same conclusion that share a dataset count once, at the strongest. This only matters when several links support one conclusion; each link's own conclusion is scored on its own. |

### Place scheme registry

| Scheme | Codes | Example |
| --- | --- | --- |
| `iso3` | ISO 3166-1 alpha-3 countries | `GBR` |
| `us-state` | USPS letters, prefixed | `US-CA` |
| `us-county-fips` | 5-digit county FIPS, prefixed | `US-06037` |
| `us-cbsa` | Census metro and micro areas | `CBSA-31080` |
| `us-zip` | ZIP codes or ZCTAs (say which in the detail) | `10001` |
| `chicago-community-area` | City of Chicago community area numbers | `CCA-08` |
| `uk-lad-2023` (or another year), `uk-lad` | ONS local authority district codes | `E08000003` |
| `uk-region` | ONS region codes | `E12000002` |
| `uk-police-force` | police.uk force ids | `metropolitan` |
| `nhs-ods`, `nhs-icb` | NHS organisation codes, integrated care boards | `QWE` |
| `nuts-2021` (or another year) | Eurostat NUTS regions | `DE21` |
| `es-ine-province` | Spanish INE province codes | `ES-28` |
| `fr-department` | French department codes | `FR-75` |
| `nl-municipality`, `dk-municipality`, `se-municipality`, `fi-municipality` | national municipality codes | `GM0363` |
| `station` | weather or monitoring stations | `station:GHCND:USW00094728` |
| `other` | anything else; explain it in `place_scheme_detail` | |

The examples show the shape of the codes, not a rule; the `place_scheme_detail`
says exactly what a dataset uses.

## Open questions

- **Should 40 places count like 40 people?** Version 0 says yes: the test is
  across places, so places are the sample. But each place adds about 30
  months of data, and the placebo and halves checks already guard against
  some of what a small sample risks.
- **Should a passed control add confidence, or only a failed one remove it?**
  Version 0 does neither. It shows the control and flags a link that loses
  more than half its strength.
