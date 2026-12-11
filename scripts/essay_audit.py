"""Hold the essay's own sources to the essay's own rules.

Reads essay/claims.yaml (a register of every claim the README takes from somewhere else) and the
rulebook (or other rule files, to compare), and prints what the rules make of each claim.

    python scripts/essay_audit.py
    python scripts/essay_audit.py --rules rules/rules.yaml my-rules.yaml

A source that reports a study is scored the way the rules score any finding: the starting value
for its design and its kind of question, a step down for a small sample (of people, or of the
units that were each treated on their own), a step down unless it was preregistered, never below
the floor. A source that rests on another
takes the lower of the two. A source known only through another source gets no score, because a
record can't be made of something that wasn't read.

A claim with several sources is scored the way the rules score a conclusion with several routes.
Sources that share an ancestor count once, at the strongest. Separate lines add up
(1 - (1 - A) x (1 - B)), and together they can raise the claim at most one step above the strongest.
Sources listed as pointing the other way are shown beside the claim and not scored into it.

This is a register, not records: no quotes and no checker, and no intervals, so wherever the
rules would judge precision by an interval they have nothing to judge it by.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from checkable_findings.confidence import judged_by_interval, sample_size


def own_score(src: dict, rules: dict) -> tuple[float | None, list[str]]:
    """(score, what to know about it). None when the rules have nothing to score."""
    if src.get("read") == "secondhand":
        return None, ["not read"]
    design = src.get("design")
    if not design:
        return None, [f"not a study ({src.get('kind', 'no design')})"]
    notes = []
    question = src.get("question", "causal")
    fitted = rules.get("start_by_question", {}).get(question, {})
    total = fitted.get(design, rules["start_by_design"][design])
    imprecise = rules["imprecision"]
    by_interval = (design == "meta_analysis" and imprecise.get("pooled_by_interval", False)) or judged_by_interval(
        imprecise, src.get("unit"))
    n, unit = sample_size(imprecise, src.get("n"), src.get("unit"), src.get("experimental_unit"))
    unit = unit or ("animals" if src.get("species") else "people")
    worst = imprecise.get("housing_not_reported") if src.get("species") and not src.get("experimental_unit") else None
    if design in imprecise.get("not_for", ()):
        pass
    elif worst:
        total -= imprecise[worst]["step"]
        notes.append("housing not reported, so read as the worst case")
    elif by_interval:
        notes.append("precision not judged: no interval recorded")
    elif n is None:
        notes.append("sample size not confirmed")
    else:
        for level in ("very_small", "small"):
            if n < imprecise[level]["n_below"]:
                total -= imprecise[level]["step"]
                notes.append(f"small sample ({n} {unit})")
                break
    if src.get("preregistered") is not True:
        total -= rules["not_preregistered"]
        if src.get("preregistered") == "unclear":
            notes.append("unclear if preregistered")
    if src.get("peer_reviewed") is False:
        notes.append("not peer reviewed")
    if src.get("read") == "essay":
        notes.append("not read again for this")
    if src.get("read") == "organisation":
        notes.append("read on the organisation's own page")
    return max(rules["floor"], round(total, 10)), notes


class Audit:
    def __init__(self, register: dict, rules: dict):
        self.sources, self.rules = register["sources"], rules
        self.own = {sid: own_score(src, rules) for sid, src in self.sources.items()}

    def ancestors(self, sid: str, seen: frozenset = frozenset()) -> set[str]:
        out: set[str] = set()
        for a in self.sources[sid].get("rests_on", []):
            if a not in seen:
                out |= {a} | self.ancestors(a, seen | {sid})
        return out

    def depth(self, sid: str) -> int:
        return 1 + max((self.depth(a) for a in self.sources[sid].get("rests_on", [])), default=0)

    def chain(self, sid: str) -> float | None:
        """The weakest link: the source's own score, or a scored ancestor's if that is lower."""
        score = self.own[sid][0]
        if score is None:
            return None
        return min([score, *(self.own[a][0] for a in self.ancestors(sid) if self.own[a][0] is not None)])

    def lines(self, sids: list[str]) -> list[list[str]]:
        """Group a claim's scored sources so that those sharing an ancestor sit in one line."""
        groups: list[tuple[set[str], list[str]]] = []
        for sid in sids:
            if self.chain(sid) is None:
                continue
            family = {sid} | self.ancestors(sid)
            merged, rest = [sid], []
            for fam, members in groups:
                if fam & family:
                    family |= fam
                    merged = members + merged
                else:
                    rest.append((fam, members))
            groups = rest + [(family, merged)]
        return [members for _, members in groups]

    def claim(self, sids: list[str]) -> tuple[float | None, list[float]]:
        """(the claim's score, the score of each independent line)."""
        scores = [max(self.chain(s) for s in line) for line in self.lines(sids)]
        if not scores:
            return None, []
        missing = 1.0
        for s in scores:
            missing *= 1 - s
        combined = 1 - missing
        limit = self.rules.get("routes_add_up_to")
        if limit is not None:
            combined = min(combined, max(scores) + limit)
        return round(combined, 10), scores


