"""How much do a corpus's confidence numbers depend on the hand-set values in a rule file?

Draws many rule sets around a named one, re-judges the same records under each, and reports
what holds: the ranking, the order of each pair, and how far a single number moves.

    python scripts/sensitivity_sweep.py --root . --draws 1000

What is varied, each independently per draw:
  - starting values by design: up to 0.10 either way, keeping the designs in the same order
  - starting values by question (start_by_question): up to 0.10 either way
  - every step down (imprecision, not preregistered, decision error, risk of bias, panel
    checks and flags, indirectness, the question pool's steps, routes_add_up_to): x0.5 to x1.5
  - imprecision thresholds (n and interval width): x0.7 to x1.3
  - the "extends" and "applies" link steps: anywhere from 0.6 to 1.0
What is not varied: which way each rule points, the floor, the retracted value, and the
structure of the rules (how routes combine, what counts as a contradiction). Compare two
rule files with --against to see what a change of structure does.

This shows how stable the numbers are, not whether they are right.
"""
from __future__ import annotations

import argparse
import copy
import itertools
import random
import statistics
import sys
from pathlib import Path


def scale(rng, x, lo=0.5, hi=1.5):
    return round(x * rng.uniform(lo, hi), 4)


def perturb(base: dict, rng: random.Random, question_rng: random.Random) -> dict:
    """One rule set drawn around `base`. The starting values by question draw from their own stream, so a
    corpus with no finding they apply to gets the same draws as it would without them."""
    r = copy.deepcopy(base)
    names = sorted(r["start_by_design"], key=lambda k: (r["start_by_design"][k], k))
    vals = sorted(min(0.95, max(0.10, r["start_by_design"][k] + rng.uniform(-0.10, 0.10))) for k in names)
    for k, v in zip(names, vals):
        r["start_by_design"][k] = round(v, 4)
    for fitted in r.get("start_by_question", {}).values():
        for k in sorted(fitted):
            fitted[k] = round(min(0.95, max(0.10, fitted[k] + question_rng.uniform(-0.10, 0.10))), 4)
    imp = r["imprecision"]
    a, b = scale(rng, imp["small"]["step"]), scale(rng, imp["very_small"]["step"])
    imp["small"]["step"], imp["very_small"]["step"] = min(a, b), max(a, b)
    a = imp["small"]["n_below"] * rng.uniform(0.7, 1.3)
    b = imp["very_small"]["n_below"] * rng.uniform(0.7, 1.3)
    imp["small"]["n_below"], imp["very_small"]["n_below"] = round(max(a, b)), round(min(a, b))
    a = imp["small"]["interval_wider_than"] * rng.uniform(0.7, 1.3)
    b = imp["very_small"]["interval_wider_than"] * rng.uniform(0.7, 1.3)
    imp["small"]["interval_wider_than"], imp["very_small"]["interval_wider_than"] = round(min(a, b), 3), round(max(a, b), 3)
    for key in ("not_preregistered", "decision_error"):
        r[key] = scale(rng, r[key])
    for key in ("risk_of_bias", "panel_checks", "panel_flags"):
        for k in r.get(key, {}):
            r[key][k] = scale(rng, r[key][k])
    for role in ("extends", "applies"):
        r["step_by_role"][role] = round(rng.uniform(0.6, 1.0), 4)
    if "indirectness" in r:
        a, b = scale(rng, r["indirectness"]["one"]), scale(rng, r["indirectness"]["two_or_more"])
        r["indirectness"]["one"], r["indirectness"]["two_or_more"] = min(a, b), max(a, b)
    if "routes_add_up_to" in r:
        r["routes_add_up_to"] = scale(rng, r["routes_add_up_to"])
    if "questions" in r:
        q = r["questions"]
        for group, key in (("not_preregistered_share", "step"), ("inconsistency", "step"), ("imprecision", "wide_step"),
                           ("imprecision", "crosses_step"), ("indirect_share", "step")):
            q[group][key] = scale(rng, q[group][key])
        q["not_systematic"] = scale(rng, q["not_systematic"])
    return r


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="the corpus root (holds rules/, extracted/, sources/)")
    ap.add_argument("--rules", help="a rule file (default: the corpus's rulebook)")
    ap.add_argument("--against", help="a second rule file, to compare a change of structure with")
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    src = Path(args.root).resolve() / "src"
    if src.is_dir():
        sys.path.insert(0, str(src))
    from checkable_findings import checks, confidence
    from checkable_findings.corpus import load, load_rules
    from checkable_findings.validation import spearman

    corpus = load(args.root)
    if corpus.problems:
        print("\n".join(corpus.problems), file=sys.stderr)
        return 1
    results = checks.run(corpus)

    def values(rules):
        j = confidence.judge(corpus, rules, results)
        return ({c: v.confidence for c, v in j.conclusions.items() if v.confidence is not None},
                {f: v.final for f, v in j.findings.items()})

    base = load_rules(args.root, args.rules)
    base_con, base_fin = values(base)
    rng, question_rng = random.Random(args.seed), random.Random(f"{args.seed}:start_by_question")
    runs = [values(perturb(base, rng, question_rng)) for _ in range(args.draws)]
    print(f"Rules {base['name']}: {args.draws} rule sets drawn around them (seed {args.seed}).")
    for label, b, rs in (("Conclusions", base_con, [r[0] for r in runs]), ("Findings", base_fin, [r[1] for r in runs])):
        ids = sorted(b)
        rho = [spearman([b[i] for i in ids], [r[i] for i in ids]) for r in rs]
        pairs = [(x, y) for x, y in itertools.combinations(ids, 2) if abs(b[x] - b[y]) > 1e-9]
        kept = [sum(1 for r in rs if (r[x] > r[y]) == (b[x] > b[y]) and abs(r[x] - r[y]) > 1e-9) / len(rs) for x, y in pairs]
        width = {i: (pct([r[i] for r in rs], 0.05), pct([r[i] for r in rs], 0.95)) for i in ids}
        spread = [hi - lo for lo, hi in width.values()]
        print(f"\n{label} ({len(ids)}):")
        print(f"  ranking against the published numbers (Spearman): median {statistics.median(rho):.2f}, "
              f"5th percentile {pct(rho, 0.05):.2f}")
        print(f"  of {len(pairs)} pairs with different published numbers, {sum(k >= 0.95 for k in kept)} keep their order "
              f"in at least 95% of rule sets; {sum(k < 0.80 for k in kept)} keep it in under 80%")
        print(f"  5th to 95th percentile of one number: median width {statistics.median(spread):.2f}, widest {max(spread):.2f}")
        if label == "Conclusions":
            for i in sorted(ids, key=lambda i: (-b[i], i)):
                lo, hi = width[i]
                print(f"    {b[i]:.2f}  [{lo:.2f}, {hi:.2f}]  {i}  {corpus.conclusions[i]['says'][:64]}")
    if args.against:
        other_con, other_fin = values(load_rules(args.root, args.against))
        print(f"\n{base['name']} against {args.against} (a change of structure, not of values):")
        for label, a, b in (("conclusions", base_con, other_con), ("findings", base_fin, other_fin)):
            ids = sorted(set(a) & set(b))
            pairs = [(x, y) for x, y in itertools.combinations(ids, 2) if abs(a[x] - a[y]) > 1e-9]
            flipped = sum(1 for x, y in pairs if (a[x] - a[y]) * (b[x] - b[y]) < 0)
            print(f"  {label}: Spearman {spearman([a[i] for i in ids], [b[i] for i in ids]):.2f}; largest change "
                  f"{max(abs(a[i] - b[i]) for i in ids):.2f}; {flipped} of {len(pairs)} pairs change order")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
