"""The judgement layer: confidence under a named rule set.

Rules (version 0, see RULES.md):
1. A finding's base confidence comes from how it was produced: start by
   design, then step down. Each step is filed under one of GRADE's five
   reasons for marking evidence down: risk of bias, inconsistency,
   indirectness, imprecision and publication bias.
2. A chain is as strong as its weakest link: a route takes the lowest of its
   premises and its own step.
3. Independent routes add up: c = 1 - prod(1 - c_route). Routes that share a
   sample, lab or dataset count once (the strongest of them).
4. Failures propagate: a contradicting finding multiplies the base by
   (1 - its own base); a retraction sets the base near zero. Everything
   downstream is then recomputed.

Every number also says what it couldn't take into account (its coverage):
premises not read yet, and things about the evidence nobody has recorded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import stats
from .checks import CheckResult, forecast_beats_baseline
from .corpus import Corpus, source_of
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

# What each step is filed under. "start" is the design's starting value; "retraction" is outside GRADE.
GRADE_WORDS = {
    "start": "starting point",
    "risk_of_bias": "risk of bias",
    "inconsistency": "inconsistency",
    "indirectness": "indirectness",
    "imprecision": "imprecision",
    "publication_bias": "publication bias",
    "retraction": "retraction",
}
ROB_ORDER = ["low", "no_information", "some_concerns", "moderate", "high", "serious", "critical"]
ROB_DOMAIN_WORDS = {
    "randomisation": "randomisation", "deviations": "deviations from the intended intervention",
    "missing_data": "missing outcome data", "measurement": "measurement of the outcome",
    "reported_result": "selection of the reported result", "confounding": "confounding",
    "selection": "selection of participants", "classification": "classification of the intervention",
}
ROB_DOMAINS = {
    "rob2": ["randomisation", "deviations", "missing_data", "measurement", "reported_result"],
    "robins-i": ["confounding", "selection", "classification", "deviations", "missing_data", "measurement",
                 "reported_result"],
}
DECLARED = ("funding", "conflicts", "data", "code")


@dataclass
class Step:
    reason: str
    change: float
    grade: str


@dataclass
class FindingJudgement:
    id: str
    steps: list[Step]  # the first is the starting value
    base: float
    contradicted_by: list[tuple[str, float]] = field(default_factory=list)
    final: float = 0.0
    flags: list[str] = field(default_factory=list)
    coverage: list[str] = field(default_factory=list)  # what wasn't known


@dataclass
class Premise:
    kind: str  # finding, conclusion, source, unread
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
class ConclusionJudgement:
    id: str
    confidence: float | None
    routes: list[Route]
    clusters: list[list[str]]
    contradicted_by: list[tuple[str, float]]
    read: int
    total: int
    flags: list[str] = field(default_factory=list)
    coverage: list[str] = field(default_factory=list)  # premises not read


@dataclass
class Judgement:
    rules: dict
    findings: dict[str, FindingJudgement]
    conclusions: dict[str, ConclusionJudgement]
    pending: list[str]  # links waiting for a source not in the corpus, or for an item id


def _total_n(corpus: Corpus, finding: dict) -> int:
    groups = finding.get("groups") or {}
    return sum(g["n"] for g in groups.values()) if groups else corpus.samples[finding["sample"]]["n"]


def _interval_width(finding: dict) -> float | None:
    est = finding.get("estimate") or {}
    if est.get("measure") != "cohens_d":
        return None
    if "interval" in est:
        lo, hi = (Reported.parse(v).value for v in est["interval"])
        return hi - lo
    groups = list((finding.get("groups") or {}).values())
    if len(groups) != 2:
        return None
    lo, hi = stats.interval_of_d(Reported.parse(est["value"]).value, groups[0]["n"], groups[1]["n"])
    return hi - lo


def _retracted(corpus: Corpus) -> dict[str, str]:
    """Sources and findings a notice retracts: id -> the notice link's id."""
    return {link["to"]: link["id"] for link in corpus.links if link["role"] == "retracts"}


