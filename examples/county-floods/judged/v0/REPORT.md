# Confidence under rules v0 (2026-12-09)

Written by `groundwork confidence`. Don't edit by hand.

## Claims

| Claim | Says | Confidence | Premises read | Flags |
| --- | --- | ---: | ---: | --- |
| linkfinder-r2-us-county.c1 | In US counties, months when a county's Wikipedia article gets more views than usual tend to be months with more flood insurance claims than usual. | 0.30 | 1 of 1 |  |

## Results

| Result | What it measured | Base | After contradictions | How the base was set |
| --- | --- | ---: | ---: | --- |
| linkfinder-r2-us-county.r1 | County pageviews and flood claims rise together in the same month | 0.30 | 0.30 | link found in place data, tested on held-out places 0.60; imprecise (40 places) -0.20; not preregistered -0.10; at least twice the placebo (0.33 vs 0.12); same direction early and late (0.33, 0.33); removing total precipitation (mm) leaves r = 0.24 |

## Why each claim has its number

```text
linkfinder-r2-us-county.c1: In US counties, months when a county's Wikipedia article gets more views than usual tend to be months with more flood insurance claims than usual.
Confidence 0.30 under rules v0

it rests on (step 1.00, default for supports):
  supports result linkfinder-r2-us-county.r1 "County pageviews and flood claims rise together in the same month": 0.30
    base 0.30: link found in place data, tested on held-out places 0.60; imprecise (40 places) -0.20; not preregistered -0.10; at least twice the placebo (0.33 vs 0.12); same direction early and late (0.33, 0.33); removing total precipitation (mm) leaves r = 0.24
  = lowest of step and premises: min(1.00, 0.30) = 0.30

```
