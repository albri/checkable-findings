# Worked example: county pageviews and flood claims

One link that linkfinder found in US county data, written in the same format
as a paper's records. It's laid out like a small corpus:

- `sources/` holds three dataset sources: Wikipedia pageviews, FEMA flood
  claims, and NOAA rain (the control). Each is a pointer and a fingerprint, not
  the data.
- `extracted/linkfinder-r2-us-county.yaml` holds the link as a finding and a
  conclusion, joined by a link record (`f1 supports c1`), with a receipt naming
  the command and the files it read.
- `vocab/` holds the four shared concepts the link is mapped to.
- `judged/` holds what `groundwork check --write` and
  `groundwork confidence --write` produced.

[`docs/datasets.md`](../../docs/datasets.md) explains it in full.

```bash
uv run groundwork --root examples/county-floods check --all
```