def _base(corpus: Corpus, rules: dict, finding: dict, check_results: list[CheckResult],
          retracted: dict[str, str]) -> FindingJudgement:
    fid, design = finding["id"], finding["design"]
    kind, prereg = design["kind"], design["preregistered"]
    if kind not in rules["start_by_design"]:
        raise ValueError(f"rules {rules['name']} give no starting value for {kind} ({fid})")
    start = rules["start_by_design"][kind]
    steps = [Step(DESIGN_WORDS[kind], start, "start")]
    flags: list[str] = []
    n, width = _total_n(corpus, finding), _interval_width(finding)
    unit = "places" if finding.get("panel") else "people"
    imprecise = rules["imprecision"]
    for level in ("very_small", "small"):
        rule = imprecise[level]
        too_few = n < rule["n_below"]
        too_wide = width is not None and width > rule["interval_wider_than"]
        if too_few or too_wide:
            why = f"{n} {unit}" if too_few else f"95% interval {width:.2f} wide"
            steps.append(Step(f"imprecise ({why})", -rule["step"], "imprecision"))
            break
    else:
        steps.append(Step(f"{n} {unit}" + (f", interval {width:.2f} wide" if width else "") + ": precise enough",
                          0.0, "imprecision"))
    if prereg is True:
        steps.append(Step("preregistered", 0.0, "risk_of_bias"))
    else:
        word = "unclear if preregistered" if prereg == "unclear" else "not preregistered"
        steps.append(Step(word, -rules["not_preregistered"], "risk_of_bias"))
        if prereg == "unclear":
            flags.append("The paper doesn't say whether this analysis was planned; counted as not preregistered.")
    if any(r.item == fid and r.status == "decision_error" for r in check_results):
        steps.append(Step("a reported p doesn't recompute and the conclusion changes", -rules["decision_error"],
                          "risk_of_bias"))
    steps += _risk_of_bias_steps(rules, design)
    steps += _declared_steps(rules, corpus.extracted[source_of(fid)].get("declared") or {})
    if finding.get("panel"):
        panel_steps, panel_flags = _panel_steps(rules, finding)
        steps += panel_steps
        flags += panel_flags
    base = max(rules["floor"], round(sum(s.change for s in steps), 10))
    notice = retracted.get(fid) or retracted.get(source_of(fid))
    if notice:
        steps.append(Step(f"retracted ({notice})", rules["retracted"] - base, "retraction"))
        base = rules["retracted"]
    if finding.get("authors_caveat"):
        flags.append(f"The authors themselves doubt it: {finding['authors_caveat']}")
    return FindingJudgement(fid, steps, base, flags=flags, coverage=_coverage(corpus, finding))


def _risk_of_bias_steps(rules: dict, design: dict) -> list[Step]:
    """One step for the worst risk-of-bias domain. 'Selection of the reported result' is left to the
    preregistration step when that already applies, so the same worry isn't counted twice."""
    rob = design.get("risk_of_bias")
    cost = rules.get("risk_of_bias", {})
    if not rob or not cost:
        return []
    domains = dict(rob["domains"])
    if design["preregistered"] is not True:
        domains.pop("reported_result", None)
    if not domains:
        return []
    name, worst = max(domains.items(), key=lambda kv: ROB_ORDER.index(kv[1]["judgement"]))
    level = worst["judgement"]
    words = f"{level.replace('_', ' ')} risk of bias ({ROB_DOMAIN_WORDS[name]})"
    return [Step(words, -cost.get(level, 0.0), "risk_of_bias")] if cost.get(level) else []


def _declared_steps(rules: dict, declared: dict) -> list[Step]:
    out = []
    for name, by_status in rules.get("declared", {}).items():
        status = (declared.get(name) or {}).get("status")
        if status and by_status.get(status):
            out.append(Step(f"{name}: {status.replace('_', ' ')}", -by_status[status], "risk_of_bias"))
    return out


