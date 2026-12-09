"""The judgement layer: confidence under a named rule set.

Rules (version 0, see RULES.md):
1. A result's base confidence comes from its evidence: start by design, step down.
2. A chain is as strong as its weakest link: a route takes the lowest of its
   premises and its own step.
3. Independent routes add up: c = 1 - prod(1 - c_route). Routes that share a
   sample, lab or dataset count once (the strongest of them).
4. Failures propagate: a contradicting result multiplies the base by
   (1 - its own base); a retraction sets the base near zero. Everything
   downstream is then recomputed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import stats
from .checks import Finding, forecast_beats_baseline
from .corpus import Corpus, study_of
from .stats import Reported

DESIGN_WORDS = {
    "randomised_experiment": "randomised experiment",
    "meta_analysis": "meta-analysis",
    "quasi_experiment": "quasi-experiment",
    "observational": "observational study",
    "case_report": "case report",
    "panel_link": "link found in place data, tested on held-out places",
    "panel_forecast": "forecast from place data, scored on places it wasn't fitted on",
}


@dataclass
class ResultJudgement:
    id: str
    steps: list[tuple[str, float]]  # (reason, change); the first is the starting value
    base: float
    contradicted_by: list[tuple[str, float]] = field(default_factory=list)
    final: float = 0.0
    flags: list[str] = field(default_factory=list)


@dataclass
class Premise:
    kind: str  # result, claim, paper
    id: str
    role: str
    value: float | None  # None when it can't be read


@dataclass
class Route:
    name: str
    step: float
    step_reason: str
    premises: list[Premise]
    value: float | None
    samples: set[str]


@dataclass
class ClaimJudgement:
    id: str
    confidence: float | None
    routes: list[Route]
    clusters: list[list[str]]
    contradicted_by: list[tuple[str, float]]
    read: int
    total: int
    flags: list[str] = field(default_factory=list)


@dataclass
class Judgement:
    rules: dict
    results: dict[str, ResultJudgement]
    claims: dict[str, ClaimJudgement]
    pending: list[str]  # contradictions waiting for a paper not yet in the corpus


def _total_n(corpus: Corpus, result: dict) -> int:
    groups = result.get("groups") or {}
    return sum(g["n"] for g in groups.values()) if groups else corpus.samples[result["sample"]]["n"]


def _interval_width(result: dict) -> float | None:
    est = result.get("estimate") or {}
    if est.get("measure") != "cohens_d":
        return None
    if "interval" in est:
        lo, hi = (Reported.parse(v).value for v in est["interval"])
        return hi - lo
    groups = list((result.get("groups") or {}).values())
    if len(groups) != 2:
        return None
    lo, hi = stats.interval_of_d(Reported.parse(est["value"]).value, groups[0]["n"], groups[1]["n"])
    return hi - lo


def _base(corpus: Corpus, rules: dict, result: dict, findings: list[Finding]) -> ResultJudgement:
    if result["design"] not in rules["start_by_design"]:
        raise ValueError(f"rules {rules['name']} give no starting value for {result['design']} ({result['id']})")
    start = rules["start_by_design"][result["design"]]
    steps = [(DESIGN_WORDS[result["design"]], start)]
    flags = []
    n, width = _total_n(corpus, result), _interval_width(result)
    unit = "places" if result.get("panel") else "people"
    imprecise = rules["imprecision"]
    for level in ("very_small", "small"):
        rule = imprecise[level]
        too_few = n < rule["n_below"]
        too_wide = width is not None and width > rule["interval_wider_than"]
        if too_few or too_wide:
            why = f"{n} {unit}" if too_few else f"95% interval {width:.2f} wide"
            steps.append((f"imprecise ({why})", -rule["step"]))
            break
    else:
        steps.append((f"{n} {unit}" + (f", interval {width:.2f} wide" if width else "") + ": precise enough", 0.0))
    if result["preregistered"] is True:
        steps.append(("preregistered", 0.0))
    else:
        word = "unclear if preregistered" if result["preregistered"] == "unclear" else "not preregistered"
        steps.append((word, -rules["not_preregistered"]))
        if result["preregistered"] == "unclear":
            flags.append("The paper doesn't say whether this analysis was planned; counted as not preregistered.")
    if any(f.item == result["id"] and f.status == "decision_error" for f in findings):
        steps.append(("a reported p doesn't recompute and the conclusion changes", -rules["decision_error"]))
    if result.get("panel"):
        panel_steps, panel_flags = _panel_steps(rules, result)
        steps += panel_steps
        flags += panel_flags
    base = max(rules["floor"], round(sum(change for _, change in steps), 10))
    retracted = [o for o in corpus.outcomes if o.get("kind") == "retraction" and o.get("paper") == study_of(result["id"])]
    if retracted:
        steps.append(("the paper was retracted", rules["retracted"] - base))
        base = rules["retracted"]
    if result.get("authors_caveat"):
        flags.append(f"The authors themselves doubt it: {result['authors_caveat']}")
    return ResultJudgement(result["id"], steps, base, flags=flags)


def _panel_steps(rules: dict, result: dict) -> tuple[list[tuple[str, float]], list[str]]:
    """A panel result's own checks, each shown as a step (zero when it passes)."""
    panel = result["panel"]
    cost, flag_cost = rules.get("panel_checks", {}), rules.get("panel_flags", {})
    steps, flags = [], []
    checks = panel.get("checks")
    if checks:
        r = Reported.parse(result["estimate"]["value"]).value
        placebo = checks["placebo"]
        if placebo.get("computed") is False:
            steps.append((f"placebo not run ({placebo['why']})", -cost.get("placebo_not_run", 0.0)))
        elif abs(r) >= 2 * placebo["r_max"]:
            steps.append((f"at least twice the placebo ({abs(r):.2f} vs {placebo['r_max']:.2f})", 0.0))
        else:
            steps.append((f"not twice the placebo ({abs(r):.2f} vs {placebo['r_max']:.2f})", -cost.get("placebo_failed", 0.0)))
        halves = checks["halves"]
        if halves.get("computed") is False:
            steps.append((f"halves not checked ({halves['why']})", -cost.get("halves_not_run", 0.0)))
        elif (halves["r_early"] > 0) == (halves["r_late"] > 0):
            steps.append((f"same direction early and late ({halves['r_early']:.2f}, {halves['r_late']:.2f})", 0.0))
        else:
            steps.append((f"flips between early and late ({halves['r_early']:.2f}, {halves['r_late']:.2f})",
                          -cost.get("halves_disagree", 0.0)))
        control = checks.get("control")
        if control:
            names = ", ".join(s["series"] for s in control["series"])
            steps.append((f"removing {names} leaves r = {control['r_after']:.2f}", 0.0))
            if r and control["r_after"] / r < 0.5:
                flags.append(f"Removing {names} leaves less than half the link: a shared cause may explain most of it.")
    forecast = panel.get("forecast")
    if forecast:
        shown = f"{forecast['gain_median']:+.1%} error, better in {forecast['places_improved']:.0%} of places"
        if forecast_beats_baseline(forecast):
            steps.append((f"beats the baseline forecast ({shown})", 0.0))
        else:
            steps.append((f"doesn't reliably beat the baseline forecast ({shown})", -cost.get("forecast_not_better", 0.0)))
        if forecast["scored_on"] == "held_out":
            flags.append("Scored on the places that also confirmed the link; new places would be a harder test.")
    for flag in panel.get("flags", []):
        kind = flag["kind"]
        words = kind.replace("_", " ")
        if flag_cost.get(kind):
            steps.append((f"flagged: {words}", -flag_cost[kind]))
        else:
            flags.append(f"Flagged by the tool that found it: {words}" + (f" ({flag['note']})" if flag.get("note") else "") + ".")
    return steps, flags


