"""A survivorship check that reads no outcome: the p-values of the sampled ORIGINAL findings.

Uses only what validation/sample.yaml already holds for each original (effect size and n, the
columns the draw read). Nothing about any replication is opened.

    python survivorship_check.py --root .

1. How many originals are 'just significant' (.01 < p < .05), against what that share would be
   at different levels of true power.
2. A z-curve-style mixture (after Bartos & Schimmack 2022, simplified): from the significant
   results alone, estimate what share of all attempts would have come out significant, and so
   how many attempts sit behind each published result. Intervals resample whole papers.

A demonstration, not a result: the p-values are FReD's (effect size converted to r, with n),
the sample mixes many topics, and the interval is wide.
"""
from __future__ import annotations

import argparse
import collections
import math
import random
import sys
from pathlib import Path
from statistics import NormalDist

N = NormalDist()
A, B = 1.959964, 2.575829  # two-sided .05 and .01
MU = [0, 1, 2, 3, 4, 5, 6, 8, 11, 15]  # true z of each mixture component
POW = [(1 - N.cdf(A - m)) + N.cdf(-A - m) for m in MU]


def z_of(p: float) -> float:
    return 15.0 if p < 1e-50 else min(15.0, -N.inv_cdf(p / 2))


def share_just_significant(delta: float) -> tuple[float, float]:
    """(share of significant results with .01 < p < .05, power) for a true z of delta."""
    sig = (1 - N.cdf(A - delta)) + N.cdf(-A - delta)
    mid = (N.cdf(B - delta) - N.cdf(A - delta)) + (N.cdf(-A - delta) - N.cdf(-B - delta))
    return mid / sig, sig


def discovery_rate(zs: list[float], iters: int = 400) -> float:
    """Expected discovery rate: mean power before selecting for significance (EM on a fixed mixture)."""
    like = [[(N.pdf(z - m) + N.pdf(z + m)) / pw for m, pw in zip(MU, POW)] for z in zs]
    w = [1 / len(MU)] * len(MU)
    for _ in range(iters):
        acc = [0.0] * len(MU)
        for row in like:
            tot = sum(wi * li for wi, li in zip(w, row)) or 1e-300
            for i, (wi, li) in enumerate(zip(w, row)):
                acc[i] += wi * li / tot
        w = [a / len(zs) for a in acc]
    return 1 / sum(wi / pw for wi, pw in zip(w, POW))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--sample", default="validation/sample.yaml")
    ap.add_argument("--boot", type=int, default=400)
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    if (root / "src").is_dir():
        sys.path.insert(0, str(root / "src"))
    import yaml
    from checkable_findings import fred

    rows, rows3 = [], []
    for f in yaml.safe_load((root / args.sample).read_text(encoding="utf-8"))["findings"]:
        r = fred.to_r(f["effect_size"]["value"], f["effect_size"]["type"], "")
        p = fred.p_from_r(r, fred.number(f["n"]))
        if p is None:
            print(f"{f['id']}: no p from the recorded effect size", file=sys.stderr)
            continue
        rows.append((f.get("doi", f["id"]).lower(), p))
        rows3.append((f["id"], p, fred.number(f["n"])))
    ps = [p for _, p in rows]
    n = len(ps)
    print(f"{n} sampled originals from {len({d for d, _ in rows})} papers. No outcome is read.")
    for name, k in (("p <= .001", sum(p <= .001 for p in ps)), (".001 < p <= .01", sum(.001 < p <= .01 for p in ps)),
                    (".01 < p < .05", sum(.01 < p < .05 for p in ps)), ("p >= .05", sum(p >= .05 for p in ps))):
        print(f"  {name:16s} {k:4d}  {k / n:.0%}")
    sig = [p for p in ps if p < .05]
    s = sum(p > .01 for p in sig) / len(sig)
    se = math.sqrt(s * (1 - s) / len(sig))
    print(f"Just significant (.01 < p < .05): {s:.0%} of the significant ones (95% interval {s - 1.96 * se:.0%} to {s + 1.96 * se:.0%}).")
    print("That share, if every study had the same true power:")
    for label, delta in (("no true effect", 0.0), ("50% power", 1.96), ("80% power", 2.80), ("95% power", 3.60)):
        share, _ = share_just_significant(delta)
        print(f"  {label:15s} {share:.0%}")

    # Does sample size already carry what the p-value knows? Rank correlation between the two.
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out, i = [0.0] * len(v), 0
        while i < len(order):
            k = i
            while k + 1 < len(order) and v[order[k + 1]] == v[order[i]]:
                k += 1
            for m in range(i, k + 1):
                out[order[m]] = (i + k) / 2
            i = k + 1
        return out
    ns = ranks([n_ for _, _, n_ in rows3])
    pr = ranks([p for _, p, _ in rows3])
    mn, mp = sum(ns) / len(ns), sum(pr) / len(pr)
    rho = sum((a - mn) * (b - mp) for a, b in zip(ns, pr)) / math.sqrt(
        sum((a - mn) ** 2 for a in ns) * sum((b - mp) ** 2 for b in pr))
    print(f"\nRank correlation between sample size and p-value: {rho:+.2f}.")

    by_paper = collections.defaultdict(list)
    for doi, p in rows:
        if p < .05:
            by_paper[doi].append(z_of(p))
    edr = discovery_rate([z for zs in by_paper.values() for z in zs])
    keys, rng, boot = sorted(by_paper), random.Random(args.seed), []
    for _ in range(args.boot):
        boot.append(discovery_rate([z for _ in keys for z in by_paper[keys[rng.randrange(len(keys))]]], iters=150))
    boot.sort()
    lo, hi = boot[int(.025 * len(boot))], boot[int(.975 * len(boot)) - 1]
    print(f"\nExpected discovery rate (share of all attempts that would be significant): {edr:.2f} "
          f"(95% interval {lo:.2f} to {hi:.2f}, resampling papers).")
    print(f"So about {1 / edr:.1f} attempts behind each significant result (interval {1 / hi:.1f} to {1 / lo:.1f}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