def _coverage(corpus: Corpus, finding: dict) -> list[str]:
    """What nobody has recorded about how this finding was produced."""
    design = finding["design"]
    out = []
    rob = design.get("risk_of_bias")
    if not rob:
        out.append("risk of bias: not assessed")
    else:
        missing = [ROB_DOMAIN_WORDS[d] for d in ROB_DOMAINS[rob["tool"]]
                   if rob["domains"].get(d, {}).get("judgement", "no_information") == "no_information"]
        if missing:
            out.append("risk of bias: no information on " + ", ".join(missing))
    if design["preregistered"] == "unclear":
        out.append("preregistration: not stated")
    declared = corpus.extracted[source_of(finding["id"])].get("declared") or {}
    for name in DECLARED:
        status = (declared.get(name) or {}).get("status")
        if status is None:
            out.append(f"{name}: not recorded")
        elif status == "not_stated":
            out.append(f"{name}: not stated by the source")
    if "analyses_tried" not in design:
        out.append("analyses tried: not known")
    out.append("publication bias: not assessed under these rules")
    return out


def _panel_steps(rules: dict, finding: dict) -> tuple[list[Step], list[str]]:
    """A panel finding's own checks, each shown as a step (zero when it passes)."""
    panel = finding["panel"]
    cost, flag_cost = rules.get("panel_checks", {}), rules.get("panel_flags", {})
    steps, flags = [], []
    checks = panel.get("checks")
    if checks:
        r = Reported.parse(finding["estimate"]["value"]).value
        placebo = checks["placebo"]
        if placebo.get("computed") is False:
            steps.append(Step(f"placebo not run ({placebo['why']})", -cost.get("placebo_not_run", 0.0), "risk_of_bias"))
        elif abs(r) >= 2 * placebo["r_max"]:
            steps.append(Step(f"at least twice the placebo ({abs(r):.2f} vs {placebo['r_max']:.2f})", 0.0,
                              "risk_of_bias"))
        else:
            steps.append(Step(f"not twice the placebo ({abs(r):.2f} vs {placebo['r_max']:.2f})",
                              -cost.get("placebo_failed", 0.0), "risk_of_bias"))
        halves = checks["halves"]
        if halves.get("computed") is False:
            steps.append(Step(f"halves not checked ({halves['why']})", -cost.get("halves_not_run", 0.0),
                              "inconsistency"))
        elif (halves["r_early"] > 0) == (halves["r_late"] > 0):
            steps.append(Step(f"same direction early and late ({halves['r_early']:.2f}, {halves['r_late']:.2f})",
                              0.0, "inconsistency"))
        else:
            steps.append(Step(f"flips between early and late ({halves['r_early']:.2f}, {halves['r_late']:.2f})",
                              -cost.get("halves_disagree", 0.0), "inconsistency"))
        control = checks.get("control")
        if control:
            names = ", ".join(s["series"] for s in control["series"])
            steps.append(Step(f"removing {names} leaves r = {control['r_after']:.2f}", 0.0, "risk_of_bias"))
            if r and control["r_after"] / r < 0.5:
                flags.append(f"Removing {names} leaves less than half the link: a shared cause may explain most of it.")
    forecast = panel.get("forecast")
    if forecast:
        shown = f"{forecast['gain_median']:+.1%} error, better in {forecast['places_improved']:.0%} of places"
        if forecast_beats_baseline(forecast):
            steps.append(Step(f"beats the baseline forecast ({shown})", 0.0, "imprecision"))
        else:
            steps.append(Step(f"doesn't reliably beat the baseline forecast ({shown})",
                              -cost.get("forecast_not_better", 0.0), "imprecision"))
        if forecast["scored_on"] == "held_out":
            flags.append("Scored on the places that also confirmed the link; new places would be a harder test.")
    for flag in panel.get("flags", []):
        kind = flag["kind"]
        words = kind.replace("_", " ")
        if flag_cost.get(kind):
            steps.append(Step(f"flagged: {words}", -flag_cost[kind], "risk_of_bias"))
        else:
            flags.append(f"Flagged by the tool that found it: {words}" + (f" ({flag['note']})" if flag.get("note") else "") + ".")
    return steps, flags