def _sample_keys(corpus: Corpus, result_id: str) -> set[str]:
    """What a result shares with others: its sample, lab and datasets. Routes that share any count once."""
    result = corpus.results[result_id]
    sample = corpus.samples.get(result["sample"], {})
    keys = {result["sample"]}
    if sample.get("lab"):
        keys.add("lab:" + sample["lab"])
    if sample.get("dataset"):
        keys.add("dataset:" + sample["dataset"])
    panel = result.get("panel")
    if panel:
        keys |= {"dataset:" + side["source"] for side in (panel["x"], panel["y"])}
    return keys


def judge(corpus: Corpus, rules: dict, findings: list[Finding]) -> Judgement:
    results = {rid: _base(corpus, rules, r, findings) for rid, r in corpus.results.items()}
    pending: list[str] = []

    contradictions: dict[str, list[str]] = {}
    for dep in corpus.dependencies:
        if dep["role"] != "contradicts":
            continue
        source, target = dep["from"], dep["to"]
        if source not in corpus.results:
            pending.append(f"{dep['id']}: {source} contradicts {target}, but only a result can move a number.")
            continue
        if target in corpus.results or target in corpus.claims:
            contradictions.setdefault(target, []).append(source)
        elif not corpus.known_study(study_of(target)):
            pending.append(f"{dep['id']}: {source} contradicts {corpus.label(target)}, which isn't in the corpus yet.")
        else:
            pending.append(f"{dep['id']}: points at the whole of {target}; it needs a result or claim id.")

    for rid, judgement in results.items():
        value = judgement.base
        for source in contradictions.get(rid, []):
            other = results[source].base
            judgement.contradicted_by.append((source, other))
            value *= 1 - other
        judgement.final = value

    claims: dict[str, ClaimJudgement] = {}
    visiting: set[str] = set()

    def claim(cid: str) -> ClaimJudgement:
        if cid in claims:
            return claims[cid]
        if cid in visiting:
            raise ValueError(f"claims depend on each other in a loop through {cid}")
        visiting.add(cid)
        data = corpus.claims[cid]
        grouped: dict[str, list[dict]] = {}
        for entry in data["rests_on"]:
            grouped.setdefault(entry.get("route", "main"), []).append(entry)
        routes, read, total, flags = [], 0, 0, []
        for name, entries in grouped.items():
            premises, samples = [], set()
            for entry in entries:
                total += 1
                if "result" in entry and entry["result"] in results:
                    value = results[entry["result"]].final
                    samples |= _sample_keys(corpus, entry["result"])
                    premises.append(Premise("result", entry["result"], entry["role"], value))
                elif "claim" in entry and entry["claim"] in corpus.claims:
                    inner = claim(entry["claim"])
                    samples |= {k for r in inner.routes for k in r.samples}
                    premises.append(Premise("claim", entry["claim"], entry["role"], inner.confidence))
                else:
                    target = entry.get("result") or entry.get("claim") or entry["paper"]
                    premises.append(Premise("paper" if "paper" in entry else "unread", target, entry["role"], None))
                if premises[-1].value is not None:
                    read += 1
            override = rules.get("steps", {}).get(cid, {}).get(name)
            if override:
                step, reason = override["strength"], f"judged: {override['reason']}"
            else:
                roles = sorted({e["role"] for e in entries}, key=lambda r: rules["step_by_role"][r])
                step = min(rules["step_by_role"][r] for r in roles)
                reason = "default for " + " and ".join(roles)
            known = [p.value for p in premises if p.value is not None]
            value = min([step, *known]) if known else None
            routes.append(Route(name, step, reason, premises, value, samples))
        unread = total - read
        if unread:
            flags.append(f"{unread} of {total} premises can't be read yet (papers not in the corpus, "
                         "or claims with nothing under them); the number uses only what can be read.")

        live = [r for r in routes if r.value is not None]
        clusters: list[list[Route]] = []
        for route in live:
            joined = [c for c in clusters if any(route.samples & other.samples for other in c)]
            merged = [route] + [r for c in joined for r in c]
            clusters = [c for c in clusters if c not in joined] + [merged]
        if live:
            confidence = 1 - math.prod(1 - max(r.value for r in c) for c in clusters)
        else:
            confidence = None
        if len(live) > len(clusters):
            flags.append("Some routes share a sample, lab or dataset, so they count once.")
        contradicted = []
        if confidence is not None:
            for source in contradictions.get(cid, []):
                other = results[source].base
                contradicted.append((source, other))
                confidence *= 1 - other
        visiting.discard(cid)
        claims[cid] = ClaimJudgement(
            cid, confidence, routes, [[r.name for r in c] for c in clusters], contradicted, read, total, flags,
        )
        return claims[cid]

    for cid in corpus.claims:
        claim(cid)
    for cid, data in corpus.claims.items():
        for entry in data["rests_on"]:
            if "paper" in entry and corpus.known_study(entry["paper"]):
                pending.append(f"{cid}: rests on {entry['paper']} as a whole, which is in the corpus now; "
                               "point the premise at one of its claims or results so it counts.")
    return Judgement(rules, results, claims, pending)


