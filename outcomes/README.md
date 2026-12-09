# Outcomes

Records of what later happened to a paper, from outside sources: retractions
(Retraction Watch, via Crossref) and replication results (FReD). Nothing is
here yet.

One YAML file per source, each a list under `outcomes:`:

```yaml
outcomes:
  - paper: hart2007          # the paper's id in this corpus
    kind: retraction          # or: replication
    source: Retraction Watch via Crossref
    date: 2019-05-01
```

A retraction sets every result in the paper to 0.02 (RULES.md). Replications
are better recorded as papers in their own right, with a `contradicts`
dependency, so their own strength counts.
