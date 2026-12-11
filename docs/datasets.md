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
uv run checkable --root examples/county-floods check --all
```

```bash
uv run checkable --root examples/county-floods why linkfinder-r2-us-county.c1
```

The check redoes the link's arithmetic. It confirms:

- p from t (on 39 degrees of freedom)
- 39 degrees of freedom for 40 places
- the placebo, halves and false-find checks
- that each file the run read is the file its source describes

It adds one note: the interval was worked out afterwards, not reported by the
run.

**Confidence comes out at 0.30 under the rules.** It starts at 0.60, because
this is observational data. Then:

- −0.20 because 40 places is a small sample
- −0.10 because the analysis wasn't fixed in advance

The checks it passed cost nothing. The control is shown but doesn't change the
number. All of this is in [`examples/county-floods/judged/`](../examples/county-floods/judged/).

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
uv run checkable --root /path/to/export check --all
```

## Fields only data needs

- **A check that couldn't run.** A placebo or halves check with too few
  periods is written `{computed: false, why: ...}`. It is flagged and costs
  0.10, half the cost of failing it.
- **Warning flags.** `panel.flags` is a list of `{kind, side, note}`, where
  `kind` is `share_of_whole`, `smoothed`, `not_measured`, `same_ruler`,
  `made_from_other_side` or `order_unclear`. All are shown beside the number.
  Only `made_from_other_side` costs anything (0.30): a side built from the
  other side's source may have the link built in. A side whose dataset says
  `made: modelled` or `calculated` is flagged from the source alone.
- **What the test tests.** `test.of`, for example "the held-out places' own
  correlations (Fisher z, one-sample t), not the pooled r". It is printed with
  the p check.
- **Forecasts.** `design.kind: panel_forecast`, with `estimate.measure:
  forecast_gain` (the typical share of error removed) and a `panel.forecast`
  block. Not beating the baseline in most places, reliably, costs 0.20.
- **Where a file came from.** `files[].built_from` lists the raw downloads
  behind it, each with its own fingerprint. `series[].as_published` and
  `series[].publisher_code` keep the publisher's own labels.
- **Data that grows.** `files[].versions` keeps earlier fingerprints with their
  dates, so a run that read an earlier version is reported as that, not as a
  wrong file.
- **Several links from one file.** Routes to the same conclusion that share a
  dataset count once, at the strongest.
- **A tool's own vocabulary.** Its concepts take a prefix (`lf-deaths`) and
  live in their own file. Saying `lf-deaths` means the same as a paper's
  `deaths` is a mapping with a reason, in `vocab/mappings.yaml`.
- **Places.** `place_scheme` is any short lower-case name from the registry
  below. A new scheme, or `other`, needs `place_scheme_detail` on the dataset.
  Codes from mixed years use the scheme without a year (`uk-lad`) and say so in
  the detail. If X and Y are coded differently, the check notes it.

## Place scheme registry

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

- **Should 40 places count like 40 people?** The rules say yes: the test is
  across places, so places are the sample. But each place adds about 30
  months of data, and the placebo and halves checks already guard against
  some of what a small sample risks.
- **Should a passed control add confidence, or only a failed one remove it?**
  The rules do neither. They show the control and flag a link that loses
  more than half its strength.