def _sample_keys(corpus: Corpus, finding_id: str) -> set[str]:
    """What a finding shares with others: its sample, lab and datasets. Routes that share any count once."""
    finding = corpus.findings[finding_id]
    sample = corpus.samples.get(finding["sample"], {})
    keys = {"sample:" + sid for sid in corpus.people(finding["sample"])}
    if sample.get("lab"):
        keys.add("lab:" + sample["lab"])
    if sample.get("dataset"):
        keys.add("dataset:" + sample["dataset"])
    panel = finding.get("panel")
    if panel:
        keys |= {"dataset:" + side["source"] for side in (panel["x"], panel["y"])}
    return keys


def _contradictions(corpus: Corpus, rules: dict) -> tuple[dict[str, list[str]], list[str]]:
    """target -> the findings that contradict it, and the links that can't count yet."""
    out: dict[str, list[str]] = {}
    pending: list[str] = []
    for link in corpus.links:
        failed_repeat = (link["role"] == "replicates" and link.get("verdict") == "did_not_hold"
                         and rules.get("replication_not_held", True))
        if link["role"] != "contradicts" and not failed_repeat:
            continue
        what = "contradicts" if link["role"] == "contradicts" else "failed to replicate"
        source, target = link["from"], link["to"]
        if source not in corpus.findings:
            pending.append(f"{link['id']}: {source} {what} {target}, but only a finding can move a number.")
            continue
        if target in corpus.findings or target in corpus.conclusions:
            out.setdefault(target, []).append(source)
        elif not corpus.known_source(source_of(target)):
            pending.append(f"{link['id']}: {source} {what} {corpus.label(target)}, which isn't in the corpus yet.")
        else:
            pending.append(f"{link['id']}: points at the whole of {target}; it needs a finding or conclusion id.")
    return out, pending


def judge(corpus: Corpus, rules: dict, check_results: list[CheckResult]) -> Judgement:
    retracted = _retracted(corpus)
    findings = {fid: _base(corpus, rules, f, check_results, retracted) for fid, f in corpus.findings.items()}
    contradictions, pending = _contradictions(corpus, rules)

    for fid, judgement in findings.items():
        value = judgement.base
        for source in contradictions.get(fid, []):
            other = findings[source].base
            judgement.contradicted_by.append((source, other))
            value *= 1 - other
        judgement.final = value

    conclusions: dict[str, ConclusionJudgement] = {}
    visiting: set[str] = set()

    def conclusion(cid: str) -> ConclusionJudgement:
        if cid in conclusions:
            return conclusions[cid]
        if cid in visiting:
            raise ValueError(f"conclusions depend on each other in a loop through {cid}")
        visiting.add(cid)
        grouped: dict[str, list] = {}
        for premise in corpus.premises(cid):
            grouped.setdefault(premise.route, []).append(premise)
        routes, read, total, flags, unread = [], 0, 0, [], []
        for name, entries in grouped.items():
            premises, samples = [], set()
            for entry in entries:
                total += 1
                if entry.kind == "finding":
                    value = findings[entry.id].final
                    samples |= _sample_keys(corpus, entry.id)
                    premises.append(Premise("finding", entry.id, entry.role, value))
                elif entry.kind == "conclusion":
                    inner = conclusion(entry.id)
                    samples |= {k for r in inner.routes for k in r.samples}
                    premises.append(Premise("conclusion", entry.id, entry.role, inner.confidence))
                else:
                    premises.append(Premise(entry.kind, entry.id, entry.role, None))
                if premises[-1].value is not None:
                    read += 1
                else:
                    unread.append(entry.id)
            override = rules.get("steps", {}).get(cid, {}).get(name)
            if override:
                step, reason = override["strength"], f"judged: {override['reason']}"
            else:
                roles = sorted({e.role for e in entries}, key=lambda r: rules["step_by_role"][r])
                step = min(rules["step_by_role"][r] for r in roles)
                reason = "default for " + " and ".join(roles)
            known = [p.value for p in premises if p.value is not None]
            value = min([step, *known]) if known else None
            routes.append(Route(name, step, reason, premises, value, samples))
        if unread:
            flags.append(f"{len(unread)} of {total} premises can't be read yet (papers not in the corpus, "
                         "or conclusions with nothing under them); the number uses only what can be read.")

        live = [r for r in routes if r.value is not None]
        clusters: list[list[Route]] = []
        for route in live:
            joined = [c for c in clusters if any(route.samples & other.samples for other in c)]
            merged = [route] + [r for c in joined for r in c]
            clusters = [c for c in clusters if c not in joined] + [merged]
        confidence = 1 - math.prod(1 - max(r.value for r in c) for c in clusters) if live else None
        if len(live) > len(clusters):
            flags.append("Some routes share a sample, lab or dataset, so they count once.")
        contradicted = []
        if confidence is not None:
            for source in contradictions.get(cid, []):
                other = findings[source].base
                contradicted.append((source, other))
                confidence *= 1 - other
        visiting.discard(cid)
        conclusions[cid] = ConclusionJudgement(
            cid, confidence, routes, [[r.name for r in c] for c in clusters], contradicted, read, total, flags,
            [f"not read yet: {corpus.label(u)} [{u}]" if corpus.label(u) != u else f"not read yet: {u}"
             for u in unread],
        )
        return conclusions[cid]

    for cid in corpus.conclusions:
        conclusion(cid)
    for cid in corpus.conclusions:
        for premise in corpus.premises(cid):
            if premise.kind == "source" and corpus.known_source(premise.id):
                pending.append(f"{cid}: rests on {premise.id} as a whole, which is in the corpus now; "
                               f"point link {premise.link} at one of its conclusions or findings so it counts.")
    return Judgement(rules, findings, conclusions, pending)


