# Confidence under the Checkable Findings rules of 2026-12-11

Written by `checkable confidence`. Don't edit by hand.

Each finding's steps are filed under GRADE's reasons for marking evidence down (risk of bias, inconsistency, indirectness, imprecision, publication bias). Each number also says what it couldn't take into account.

## Conclusions

| Conclusion | Says | Confidence | Premises read | Flags |
| --- | --- | ---: | ---: | --- |
| linkfinder-r2-us-county.c1 | In US counties, months when a county's Wikipedia article gets more views than usual tend to be months with more flood insurance claims than usual. | 0.30 | 1 of 1 |  |

## Findings

| Finding | What it measured | Base | After contradictions | How the base was set | Not known |
| --- | --- | ---: | ---: | --- | --- |
| linkfinder-r2-us-county.f1 | County pageviews and flood claims rise together in the same month | 0.30 | 0.30 | starting point: link found in place data, tested on held-out places 0.60<br>risk of bias: not preregistered -0.10; at least twice the placebo (0.33 vs 0.12); removing total precipitation (mm) leaves r = 0.24<br>inconsistency: same direction early and late (0.33, 0.33)<br>imprecision: imprecise (40 places) -0.20 | risk of bias: not assessed; funding: not recorded; conflicts: not recorded; data: not recorded; code: not recorded; publication bias: not assessed under these rules |

## Why each conclusion has its number

```text
linkfinder-r2-us-county.c1: In US counties, months when a county's Wikipedia article gets more views than usual tend to be months with more flood insurance claims than usual.
Confidence 0.30 under the Checkable Findings rules of 2026-12-11

it rests on (step 1.00, default for supports):
  supports finding linkfinder-r2-us-county.f1 "County pageviews and flood claims rise together in the same month": 0.30
    base 0.30: link found in place data, tested on held-out places 0.60; imprecise (40 places) -0.20; not preregistered -0.10; at least twice the placebo (0.33 vs 0.12); same direction early and late (0.33, 0.33); removing total precipitation (mm) leaves r = 0.24
  = lowest of step and premises: min(1.00, 0.30) = 0.30

```
