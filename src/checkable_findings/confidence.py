"""The judgement layer: confidence under the rulebook (rules/rules.yaml; RULES.md explains it).

1. A finding's base confidence comes from how it was produced: a starting
   value for its design (judged against the question it answers), then steps
   down. Each step is filed under one of GRADE's five reasons for marking
   evidence down: risk of bias, inconsistency, indirectness, imprecision and
   publication bias. A meta-analysis, or a sample that counts trials or papers
   rather than people, is judged by its interval, not its n.
2. A chain is as strong as its weakest link: a route takes the lowest of its
   premises and its own step, and steps down when its evidence is known to be
   narrower than the conclusion (indirectness).
3. Independent routes add up: c = 1 - prod(1 - c_route), but together they
   raise a conclusion at most one step above its strongest route. Routes that
   share a sample, lab or dataset count once (the strongest of them). The
   pooled findings that answer a question count as one more route, or as a
   contradiction.
4. Failures propagate: a contradicting finding multiplies the base by
   (1 - its own confidence after its own contradictions); a retraction sets
   the base near zero. Everything downstream is then recomputed.

Each of these is switched on by its own key in the rule file, so a rule file
of someone's own can leave any of them out.

Every number also says what it couldn't take into account (its coverage):
premises not read yet, and things about the evidence nobody has recorded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import lineup, stats
from .checks import DIMENSIONS as SCOPE_DIMENSIONS
from .checks import SCOPE_ROLES, CheckResult, evidence_scope, forecast_beats_baseline
from .corpus import Corpus, source_of
from .stats import Reported
from .vocab import Vocab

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


def rules_label(rules: dict) -> str:
    """How output names the rules it used: "the Checkable Findings rules of 2026-12-11"."""
    return f"the {rules['name']} rules of {rules['dated']}"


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
    # contradicting findings that count below their starting confidence, and where they started
    contradictors_started_at: dict[str, float] = field(default_factory=dict)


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
    raw: float | None = None  # before the indirectness step
    indirect: list[str] = field(default_factory=list)  # dimensions where its evidence is narrower than the conclusion
    indirect_step: float = 0.0
    question: str | None = None  # set when the route is a question's pooled findings
    unlinked: list[str] = field(default_factory=list)  # dimensions the vocabulary can't relate: flagged, not charged
    exempt: list[str] = field(default_factory=list)  # narrower, but not charged because the conclusion denies


@dataclass
class QuestionJudgement:
    """The findings that answer a question, pooled, with a certainty the GRADE way."""
    id: str
    asks: str
    k: int
    d: float | None
    interval: tuple[float, float] | None
    shows: str | None  # effect or no_reliable_effect
    steps: list[Step]
    certainty: float | None
    samples: set[str]
    findings: list[str]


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
    combined: float | None = None  # after routes add up, before any limit or contradiction
    capped_at: float | None = None  # set when routes would have added up to more than the rules allow
    question: QuestionJudgement | None = None
    stance: str | None = None  # what the conclusion says about its question
    contradictors_started_at: dict[str, float] = field(default_factory=dict)


@dataclass
class Judgement:
    rules: dict
    findings: dict[str, FindingJudgement]
    conclusions: dict[str, ConclusionJudgement]
    pending: list[str]  # links waiting for a source not in the corpus, or for an item id
    questions: dict[str, QuestionJudgement] = field(default_factory=dict)


def _singular(unit: str) -> str:
    """'studies' -> 'study', 'meta-analyses' -> 'meta-analysis', 'papers' -> 'paper', so either form matches."""
    word = unit.strip().lower()
    if word.endswith("yses"):
        return word[:-2] + "is"
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def judged_by_interval(imprecise: dict, unit: str | None) -> bool:
    """A sample of research (studies, papers, trials, effects) is judged by its interval, not by how many."""
    return bool(unit) and _singular(unit) in {_singular(u) for u in imprecise.get("by_interval_for", ())}


def sample_size(imprecise: dict, n: int | None, unit: str | None,
                experimental_unit: dict | None) -> tuple[int | None, str | None]:
    """The n the imprecision rule judges, and what it counts (None when the record doesn't say).

    n counts the experimental units: the things that each got the treatment independently. Usually
    that is what the sample counts (people, when it doesn't say), but when the treatment went to
    groups (fish in tanks, pupils in classrooms) the sample records the groups, and they are counted."""
    if experimental_unit and imprecise.get("n_counts") == "experimental_units":
        return experimental_unit["n"], experimental_unit["unit"]
    return n, unit


def starting_value(rules: dict, kind: str, question: str = "causal") -> tuple[float, str]:
    """Where a design starts, and the words for it. A design is judged against the question: counting how
    often or how much is what an observational study is for, so it needn't start below an experiment
    (GRADE does this for prognosis)."""
    start, words = rules["start_by_design"][kind], DESIGN_WORDS[kind]
    fitted = rules.get("start_by_question", {}).get(question, {})
    if kind in fitted:
        start, words = fitted[kind], f"{words}, the design for a {question} question"
    return start, words


@dataclass(frozen=True)
class Imprecision:
    """What the imprecision rule makes of a sample.

    how: one_case (a case report; its start allows for it), worst_case (animals whose housing isn't reported),
    unjudged (research judged by an interval that isn't there), unknown_n (no n to judge), too_few, too_wide,
    or precise. step: how much comes off (0 or more). n and unit: what was counted."""
    how: str
    step: float
    n: int | None
    unit: str | None
    level: str | None = None


def imprecision(imprecise: dict, kind: str, sample: dict, n: int | None, width: float | None = None,
                panel: bool = False) -> Imprecision:
    """The imprecision rule for one sample (a corpus sample, or anything with the same unit, species and
    experimental_unit fields), its total n and its interval's width when there is one."""
    # A meta-analysis's n counts studies or effects, and a sample of trials, papers or replications
    # is research too: only the interval says how precise it is.
    by_interval = (kind == "meta_analysis" and imprecise.get("pooled_by_interval", False)) or judged_by_interval(
        imprecise, sample.get("unit"))
    # Otherwise n counts the experimental units: people or animals treated one by one, or the tanks,
    # plots or classrooms the treatment went to.
    n, unit = sample_size(imprecise, n, sample.get("unit"), sample.get("experimental_unit"))
    animals = bool(sample.get("species"))
    if unit is None and not by_interval:
        unit = "animals" if animals else "places" if panel else "people"
    # A case report is one case, and its starting value already allows for that.
    if kind in imprecise.get("not_for", ()):
        return Imprecision("one_case", 0.0, n, unit)
    # Animals often share a tank, pen or cage, and then they aren't independent. A sample of animals that
    # doesn't say how they were kept could rest on a handful of tanks, so its imprecision is read as the
    # worst case: never better than reporting a few tanks. It replaces the step its n would get. Research
    # judged by its interval has no n of animals to replace.
    worst = imprecise.get("housing_not_reported")
    if worst and animals and not sample.get("experimental_unit") and not by_interval:
        return Imprecision("worst_case", imprecise[worst]["step"], n, unit, worst)
    if by_interval and width is None:
        return Imprecision("unjudged", 0.0, n, unit)
    if n is None and not by_interval:
        return Imprecision("unknown_n", 0.0, n, unit)
    for level in ("very_small", "small"):
        rule = imprecise[level]
        if not by_interval and n < rule["n_below"]:
            return Imprecision("too_few", rule["step"], n, unit, level)
        if width is not None and width > rule["interval_wider_than"]:
            return Imprecision("too_wide", rule["step"], n, unit, level)
    return Imprecision("precise", 0.0, n, unit)


def _size(n: int, unit: str | None) -> str:
    return f"{n} {unit}" if unit else f"n = {n}"


def _total_n(corpus: Corpus, finding: dict) -> int:
    groups = finding.get("groups") or {}
    return sum(g["n"] for g in groups.values()) if groups else corpus.samples[finding["sample"]]["n"]


def _interval_width(finding: dict, measures=("cohens_d",)) -> float | None:
    est = finding.get("estimate") or {}
    if est.get("measure") not in measures:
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
    start, words = starting_value(rules, kind, design.get("question", "causal"))
    steps = [Step(words, start, "start")]
    flags: list[str] = []
    imprecise = rules["imprecision"]
    width = _interval_width(finding, imprecise.get("measures", ("cohens_d",)))
    got = imprecision(imprecise, kind, corpus.samples[finding["sample"]], _total_n(corpus, finding), width,
                      panel=bool(finding.get("panel")))
    size = _size(got.n, got.unit)
    if got.how == "one_case":
        steps.append(Step("one case, which the starting value already allows for", 0.0, "imprecision"))
    elif got.how == "worst_case":
        steps.append(Step(f"housing not reported, so read as the worst case: a {got.level.replace('_', ' ')} sample "
                          f"({size})", -got.step, "imprecision"))
        flags.append("Housing not reported: the source doesn't say whether the animals were treated one by one or "
                     "shared tanks, pens or cages, so n may count animals that weren't treated independently.")
    elif got.how == "unjudged":
        steps.append(Step(f"{size} but no interval, so precision isn't judged", 0.0, "imprecision"))
    elif got.how in ("too_few", "too_wide"):
        why = size if got.how == "too_few" else f"95% interval {width:.2f} wide"
        steps.append(Step(f"imprecise ({why})", -got.step, "imprecision"))
    else:  # precise (a finding always has an n, so never unknown_n)
        steps.append(Step(size + (f", interval {width:.2f} wide" if width else "") + ": precise enough",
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
    coverage = _coverage(corpus, finding)
    if got.how == "unjudged":
        coverage.insert(0, "imprecision: no interval to judge it by")
    return FindingJudgement(fid, steps, base, flags=flags, coverage=coverage)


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


def _shows(interval: tuple[float, float]) -> str:
    """What a pooled interval shows about the question: an effect the way the hypothesis predicts, or not."""
    return "effect" if interval[0] > 0 else "no_reliable_effect"


def _question(corpus: Corpus, rules: dict, qid: str) -> QuestionJudgement:
    """Pool the findings that answer a question and rate the pool, the way GRADE rates a body of evidence:
    start where its findings' design starts, then step down for each reason that applies."""
    question = lineup.load_question(corpus.root, qid)
    found = lineup.line_up(corpus, question)
    if not found.pool:
        return QuestionJudgement(qid, question["asks"], 0, None, None, None, [], None, set(), [])
    cfg, pool, entries = rules["questions"], found.pool, found.entries
    weights = pool.weights
    lowest = min(entries, key=lambda e: rules["start_by_design"][e.design]).design
    steps = [Step(f"{pool.k} findings pooled, the weakest design a {DESIGN_WORDS[lowest]}",
                  rules["start_by_design"][lowest], "start")]
    loose = sum(w for e, w in zip(entries, weights, strict=True) if e.preregistered is not True)
    rule = cfg["not_preregistered_share"]
    steps.append(Step(f"{loose:.0%} of the weight not preregistered", -rule["step"] if loose > rule["over"] else 0.0,
                      "risk_of_bias"))
    rule = cfg["inconsistency"]
    if pool.k > 1:
        steps.append(Step(f"I² = {pool.i2:.0%}", -rule["step"] if pool.i2 > rule["i2_over"] else 0.0, "inconsistency"))
    rule = cfg["indirect_share"]
    mapped = sum(w for e, w in zip(entries, weights, strict=True) if e.mapped < 1)
    steps.append(Step(f"{mapped:.0%} of the weight lines up only through a mapping held below 1",
                      -rule["step"] if mapped > rule["over"] else 0.0, "indirectness"))
    rule = cfg["imprecision"]
    lo, hi = pool.interval
    small = rule["smallest_effect"]
    if hi - lo > rule["wider_than"]:
        steps.append(Step(f"pooled interval {hi - lo:.2f} wide", -rule["wide_step"], "imprecision"))
    elif -small < lo and hi < small:
        steps.append(Step(f"pooled interval {lo:+.2f} to {hi:+.2f} rules out an effect of {small} either way", 0.0,
                          "imprecision"))
    elif lo >= small or hi <= -small:
        steps.append(Step(f"pooled interval {lo:+.2f} to {hi:+.2f} is beyond {small} throughout", 0.0, "imprecision"))
    else:
        steps.append(Step(f"pooled interval {lo:+.2f} to {hi:+.2f} takes in both a trivial effect and one of {small}",
                          -rule["crosses_step"], "imprecision"))
    if (question.get("search") or {}).get("kind") == "systematic":
        steps.append(Step("gathered by a systematic search", 0.0, "publication_bias"))
    else:
        steps.append(Step("papers chosen by hand, not by a systematic search", -cfg["not_systematic"],
                          "publication_bias"))
    certainty = max(rules["floor"], round(sum(st.change for st in steps), 10))
    samples = set().union(*(_sample_keys(corpus, e.id) for e in entries))
    return QuestionJudgement(qid, question["asks"], pool.k, pool.estimate, pool.interval, _shows(pool.interval),
                             steps, certainty, samples, [e.id for e in entries])


def _indirect(vocab: Vocab, scope: dict, evidence: list[dict]) -> tuple[list[str], list[str]]:
    """Where none of a route's evidence is as broad as the conclusion: (the dimensions where it is known to be
    narrower, 'population (narrower)'; the dimensions the vocabulary has no link for, 'population').
    Only the first are charged. A missing link is an unknown, not known indirectness: it stays a flag."""
    narrower, unlinked = [], []
    for dim in SCOPE_DIMENSIONS:
        measured = [e[dim] for e in evidence if dim in e]
        if dim not in scope or not measured:
            continue
        relations = [vocab.relate(scope[dim], m).kind for m in measured]
        if not any(kind in ("same", "narrower") for kind in relations):
            (narrower if "broader" in relations else unlinked).append(
                f"{dim} (narrower)" if "broader" in relations else dim)
    return narrower, unlinked


def denies(conclusion: dict) -> bool:
    """Says something is not so: `denies: true`, or an answer to a question with no_reliable_effect."""
    return bool(conclusion.get("denies")) or (conclusion.get("answers") or {}).get("stance") == "no_reliable_effect"


def _contradiction_order(findings: dict, contradictions: dict[str, list[str]]) -> list[set[str]]:
    """The findings in groups, each group after the findings that contradict it.

    A group of more than one is a loop: findings that contradict each other, directly or through others
    (a strongly connected component, found with Tarjan's algorithm).
    """
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    order: list[set[str]] = []

    def visit(fid: str) -> None:
        index[fid] = low[fid] = len(index)
        stack.append(fid)
        on_stack.add(fid)
        for source in contradictions.get(fid, []):
            if source not in index:
                visit(source)
                low[fid] = min(low[fid], low[source])
            elif source in on_stack:
                low[fid] = min(low[fid], index[source])
        if low[fid] == index[fid]:
            group: set[str] = set()
            while True:
                member = stack.pop()
                on_stack.discard(member)
                group.add(member)
                if member == fid:
                    break
            order.append(group)

    for fid in findings:
        if fid not in index:
            visit(fid)
    return order


def judge(corpus: Corpus, rules: dict, check_results: list[CheckResult]) -> Judgement:
    retracted = _retracted(corpus)
    findings = {fid: _base(corpus, rules, f, check_results, retracted) for fid, f in corpus.findings.items()}
    contradictions, pending = _contradictions(corpus, rules)

    at_current = rules.get("contradicting_findings_count_at", "start") == "current"
    for group in _contradiction_order(findings, contradictions) if at_current else [{fid} for fid in findings]:
        for fid in group:
            judgement = findings[fid]
            value = judgement.base
            for source in contradictions.get(fid, []):
                # A contradictor outside this loop is already settled; inside it, it counts at its start.
                other = findings[source].final if at_current and source not in group else findings[source].base
                if other != findings[source].base:
                    judgement.contradictors_started_at[source] = findings[source].base
                judgement.contradicted_by.append((source, other))
                value *= 1 - other
            judgement.final = value
            if len(group) > 1:
                others = ", ".join(sorted(group - {fid}))
                judgement.flags.append(f"It and {others} contradict each other in a loop, so each counts at its "
                                       "starting confidence against the others.")

    conclusions: dict[str, ConclusionJudgement] = {}
    visiting: set[str] = set()
    vocab = Vocab(corpus)
    questions: dict[str, QuestionJudgement] = {}

    def question(qid: str) -> QuestionJudgement:
        if qid not in questions:
            questions[qid] = _question(corpus, rules, qid)
        return questions[qid]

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
                roles = sorted({e.role for e in entries}, key=lambda r: (rules["step_by_role"][r], r))
                step = min(rules["step_by_role"][r] for r in roles)
                reason = "default for " + " and ".join(roles)
            known = [p.value for p in premises if p.value is not None]
            raw = min([step, *known]) if known else None
            indirect, indirect_step, unlinked, exempt = [], 0.0, [], []
            scope = corpus.conclusions[cid].get("scope") or {}
            if "indirectness" in rules and raw is not None and scope:
                evidence = [evidence_scope(corpus, e.id) for e in entries if e.role in SCOPE_ROLES]
                indirect, unlinked = _indirect(vocab, scope, evidence)
                if indirect and denies(corpus.conclusions[cid]):
                    indirect, exempt = [], indirect
                if indirect:
                    indirect_step = rules["indirectness"]["one" if len(indirect) == 1 else "two_or_more"]
            value = raw
            if indirect_step:  # the floor only stops this step going below it; it never lifts a lower value
                value = min(raw, max(rules["floor"], round(raw - indirect_step, 10)))
            routes.append(Route(name, step, reason, premises, value, samples, raw, indirect, indirect_step,
                                unlinked=unlinked, exempt=exempt))
        if unread:
            flags.append(f"{len(unread)} of {total} premises can't be read yet (papers not in the corpus, "
                         "or conclusions with nothing under them); the number uses only what can be read.")
        answers = corpus.conclusions[cid].get("answers")
        asked = question(answers["question"]) if answers and "questions" in rules else None
        agrees = asked is not None and asked.certainty is not None and asked.shows == answers["stance"]
        if agrees:
            routes.append(Route(f"question {asked.id}", 1.0, "the pooled findings that answer it agree", [],
                                asked.certainty, set(asked.samples), asked.certainty, question=asked.id))

        live = [r for r in routes if r.value is not None]
        clusters: list[list[Route]] = []
        for route in live:
            joined = [c for c in clusters if any(route.samples & other.samples for other in c)]
            merged = [route] + [r for c in joined for r in c]
            clusters = [c for c in clusters if c not in joined] + [merged]
        confidence = 1 - math.prod(1 - max(r.value for r in c) for c in clusters) if live else None
        combined, capped_at = confidence, None
        if len(live) > len(clusters):
            flags.append("Some routes share a sample, lab or dataset, so they count once.")
        limit = rules.get("routes_add_up_to")
        if confidence is not None and limit is not None:
            ceiling = round(max(r.value for r in live) + limit, 10)
            if confidence > ceiling:
                confidence = capped_at = ceiling
        contradicted, started_at = [], {}
        if confidence is not None:
            for source in contradictions.get(cid, []):
                other = findings[source].final if at_current else findings[source].base
                if other != findings[source].base:
                    started_at[source] = findings[source].base
                contradicted.append((source, other))
                confidence *= 1 - other
            if asked is not None and asked.certainty is not None and not agrees:
                confidence *= 1 - asked.certainty
        coverage = [f"not read yet: {corpus.label(u)} [{u}]" if corpus.label(u) != u else f"not read yet: {u}"
                    for u in unread]
        if asked is not None and asked.certainty is None:
            coverage.append(f"question {asked.id}: no findings line up yet")
        visiting.discard(cid)
        conclusions[cid] = ConclusionJudgement(
            cid, confidence, routes, [[r.name for r in c] for c in clusters], contradicted, read, total, flags,
            coverage, combined, capped_at, asked, answers["stance"] if asked is not None else None, started_at,
        )
        return conclusions[cid]

    for cid in corpus.conclusions:
        conclusion(cid)
    for cid in corpus.conclusions:
        for premise in corpus.premises(cid):
            if premise.kind == "source" and corpus.known_source(premise.id):
                pending.append(f"{cid}: rests on {premise.id} as a whole, which is in the corpus now; "
                               f"point link {premise.link} at one of its conclusions or findings so it counts.")
    return Judgement(rules, findings, conclusions, pending, questions)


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
        lines += [f"{indent}  {s} counts at {b:.2f}, after its own contradiction (it started at "
                  f"{j.contradictors_started_at[s]:.2f})" for s, b in j.contradicted_by if s in j.contradictors_started_at]
    return lines


_STANCE = {"effect": "the effect is real", "no_reliable_effect": "no reliable effect"}


def _explain_question(q: QuestionJudgement, pad: str, title: str | None) -> list[str]:
    """The pooled findings that answer a question, and how sure the pool is."""
    lo, hi = q.interval
    lines = [f"{pad}{title}: the question it answers, \"{q.asks}\"" if title else f"{pad}question: \"{q.asks}\""]
    lines.append(f"{pad}  {q.k} findings pool to d = {q.d:+.2f} [{lo:+.2f}, {hi:+.2f}]: {_STANCE[q.shows]} "
                 f"(`checkable lineup --question {q.id}`)")
    parts = [f"{q.steps[0].reason} {q.steps[0].change:.2f}"]
    parts += [st.reason if st.change == 0 else f"{st.reason} {st.change:+.2f}" for st in q.steps[1:]]
    lines.append(f"{pad}  certainty {q.certainty:.2f}: " + "; ".join(parts))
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
        lines.append(f"Confidence {_n(j.confidence)} under {rules_label(judgement.rules)}")
        lines.append("")
    many = len(j.routes) > 1
    for route in j.routes:
        title = f"route '{route.name}'" if many else "it rests on"
        if route.question:
            lines += _explain_question(j.question, pad, title)
            continue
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
            raw = route.value if route.raw is None else route.raw
            lines.append(f"{pad}  = lowest of step and premises: min({route.step:.2f}, {inner}) = {raw:.2f}")
        if route.indirect:
            lines.append(f"{pad}  indirect: its evidence doesn't cover the conclusion's {', '.join(route.indirect)}: "
                         f"−{route.indirect_step:.2f} = {route.value:.2f}")
        if route.exempt:
            lines.append(f"{pad}  its evidence is narrower ({', '.join(route.exempt)}), but the conclusion denies "
                         "something, so indirectness isn't charged")
        if route.unlinked:
            lines.append(f"{pad}  the vocabulary has no link between the conclusion's {', '.join(route.unlinked)} and "
                         "its evidence's: a flag, not a step")
    live = [r for r in j.routes if r.value is not None]
    if len(live) > 1 and len(j.clusters) == 1:
        lines.append(f"{pad}the routes share samples, labs or datasets, so they count once: the strongest, "
                     f"{_n(j.combined)}")
    elif len(live) > 1:
        values = " × ".join(
            f"(1 − {max(r.value for r in j.routes if r.name in names and r.value is not None):.2f})"
            for names in j.clusters
        )
        lines.append(f"{pad}independent routes add up: 1 − {values} = {_n(j.combined)}")
    if j.capped_at is not None:
        strongest = max(r.value for r in live)
        lines.append(f"{pad}but routes add at most {j.capped_at - strongest:.2f} above the strongest "
                     f"({strongest:.2f}): {j.capped_at:.2f}")
    for source, base in j.contradicted_by:
        if source in j.contradictors_started_at:
            lines.append(f"{pad}contradicted by {source} ({base:.2f} after its own contradiction; it started at "
                         f"{j.contradictors_started_at[source]:.2f}): × (1 − {base:.2f})")
        else:
            lines.append(f"{pad}contradicted by {source} (base {base:.2f}): × (1 − {base:.2f})")
    q = j.question
    if q is not None and q.certainty is not None and q.shows != j.stance:
        lines.append(f"{pad}it says {_STANCE[j.stance]}, but the findings that answer the question show "
                     f"{_STANCE[q.shows]}:")
        lines += _explain_question(q, pad + "  ", None)
        lines.append(f"{pad}  × (1 − {q.certainty:.2f})")
    if j.contradicted_by or (q is not None and q.certainty is not None and q.shows != j.stance):
        lines.append(f"{pad}= {_n(j.confidence)}")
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