# --- explaining ----------------------------------------------------------------


def _n(value: float | None) -> str:
    return "unknown" if value is None else f"{value:.2f}"


def describe_steps(j: ResultJudgement) -> str:
    """How a result's base was set, in one line: 'randomised experiment 0.80; 72 people -0.10; ...'."""
    parts = [f"{j.steps[0][0]} {j.steps[0][1]:.2f}"]
    parts += [reason if change == 0 else f"{reason} {change:+.2f}" for reason, change in j.steps[1:]]
    return "; ".join(parts)


def explain_result(corpus: Corpus, j: ResultJudgement, indent: str) -> list[str]:
    lines = [f"{indent}base {j.base:.2f}: {describe_steps(j)}"]
    for flag in j.flags:
        lines.append(f"{indent}note: {flag}")
    if j.contradicted_by:
        sums = " × ".join(f"(1 − {b:.2f})" for _, b in j.contradicted_by)
        who = ", ".join(corpus.label(s) + f" [{s}]" for s, _ in j.contradicted_by)
        lines.append(f"{indent}contradicted by {who}: {j.base:.2f} × {sums} = {j.final:.2f}")
    return lines


def explain(
    corpus: Corpus,
    judgement: Judgement,
    cid: str,
    depth: int = 0,
    max_depth: int = 6,
    findings: list[Finding] | None = None,
) -> list[str]:
    """The chain that sets a claim's confidence, in plain words."""
    pad = "  " * depth
    j = judgement.claims[cid]
    lines = []
    if depth == 0:
        lines.append(f"{cid}: {corpus.claims[cid]['says']}")
        lines.append(f"Confidence {_n(j.confidence)} under rules {judgement.rules['name']}")
        lines.append("")
    many = len(j.routes) > 1
    for route in j.routes:
        title = f"route '{route.name}'" if many else "it rests on"
        lines.append(f"{pad}{title} (step {route.step:.2f}, {route.step_reason}):")
        for p in route.premises:
            name = corpus.label(p.id)
            lines.append(f"{pad}  {p.role} {p.kind} {p.id} \"{name}\": {_n(p.value)}")
            if p.kind == "result":
                lines += explain_result(corpus, judgement.results[p.id], pad + "    ")
            elif p.kind == "claim" and depth < max_depth:
                lines += explain(corpus, judgement, p.id, depth + 2, max_depth)
            elif p.value is None:
                lines.append(f"{pad}    not in the corpus yet, so it can't be counted")
        known = [p.value for p in route.premises if p.value is not None]
        if known:
            inner = ", ".join(f"{v:.2f}" for v in known)
            lines.append(f"{pad}  = lowest of step and premises: min({route.step:.2f}, {inner}) = {route.value:.2f}")
    if len([r for r in j.routes if r.value is not None]) > 1:
        values = " × ".join(
            f"(1 − {max(r.value for r in j.routes if r.name in names and r.value is not None):.2f})"
            for names in j.clusters
        )
        lines.append(f"{pad}independent routes add up: 1 − {values} = {_n(j.confidence)}")
    for source, base in j.contradicted_by:
        lines.append(f"{pad}contradicted by {source} (base {base:.2f}): × (1 − {base:.2f})")
    if depth == 0:
        lines.append("")
        for f in findings or []:
            if f.item == cid and f.status == "flag":
                lines.append(f"Flag ({f.check}): {f.message}")
        for flag in j.flags:
            lines.append(f"Note: {flag}")
    return lines