def fmt(x: float | None) -> str:
    return "none" if x is None else f"{x:.2f}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--rules", nargs="+", default=["rules/rules.yaml"], help="rule files (default: the rulebook)")
    args = ap.parse_args()
    root = Path(args.root)
    register = yaml.safe_load((root / "essay" / "claims.yaml").read_text(encoding="utf-8"))
    sources, claims = register["sources"], register["claims"]
    named = ({s for c in claims for s in c["sources"] + c.get("against", [])}
             | {a for s in sources.values() for a in s.get("rests_on", [])})
    missing = sorted(named - set(sources))
    if missing:
        print("not in the register: " + ", ".join(missing), file=sys.stderr)
        return 1
    audits = {}
    for path in args.rules:
        rules = yaml.safe_load((root / path).read_text(encoding="utf-8"))
        audits[rules["name"]] = Audit(register, rules)
    names = list(audits)
    first = audits[names[0]]

    evidence = [c for c in claims if c["use"] == "evidence"]
    print(f"{len(claims)} claims taken from elsewhere: {len(evidence)} relied on as evidence, "
          f"{sum(c['use'] == 'subject' for c in claims)} only reporting what a source said, "
          f"{sum(c['use'] == 'description' for c in claims)} describing something.")
    unsourced = [c["id"] for c in claims if not c["sources"]]
    print(f"No source given: {len(unsourced)} ({', '.join(unsourced)}).\n")

    print("## Claims\n")
    print("| Claim | Sources | Separate lines | " + " | ".join(f"Each line, {n}" for n in names) + " | "
          + " | ".join(f"Claim, {n}" for n in names) + " | Against |")
    print("| --- | ---: | ---: | " + " | ".join("---" for _ in names) + " | " + " | ".join("---:" for _ in names) + " | --- |")
    for c in evidence:
        lines = first.lines(c["sources"])
        each, total = [], []
        for n in names:
            score, scores = audits[n].claim(c["sources"])
            each.append(", ".join(f"{s:.2f}" for s in sorted(scores)) or "none")
            total.append(fmt(score))
        against = ", ".join(f"{s} ({' / '.join(fmt(audits[n].chain(s)) for n in names)})" for s in c.get("against", []))
        print(f"| {c['id']} | {len(c['sources'])} | {len(lines)} | " + " | ".join(each) + " | " + " | ".join(total)
              + f" | {against} |")

    print("\n## Sources behind those claims\n")
    print("| Source | How read | Design, question | Counts | " + " | ".join(names) + " | Steps back | To know |")
    print("| --- | --- | --- | --- | " + " | ".join("---:" for _ in names) + " | ---: | --- |")
    used = []
    for c in evidence:
        for sid in c["sources"] + c.get("against", []):
            if sid not in used:
                used.append(sid)
    for sid in sorted(used, key=lambda s: (first.chain(s) is None, first.chain(s) or 0, s)):
        src = sources[sid]
        notes = []
        for n in names:
            for note in audits[n].own[sid][1]:
                tagged = note if all(note in audits[m].own[sid][1] for m in names) else f"{note} ({n})"
                if tagged not in notes:
                    notes.append(tagged)
        unread = sorted(a for a in first.ancestors(sid) if sources[a].get("read") == "secondhand")
        if unread:
            notes.append(f"rests on {len(unread)} not read")
        counts = "" if src.get("n") is None else f"{src['n']:,} {src.get('unit', 'people')}"
        kind = f"{src.get('design', src.get('kind', ''))}, {src.get('question', 'causal')}" if src.get("design") else src.get("kind", "")
        print(f"| {sid} | {src['read']} | {kind} | {counts} | " + " | ".join(fmt(audits[n].chain(sid)) for n in names)
              + f" | {first.depth(sid)} | {'; '.join(notes)} |")

    by_read: dict[str, int] = {}
    for sid in used:
        by_read[sources[sid]["read"]] = by_read.get(sources[sid]["read"], 0) + 1
    print(f"\n{len(used)} sources behind evidence claims. How they were read: "
          + ", ".join(f"{k} {v}" for k, v in sorted(by_read.items())) + ".")
    print(f"Steps back: {sum(first.depth(s) == 1 for s in used)} stop at the source's own data, "
          f"{sum(first.depth(s) == 2 for s in used)} rest on someone else's results, "
          f"{sum(first.depth(s) > 2 for s in used)} go further.")
    for n in names:
        scored = sorted(audits[n].chain(s) for s in used if audits[n].chain(s) is not None)
        print(f"Single sources under {n}: {len(scored)} scored, lowest {scored[0]:.2f}, middle "
              f"{scored[len(scored) // 2]:.2f}, highest {scored[-1]:.2f}.")

    shared: dict[str, set[str]] = {}
    for sid in used:
        for anc in first.ancestors(sid):
            shared.setdefault(anc, set()).add(sid)
    print("\nAncestors shared by more than one source (they count once within a claim):")
    for anc, users in sorted(shared.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(users) > 1:
            print(f"  {anc}: {', '.join(sorted(users))}")

    others = [c for c in claims if c["use"] != "evidence"]
    print(f"\nNot scored ({len(others)}): " + "; ".join(
        f"{c['id']} ({', '.join(sources[s]['read'] for s in c['sources']) or 'no source'})" for c in others) + ".")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