# --- explaining ----------------------------------------------------------------


def _n(value: float | None) -> str:
    return "unknown" if value is None else f"{value:.2f}"


def describe_steps(j: FindingJudgement) -> str:
    """How a finding's base was set, in one line: 'randomised experiment 0.80; 72 people -0.10; ...'."""
    parts = [f"{j.steps[0].reason} {j.steps[0].change:.2f}"]
    parts += [s.reason if s.change == 0 else f"{s.reason} {s.change:+.2f}" for s in j.steps[1:]]
    return "; ".join(parts)


def describe_by_grade(j: FindingJudgement) -> list[str]:
    """The same steps, filed under GRADE's reasons: 'imprecision: 200 people: precise enough'."""
    lines = [f"starting point: {j.steps[0].reason} {j.steps[0].change:.2f}"]
    for grade, words in GRADE_WORDS.items():
        if grade == "start":
            continue
        steps = [s for s in j.steps[1:] if s.grade == grade]
        if grade == "inconsistency" and j.contradicted_by:
            steps += [Step(f"contradicted by {source} (× (1 − {b:.2f}))", 0.0, grade) for source, b in j.contradicted_by]
        if steps:
            lines.append(f"{words}: " + "; ".join(s.reason if s.change == 0 else f"{s.reason} {s.change:+.2f}"
                                                 for s in steps))
    return lines


def explain_finding(corpus: Corpus, j: FindingJudgement, indent: str) -> list[str]:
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
    check_results: list[CheckResult] | None = None,
) -> list[str]:
    """The chain that sets a conclusion's confidence, in plain words."""
    pad = "  " * depth
    j = judgement.conclusions[cid]
    lines = []
    if depth == 0:
        lines.append(f"{cid}: {corpus.conclusions[cid]['says']}")
        lines.append(f"Confidence {_n(j.confidence)} under rules {judgement.rules['name']}")
        lines.append("")
    many = len(j.routes) > 1
    for route in j.routes:
        title = f"route '{route.name}'" if many else "it rests on"
        lines.append(f"{pad}{title} (step {route.step:.2f}, {route.step_reason}):")
        for p in route.premises:
            name = corpus.label(p.id)
            lines.append(f"{pad}  {p.role} {p.kind} {p.id} \"{name}\": {_n(p.value)}")
            if p.kind == "finding":
                lines += explain_finding(corpus, judgement.findings[p.id], pad + "    ")
            elif p.kind == "conclusion" and depth < max_depth:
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
        for r in check_results or []:
            if r.item == cid and r.status == "flag":
                lines.append(f"Flag ({r.check}): {r.message}")
        for flag in j.flags:
            lines.append(f"Note: {flag}")
        if j.coverage:
            lines.append("Coverage: " + "; ".join(j.coverage) + ".")
    return lines
