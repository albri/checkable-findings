# The validation corpus

The original papers behind the replication test's sample
([../PLAN.md](../PLAN.md)), recorded the same way as the ego-depletion corpus
but kept apart, so adding them moves none of its numbers.

- `sources/`: one pointer and fingerprint per paper, with who collected the
  copy (`retrieved_by`) and from where. The copies themselves stay private, in
  `.cache/`, which git ignores.
- `extracted/`: the findings, conclusions and links, from the original paper
  only. Nobody extracting looked at a replication or its outcome.
- `vocab/`: `common.yaml` holds who was studied. Each paper's tasks and
  measures are in `vocab/<source>.yaml`, with ids starting with the source id.
- `cases.csv`: each sampled FReD case (original-side columns only), the finding
  that records it, and a status: `extracted`, `not readable` (with the reason),
  or `not extracted` (no copy yet). `status_note` marks uncertain matches.
- `review.csv`: the 18 cases a person reviews before the freeze, and why
  each was picked ([../PLAN.md](../PLAN.md), step 2).

Check it with:

```bash
uv run groundwork --root validation/corpus check --all
```

Until the rules are frozen, nothing else is run on this corpus: no
`confidence`, `why`, `enters` or `predict`.
