"""Line up findings that estimate the same thing, and pool them.

A question (questions/<id>.yaml) fixes the estimand: an intervention, an outcome
and, optionally, a population, as shared concepts, plus which way the hypothesis
says the outcome moves. A finding lines up when each of its own concepts is the
same as, or narrower than, the question's. Everything else is refused, with the
reason. Meta-analyses are shown beside the pool, never in it, because they
contain the same studies.

Pooling is random effects (DerSimonian and Laird), the most common method: each
study gets a weight that shrinks as its own uncertainty and the spread between
studies grow.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from statistics import NormalDist

from . import stats
from .corpus import Corpus, _read_yaml, _validate, _validators, source_of
from .stats import Reported
from .vocab import Vocab

Z95 = 1.959963984540054
SMD = {"cohens_d", "hedges_g"}
DIMENSIONS = ("intervention", "outcome", "population")


@dataclass
class Entry:
    id: str
    year: int
    n: int
    d: float  # signed: positive means the outcome moved the way the hypothesis predicts
    se: float
    preregistered: bool | str
    design: str
    notes: list[str] = field(default_factory=list)
    mapped: float = 1.0  # the weakest concept mapping it lines up through (1.0: its concepts are the question's)

    @property
    def interval(self) -> tuple[float, float]:
        return self.d - Z95 * self.se, self.d + Z95 * self.se


@dataclass
class Pool:
    k: int
    estimate: float
    se: float
    tau2: float
    q: float
    i2: float
    weights: list[float]  # shares, in entry order
    prediction: tuple[float, float] | None

    @property
    def interval(self) -> tuple[float, float]:
        return self.estimate - Z95 * self.se, self.estimate + Z95 * self.se

    @property
    def p(self) -> float:
        return stats.p_from_z(self.estimate / self.se)


@dataclass
class Lineup:
    question: dict
    as_of: int | None
    preregistered_only: bool
    entries: list[Entry]
    beside: list[Entry]
    refused: list[tuple[str, str]]
    left_out: list[str]
    pool: Pool | None


def pool(effects: list[float], ses: list[float]) -> Pool:
    """DerSimonian-Laird random-effects pooling."""
    k = len(effects)
    w = [1 / s**2 for s in ses]
    total = sum(w)
    fixed = sum(wi * y for wi, y in zip(w, effects, strict=True)) / total
    q = sum(wi * (y - fixed) ** 2 for wi, y in zip(w, effects, strict=True))
    c = total - sum(wi**2 for wi in w) / total
    tau2 = max(0.0, (q - (k - 1)) / c) if k > 1 else 0.0
    w_star = [1 / (s**2 + tau2) for s in ses]
    estimate = sum(wi * y for wi, y in zip(w_star, effects, strict=True)) / sum(w_star)
    se = math.sqrt(1 / sum(w_star))
    i2 = max(0.0, (q - (k - 1)) / q) if q > 0 else 0.0
    prediction = None
    if k >= 3:
        half = stats.t_quantile(0.975, k - 2) * math.sqrt(se**2 + tau2)
        prediction = (estimate - half, estimate + half)
    shares = [wi / sum(w_star) for wi in w_star]
    return Pool(k, estimate, se, tau2, q, i2, shares, prediction)


def load_question(root: Path | str, name: str | None) -> dict:
    folder = Path(root) / "questions"
    paths = sorted(folder.glob("*.yaml")) if folder.exists() else []
    if name:
        paths = [p for p in paths if p.stem == name]
    if len(paths) != 1:
        found = ", ".join(p.stem for p in sorted(folder.glob("*.yaml"))) if folder.exists() else "none"
        raise ValueError(f"name one question (--question); questions/ has: {found}")
    data = _read_yaml(paths[0])
    problems: list[str] = []
    if not _validate(_validators()["question"], data, str(paths[0]), problems):
        raise ValueError("\n".join(problems))
    return data


def _concept(corpus: Corpus, finding: dict, dim: str) -> str | None:
    concept = (finding["estimand"].get(dim) or {}).get("concept")
    if concept is None and dim == "population":
        concept = corpus.samples.get(finding["sample"], {}).get("population", {}).get("concept")
    return concept


def _fits(corpus: Corpus, vocab: Vocab, question: dict, finding: dict,
          broader_ok: bool = False) -> tuple[str | None, list[str], float]:
    """(why it doesn't line up, or None; notes on how it does; the weakest mapping it relies on). broader_ok: a
    broader concept is noted, not refused (for meta-analyses, which are shown beside the pool and never pooled)."""
    notes, mapped = [], 1.0
    for dim in DIMENSIONS:
        wanted = question["estimand"].get(dim)
        if not wanted:
            continue
        have = _concept(corpus, finding, dim)
        words = (finding["estimand"].get(dim) or {}).get("as_written")
        if not have:
            if words:
                return f"its {dim} ({words}) isn't mapped to a shared concept yet", notes, mapped
            return f"it doesn't say what its {dim} is", notes, mapped
        relation = vocab.relate(have, wanted)
        label, wanted_label = vocab.label(have), vocab.label(wanted)
        if relation.kind == "unrelated":
            return f"its {dim} is {label}, not {wanted_label}", notes, mapped
        if relation.kind == "broader":
            if broader_ok:
                notes.append(f"{dim}: {label}, broader than {wanted_label}, so it covers more than the question asks")
                continue
            return f"its {dim} ({label}) is broader than the question's ({wanted_label})", notes, mapped
        if relation.confidence < 1:
            notes.append(f"{dim}: {label} counts as {wanted_label} through a mapping held at {relation.confidence:.2f}")
            mapped = min(mapped, relation.confidence)
    return None, notes, mapped


def _effect(corpus: Corpus, question: dict, finding: dict) -> tuple[float, float, list[str]] | str:
    """(signed d, its standard error, notes), or why it can't be worked out."""
    est = finding.get("estimate") or {}
    if "measure" not in est:
        return "it reports no effect size, only a test"
    if est["measure"] not in SMD:
        return f"it reports a {est['measure'].replace('_', ' ')}, not a standardised mean difference"
    if "direction" not in est:
        return "its estimate has no direction recorded, so it can't be signed"
    magnitude = abs(Reported.parse(est["value"]).value)
    sign = 1 if est["direction"] == question["hypothesis"] else -1
    notes = []
    test = finding.get("test") or {}
    p = Reported.parse(test["p"]) if test.get("p") else None
    paired = (test.get("design") or {}).get("kind") == "paired"
    if "interval" in est:
        lo, hi = (Reported.parse(v).value for v in est["interval"])
        se = (hi - lo) / (2 * Z95)
    elif paired and p and p.relation == "=" and 0 < p.value < 1 and magnitude > 0:
        # Within-subjects: treating the people as two groups would ignore that each was their own control.
        se = magnitude / NormalDist().inv_cdf(1 - p.value / 2)
        notes.append(f"within-subjects; standard error from the paired test (p = {test['p']})")
    else:
        groups = list((finding.get("groups") or {}).values())
        if len(groups) == 2:
            n1, n2 = groups[0]["n"], groups[1]["n"]
        else:
            n = corpus.samples[finding["sample"]]["n"]
            n1, n2 = n // 2, n - n // 2
            notes.append("group sizes not given; assumed equal")
        se = stats.se_of_d(magnitude, n1, n2)
    if est["measure"] == "hedges_g":
        notes.append("Hedges' g, treated the same as Cohen's d")
    return sign * magnitude, se, notes


def line_up(corpus: Corpus, question: dict, as_of: int | None = None, preregistered_only: bool = False) -> Lineup:
    vocab = Vocab(corpus)
    entries, beside, refused = [], [], []
    used_people: dict[str, str] = {}  # a sample whose people are already lined up -> the finding that has them
    for fid, finding in corpus.findings.items():
        why, notes, mapped = _fits(corpus, vocab, question, finding,
                                   broader_ok=finding["design"]["kind"] == "meta_analysis")
        if why:
            refused.append((fid, why))
            continue
        effect = _effect(corpus, question, finding)
        if isinstance(effect, str):
            refused.append((fid, effect))
            continue
        d, se, more = effect
        source = corpus.extracted[source_of(fid)]
        design = finding["design"]
        entry = Entry(fid, source["year"], _n(corpus, finding), d, se, design["preregistered"], design["kind"],
                      notes + more, mapped)
        if design["kind"] == "meta_analysis":
            beside.append(entry)
            continue
        if preregistered_only and design["preregistered"] is not True:
            refused.append((fid, "not preregistered (only preregistered findings asked for)"))
            continue
        people = corpus.people(finding["sample"])
        taken = sorted({used_people[p] for p in people if p in used_people})
        if taken:
            refused.append((fid, (f"same people as {', '.join(taken)}, already lined up; "
                                 "one finding per sample")))
            continue
        used_people.update({p: fid for p in people})
        entries.append(entry)
    entries.sort(key=lambda e: (e.year, e.id))
    pooled = pool([e.d for e in entries], [e.se for e in entries]) if entries else None
    return Lineup(question, as_of, preregistered_only, entries, beside, refused, sorted(corpus.left_out), pooled)


def _n(corpus: Corpus, finding: dict) -> int:
    groups = finding.get("groups") or {}
    return sum(g["n"] for g in groups.values()) if groups else corpus.samples[finding["sample"]]["n"]


# --- words -----------------------------------------------------------------------


def _d(x: float) -> str:
    return f"{x:+.2f}".replace("-", "−")


def _ci(lo: float, hi: float) -> str:
    return f"[{_d(lo)}, {_d(hi)}]"


def _p(p: float) -> str:
    return "<.001" if p < 0.001 else f"{p:.3f}".lstrip("0")


def describe(corpus: Corpus, lineup: Lineup, by_year: bool = False) -> list[str]:
    q = lineup.question
    vocab = Vocab(corpus)
    est = q["estimand"]
    moves = "lower" if q["hypothesis"] == "intervention_lower" else "higher"
    lines = [
        q["asks"],
        f"Lines up: {vocab.label(est['intervention'])} → {vocab.label(est['outcome'])}"
        + (f", in {vocab.label(est['population'])}" if est.get("population") else "")
        + f". Positive d means the outcome was {moves} after the intervention, as the hypothesis predicts.",
    ]
    scope = []
    if lineup.as_of:
        scope.append(f"literature as of {lineup.as_of}")
    if lineup.preregistered_only:
        scope.append("preregistered findings only")
    if scope:
        lines.append("Showing " + " and ".join(scope) + ".")
    lines.append("")
    if not lineup.entries:
        lines.append("Nothing lines up.")
    else:
        lines.append(f"{'Finding':<24} {'Year':>4} {'n':>6}  {'d':>6}  {'95% interval':<17} {'Prereg':<7} Weight")
        for e, share in zip(lineup.entries, lineup.pool.weights, strict=True):
            prereg = {True: "yes", False: "no"}.get(e.preregistered, "unclear")
            lines.append(f"{e.id:<24} {e.year:>4} {e.n:>6}  {_d(e.d):>6}  {_ci(*e.interval):<17} {prereg:<7} {share:>5.0%}")
            for note in e.notes:
                lines.append(f"{'':<26}note: {note}")
        p = lineup.pool
        lines += [
            "",
            (f"Pooled (random effects): d = {_d(p.estimate)}, 95% interval {_ci(*p.interval)}, p = {_p(p.p)}, "
            f"from {p.k} finding{'s' if p.k != 1 else ''}."),
        ]
        if p.k > 1:
            spread = (f"Spread between studies: tau = {math.sqrt(p.tau2):.2f}, I² = {p.i2:.0%} "
                      f"(the share of the variation that is real differences rather than chance).")
            lines.append(spread)
        if p.prediction:
            lines.append(f"A new study like these would most likely find d between {_d(p.prediction[0])} and "
                         f"{_d(p.prediction[1])} (95% prediction interval).")
        if by_year:
            lines += ["", "As the years go by:"]
            for year, yp in _by_year(lineup):
                lines.append(f"  by {year}: d = {_d(yp.estimate)} {_ci(*yp.interval)} from {yp.k}")
    if lineup.beside:
        lines += ["", "Shown beside, not pooled (meta-analyses contain studies like those above):"]
        for e in lineup.beside:
            lines.append(f"  {e.id:<24} {e.year:>4}  d = {_d(e.d)} {_ci(*e.interval)}")
            for note in e.notes:
                lines.append(f"{'':<26}note: {note}")
    if lineup.refused:
        lines += ["", "Not lined up:"]
        for rid, why in lineup.refused:
            lines.append(f"  {rid:<24} {why}")
    if lineup.left_out:
        lines += ["", f"Left out as published after {lineup.as_of}: {', '.join(lineup.left_out)}"
                  if lineup.as_of else f"Left out: {', '.join(lineup.left_out)}"]
    return lines


def _by_year(lineup: Lineup) -> list[tuple[int, Pool]]:
    """The pooled estimate as each year's findings arrive."""
    out = []
    for year in sorted({e.year for e in lineup.entries}):
        upto = [e for e in lineup.entries if e.year <= year]
        out.append((year, pool([e.d for e in upto], [e.se for e in upto])))
    return out


def as_data(lineup: Lineup) -> dict:
    p = lineup.pool
    return {
        "question": lineup.question["id"],
        "as_of": lineup.as_of,
        "preregistered_only": lineup.preregistered_only,
        "pooled": None if p is None else {
            "method": "random effects, DerSimonian-Laird", "k": p.k, "d": round(p.estimate, 4),
            "interval": [round(x, 4) for x in p.interval], "p": float(f"{p.p:.3g}"), "tau": round(math.sqrt(p.tau2), 4),
            "i2": round(p.i2, 4), "prediction": None if p.prediction is None else [round(x, 4) for x in p.prediction]},
        "lined_up": [{"finding": e.id, "year": e.year, "n": e.n, "d": round(e.d, 4), "se": round(e.se, 4),
                      "weight": round(w, 4), "preregistered": e.preregistered, "notes": e.notes}
                     for e, w in zip(lineup.entries, p.weights if p else [], strict=False)],
        "by_year": [{"year": year, "k": yp.k, "d": round(yp.estimate, 4), "interval": [round(x, 4) for x in yp.interval]}
                    for year, yp in _by_year(lineup)],
        "beside": [{"finding": e.id, "d": round(e.d, 4), "se": round(e.se, 4)} for e in lineup.beside],
        "not_lined_up": [{"finding": rid, "why": why} for rid, why in lineup.refused],
        "left_out": lineup.left_out,
    }
