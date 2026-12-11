"""The checker: recompute what a source reports and say where the numbers disagree.

Every check works with ranges, because papers print rounded numbers. A check
result is about the source; a problem (in corpus.problems) is about our own
files, such as a quote that isn't in the source.
"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from . import stats
from .corpus import Chart, Corpus, source_of
from .stats import Reported
from .vocab import Vocab

ORDER = {"decision_error": 0, "inconsistent": 1, "flag": 2, "note": 3, "ok": 4}


@dataclass
class CheckResult:
    """What one check found about one item."""

    item: str
    check: str
    status: str  # ok, note, flag, inconsistent, decision_error
    message: str

    def as_dict(self) -> dict:
        return asdict(self)


def _fmt(x: float, places: int = 3) -> str:
    if x == math.inf:
        return "∞"
    if 0 < x < 0.001:
        return f"{x:.2g}"
    text = f"{x:.{places}f}"
    return text[1:] if text.startswith("0.") else text


def _range(lo: float, hi: float, places: int = 3) -> str:
    a, b = _fmt(lo, places), _fmt(hi, places)
    return a if a == b else f"{a} to {b}"


def _total_n(corpus: Corpus, result: dict) -> int:
    groups = result.get("groups") or {}
    if groups:
        return sum(g["n"] for g in groups.values())
    return corpus.samples[result["sample"]]["n"]


def _test_text(test: dict) -> str:
    df = ", ".join(str(d) for d in test.get("df", []))
    return f"{test['kind']}({df}) = {test['statistic']}"


# --- results -----------------------------------------------------------------


def check_p(result: dict, printed_by: str = "the paper prints") -> CheckResult | None:
    test = result.get("test")
    if not test or test["kind"] == "none" or "statistic" not in test or "df" not in test:
        return None
    stat, p = Reported.parse(test["statistic"]), Reported.parse(test["p"])
    computed = stats.p_bounds(test["kind"], stat, test["df"])
    printed = stats.p_reported_bounds(p)
    printed_text = test["p"].strip()
    printed_text = f"p {printed_text[0]} {printed_text[1:]}" if printed_text[0] in "<>" else f"p = {printed_text}"
    of = f" (a test of {test['of']})" if test.get("of") else ""
    shown = f"{_test_text(test)}{of} gives p = {_range(*computed)}; {printed_by} {printed_text}"
    if stats.overlaps(computed, printed):
        return CheckResult(result["id"], "p from test", "ok", shown + ".")
    nominal = stats.p_bounds(test["kind"], Reported(stat.value, 12), test["df"])[0]
    printed_significant = printed[1] < 0.05 or (p.relation == "<" and p.value <= 0.05)
    if printed_significant != (nominal < 0.05):
        return CheckResult(
            result["id"], "p from test", "decision_error",
            shown + ". The two are on different sides of .05, so the conclusion changes.",
        )
    return CheckResult(
        result["id"], "p from test", "inconsistent",
        shown + ". They don't match even allowing for rounding, but both are on the same side of .05.",
    )


def _expected_df(kind: str, design: dict, n: int) -> list[int] | None:
    g, k = design.get("groups", 1), design.get("levels", 2)
    if kind == "independent":
        return [n - 2]
    if kind == "paired":
        return [n - 1]
    if kind == "correlation":
        return [n - 2]
    if kind == "mixed_within":
        return [k - 1, (k - 1) * (n - g)]
    if kind == "mixed_interaction":
        return [(k - 1) * (g - 1), (k - 1) * (n - g)]
    if kind == "mixed_within_contrast":
        return [1, n - g]
    if kind == "mixed_interaction_contrast":
        return [g - 1, n - g]
    if kind == "regression_term":
        return [1, n - design["predictors"] - 1]
    if kind == "regression_term_t":
        return [n - design["predictors"] - 1]
    if kind == "places":
        return [n - 1]
    return None


def check_df(corpus: Corpus, result: dict) -> CheckResult | None:
    test = result.get("test") or {}
    design = test.get("design")
    if not design or "df" not in test:
        return None
    n = _total_n(corpus, result)
    kind = design["kind"]
    if kind == "regression_term" and test["kind"] == "t":
        kind = "regression_term_t"  # a t for one term has one df: n - predictors - 1
    expected = _expected_df(kind, design, n)
    if expected is None:
        return None
    if test["kind"] == "F" and len(expected) == 1:
        expected = [1, *expected]  # F(1, df) is the square of a t with df degrees of freedom
    shown = ", ".join(map(str, test["df"]))
    want = ", ".join(map(str, expected))
    unit = "places" if design["kind"] == "places" else "people"
    if test["df"] == expected:
        return CheckResult(result["id"], "df from sample", "ok", f"df ({shown}) fit {n} {unit} in this design.")
    return CheckResult(
        result["id"], "df from sample", "note",
        f"df ({shown}) don't fit the design described ({design['kind'].replace('_', ' ')}, "
        f"{n} {unit}), which gives ({want}). Usually a reporting slip or a slightly different analysis.",
    )


def _two_groups(result: dict) -> list[tuple[str, dict]] | None:
    groups = list((result.get("groups") or {}).items())
    return groups if len(groups) == 2 else None


def check_d_from_means(result: dict) -> CheckResult | None:
    est, groups = result.get("estimate"), _two_groups(result)
    if not est or est["measure"] != "cohens_d" or not groups:
        return None
    (_, ga), (_, gb) = groups
    if not all(k in g for g in (ga, gb) for k in ("mean", "sd")):
        return None
    lo, hi = stats.d_bounds_from_means(
        Reported.parse(ga["mean"]), Reported.parse(ga["sd"]), ga["n"],
        Reported.parse(gb["mean"]), Reported.parse(gb["sd"]), gb["n"],
    )
    allowed = (min(abs(lo), abs(hi)) if lo * hi > 0 else 0.0, max(abs(lo), abs(hi)))
    d = Reported.parse(est["value"])
    printed = tuple(sorted(abs(x) for x in d.bounds()))
    shown = f"means and SDs give d = {_range(*allowed, 2)}; the paper prints d = {est['value']}"
    status = "ok" if stats.overlaps(allowed, printed) else "inconsistent"
    return CheckResult(result["id"], "d from means", status, shown + ".")


def check_d_from_t(result: dict) -> CheckResult | None:
    est, groups, test = result.get("estimate"), _two_groups(result), result.get("test") or {}
    if not est or est["measure"] != "cohens_d" or not groups or test.get("kind") != "t" or "statistic" not in test:
        return None
    if (test.get("design") or {}).get("kind", "independent") != "independent":
        return None
    n1, n2 = groups[0][1]["n"], groups[1][1]["n"]
    allowed = stats.d_bounds_from_t(Reported.parse(test["statistic"]), n1, n2)
    printed = tuple(sorted(abs(x) for x in Reported.parse(est["value"]).bounds()))
    shown = f"t = {test['statistic']} with {n1} and {n2} people gives d = {_range(*allowed, 3)}; the paper prints d = {est['value']}"
    if stats.overlaps(allowed, printed):
        return CheckResult(result["id"], "d from t", "ok", shown + ".")
    return CheckResult(
        result["id"], "d from t", "inconsistent",
        shown + ". A small gap like this usually means d was worked out a different way "
        "(for example without pooling the two SDs); the conclusion doesn't change.",
    )


def check_direction(result: dict) -> CheckResult | None:
    """A recorded direction must agree with the group means (intervention group first)."""
    est, groups = result.get("estimate") or {}, _two_groups(result)
    if "direction" not in est or not groups or "intervention" not in result["estimand"]:
        return None
    (first, g1), (second, g2) = groups
    if "mean" not in g1 or "mean" not in g2:
        return None
    m1, m2 = Reported.parse(g1["mean"]).value, Reported.parse(g2["mean"]).value
    if m1 == m2:
        return None
    from_means = "intervention_higher" if m1 > m2 else "intervention_lower"
    said = est["direction"].replace("_", " ")
    if from_means == est["direction"]:
        return CheckResult(result["id"], "direction", "ok", f"{first} ({g1['mean']}) against {second} ({g2['mean']}): {said}.")
    return CheckResult(result["id"], "direction", "inconsistent",
                   f"Recorded as {said}, but {first} ({g1['mean']}) against {second} ({g2['mean']}) says otherwise. "
                   "Either the direction or the order of the groups is wrong (the intervention group goes first).")


def _direction(result: dict) -> str | None:
    """The recorded direction, or failing that the one the group means give (intervention group first)."""
    est, groups = result.get("estimate") or {}, _two_groups(result)
    if "direction" in est:
        return est["direction"]
    if groups and all("mean" in g for _, g in groups):
        m1, m2 = (Reported.parse(g["mean"]).value for _, g in groups)
        if m1 != m2:
            return "intervention_higher" if m1 > m2 else "intervention_lower"
    return None


def check_as_coded(corpus: Corpus, dep: dict) -> CheckResult | None:
    """A meta-analysis that includes a study in the corpus: does the effect it entered match the study's own record?"""
    coded = dep.get("as_coded")
    if not coded:
        return None
    citing, name = source_of(dep["id"]), "g" if coded["measure"] == "hedges_g" else "d"
    target = corpus.findings.get(dep["to"])
    if target is None:
        return CheckResult(dep["id"], "as coded", "note",
                       f"{dep['to']} isn't a finding in the corpus, so the {name} = {coded['value']} {citing} entered "
                       "can't be compared with it yet.")
    est, direction = target.get("estimate") or {}, _direction(target)
    if est.get("measure") not in ("cohens_d", "hedges_g") or direction is None:
        return CheckResult(dep["id"], "as coded", "note",
                       f"{dep['to']} has no d or g with a known direction to compare {citing}'s {name} = {coded['value']} with.")
    sign = 1 if direction == coded["positive_means"] else -1
    lo, hi = sorted(sign * abs(x) for x in Reported.parse(est["value"]).bounds())
    if est["measure"] != coded["measure"]:  # g = J × d, with J just under 1; allow either
        j = 1 - 3 / (4 * _total_n(corpus, target) - 9)
        lo, hi = min(lo, lo * j, lo / j), max(hi, hi * j, hi / j)
    printed = Reported.parse(coded["value"]).bounds()
    own = (f"{dep['to']} records {'d' if est['measure'] == 'cohens_d' else 'g'} = {est['value']} with the intervention "
           f"group {direction.removeprefix('intervention_')}, which in {citing}'s coding is {_range(lo, hi, 3)}")
    if stats.overlaps((lo, hi), printed):
        return CheckResult(dep["id"], "as coded", "ok", f"{citing} entered {name} = {coded['value']}; {own}.")
    if stats.overlaps((-hi, -lo), printed):
        return CheckResult(dep["id"], "as coded", "inconsistent",
                       f"{citing} entered {name} = {coded['value']}, the opposite sign: {own}. Either the study was "
                       "entered the wrong way round, or the coding convention is recorded wrongly here.")
    return CheckResult(dep["id"], "as coded", "inconsistent", f"{citing} entered {name} = {coded['value']}, but {own}.")


# --- figures -----------------------------------------------------------------


def _per_unit(chart: dict) -> float | None:
    cal = chart["measured"].get("calibration")
    if not cal:
        return None
    return abs(cal["row_low"] - cal["row_high"]) / abs(cal["value_high"] - cal["value_low"])


def check_chart(corpus: Corpus, chart: Chart) -> list[CheckResult]:
    """Compare each bar read off a figure with the number the text gives for the same group, and the error bars
    with what the caption says they are. Each result is about the finding the bar belongs to."""
    out: list[CheckResult] = []
    drawn = chart.chart
    ppu = _per_unit(drawn)
    tol = drawn["measured"]["pixel_tolerance"] / ppu if ppu else 0.0
    declared = drawn["encoding"].get("error_bars", "unlabelled")
    offsets: dict[str, list[tuple[str, str, float]]] = {}
    for fid, row in chart.rows:
        group = (corpus.findings[fid].get("groups") or {}).get(row.get("group", ""))
        if not group or "mean" not in group:
            continue
        name = f"Figure {chart.figure}, {row.get('series', '')} {row['x']}".replace(",  ", ", ").strip()
        mean = Reported.parse(group["mean"])
        lo, hi = mean.bounds()
        if lo - tol <= row["mean"] <= hi + tol:
            out.append(CheckResult(fid, "bar vs text", "ok",
                                   f"{name}: the bar reads {row['mean']:.2f}; the text gives {mean}."))
        else:
            gap = row["mean"] - mean.value
            offsets.setdefault(row.get("series", ""), []).append((fid, name, gap))
            out.append(CheckResult(
                fid, "bar vs text", "inconsistent",
                f"{name}: the bar reads {row['mean']:.2f}, but the text gives {mean} "
                f"({'+' if gap > 0 else ''}{gap:.2f}, far more than the ±{tol:.2f} a reading can be off by).",
            ))
        if "error_half" in row and "sd" in group:
            sd_lo, sd_hi = Reported.parse(group["sd"]).bounds()
            root_n = math.sqrt(group["n"])
            kinds = {
                "standard_error": (sd_lo / root_n, sd_hi / root_n),
                "standard_deviation": (sd_lo, sd_hi),
                "ci95": (1.96 * sd_lo / root_n, 1.96 * sd_hi / root_n),
            }
            half = row["error_half"]
            fits = [k for k, (a, b) in kinds.items() if a - tol <= half <= b + tol]
            words = {"standard_error": "a standard error", "standard_deviation": "a standard deviation",
                     "ci95": "a 95% interval"}
            if declared in fits:
                out.append(CheckResult(fid, "error bar type", "ok",
                                       f"{name}: the error bar (±{half:.3f}) fits {words[declared]}, as the caption says."))
            elif fits:
                out.append(CheckResult(fid, "error bar type", "inconsistent",
                                       f"{name}: the error bar (±{half:.3f}) fits {words[fits[0]]}, "
                                       f"but the caption says {words.get(declared, declared)}."))
            else:
                out.append(CheckResult(fid, "error bar type", "note",
                                       f"{name}: the error bar (±{half:.3f}) fits none of standard error, "
                                       "standard deviation or 95% interval."))
    for gaps in offsets.values():
        if len(gaps) >= 2 and max(g for _, _, g in gaps) - min(g for _, _, g in gaps) <= 2 * tol:
            mean_gap = sum(g for _, _, g in gaps) / len(gaps)
            names = ", ".join(n.removeprefix(f"Figure {chart.figure}, ") for _, n, _ in gaps)
            out.append(CheckResult(
                gaps[0][0], "bar vs text", "note",
                f"In Figure {chart.figure}, the mismatched bars ({names}) are all off by the same amount "
                f"({mean_gap:+.2f}). A constant shift suggests the figure, not the text, is off "
                "(for example a different scale).",
            ))
    return out


# --- links found in data ---------------------------------------------------------


def _r(value: float) -> str:
    return f"{value:.2f}"


def check_panel(corpus: Corpus, result: dict) -> list[CheckResult]:
    """Redo the arithmetic of a link found in data, and say what its own checks found."""
    panel = result.get("panel")
    if not panel:
        return []
    rid, out = result["id"], []
    n = corpus.samples[result["sample"]]["n"]
    held = panel["held_out"]["places"]
    if held == n:
        out.append(CheckResult(rid, "held-out places", "ok", f"Measured on {held} places it was not found or fitted on."))
    else:
        out.append(CheckResult(rid, "held-out places", "inconsistent",
                           f"The panel says {held} held-out places, but the sample says {n}."))

    interval = result["estimate"].get("interval")
    if interval:
        value = Reported.parse(result["estimate"]["value"]).value
        lo, hi = (Reported.parse(v).value for v in interval)
        if not lo <= value <= hi:
            out.append(CheckResult(rid, "interval", "inconsistent",
                               f"The estimate {result['estimate']['value']} lies outside its interval [{lo}, {hi}]."))
        elif result["estimate"].get("interval_method"):
            out.append(CheckResult(rid, "interval", "note",
                               f"The interval [{interval[0]}, {interval[1]}] wasn't reported; it was worked out "
                               "afterwards, so treat it as approximate (how: estimate.interval_method)."))

    out += _check_sides(corpus, rid, panel)
    if "checks" in panel:
        out += _check_link(rid, Reported.parse(result["estimate"]["value"]).value, panel["checks"])
    if "forecast" in panel:
        out += _check_forecast(rid, panel["forecast"])
    return out


FLAG_WORDS = {
    "share_of_whole": "is a share of a whole, so it can move because something else in the whole moved",
    "smoothed": "looks smoothed or modelled, which makes links look steadier than they are",
    "not_measured": "is modelled or calculated rather than measured",
    "same_ruler": "is measured against the same yardstick as the other side, which can make them move together",
    "made_from_other_side": "is recorded as made from the other side's source, so the link may be built in",
    "order_unclear": "moves at the same time as the other, so which comes first is unclear",
}
SIDE_WORDS = {"x": "X", "y": "Y", "both": "Each side"}


def _check_sides(corpus: Corpus, rid: str, panel: dict) -> list[CheckResult]:
    """What the dataset sources say about the two sides, and the tool's own warning flags."""
    out = []
    for side in ("x", "y"):
        source = corpus.sources.get(panel[side]["source"], {})
        scheme = source.get("place_scheme")
        if scheme and scheme != panel["scheme"]:
            out.append(CheckResult(rid, "place codes", "note",
                               f"{side.upper()} is coded {scheme} but the link joins places as {panel['scheme']}; "
                               "places whose codes changed between the two may not line up."))
        if source.get("made") in ("modelled", "calculated"):
            out.append(CheckResult(rid, "how the data was made", "flag",
                               f"{side.upper()} ({panel[side]['series']}) is {source['made']}, not measured: a link may "
                               "come from the model or the calculation rather than the world."))
    for flag in panel.get("flags", []):
        who = SIDE_WORDS.get(flag.get("side", ""), "One side")
        out.append(CheckResult(rid, f"flag: {flag['kind'].replace('_', ' ')}", "flag",
                           f"{who} {FLAG_WORDS[flag['kind']]}." + (f" {flag['note']}" if flag.get("note") else "")))
    return out


def _check_link(rid: str, r: float, checks: dict) -> list[CheckResult]:
    out = []
    placebo = checks["placebo"]
    if placebo.get("computed") is False:
        out.append(CheckResult(rid, "placebo", "flag", f"The placebo check wasn't run: {placebo['why']}."))
    else:
        passes = abs(r) >= 2 * placebo["r_max"]
        said = "passed" if placebo["passed"] else "failed"
        sums = f"|r| = {abs(r):.3f} against twice the placebo, {2 * placebo['r_max']:.3f}"
        if passes != placebo["passed"]:
            out.append(CheckResult(rid, "placebo", "inconsistent", f"Marked {said}, but {sums}."))
        elif passes:
            out.append(CheckResult(rid, "placebo", "ok", f"The link is at least twice the shifted-periods placebo ({sums})."))
        else:
            out.append(CheckResult(rid, "placebo", "flag",
                               f"The link is not twice the shifted-periods placebo ({sums}), so slow trends may explain it."))

    halves = checks["halves"]
    if halves.get("computed") is False:
        out.append(CheckResult(rid, "early and late halves", "flag", f"The halves check wasn't run: {halves['why']}."))
    else:
        same = (halves["r_early"] > 0) == (halves["r_late"] > 0)
        shown = f"early half {_r(halves['r_early'])}, late half {_r(halves['r_late'])}"
        if same != halves["same_direction"]:
            out.append(CheckResult(rid, "early and late halves", "inconsistent",
                               f"Marked {'same' if halves['same_direction'] else 'different'} direction, but {shown}."))
        elif same:
            out.append(CheckResult(rid, "early and late halves", "ok", f"Same direction in both halves of the period ({shown})."))
        else:
            out.append(CheckResult(rid, "early and late halves", "flag", f"The link flips between the halves of the period ({shown})."))

    fdr = checks.get("fdr")
    if fdr and "q" in fdr and "limit" in fdr:
        tried = f" across {fdr['pairs_tried']} pairs tried" if "pairs_tried" in fdr else ""
        if fdr["q"] <= fdr["limit"]:
            out.append(CheckResult(rid, "false discoveries", "ok",
                               f"q = {fdr['q']:.2g}, under the limit of {fdr['limit']}{tried}."))
        else:
            out.append(CheckResult(rid, "false discoveries", "flag",
                               f"q = {fdr['q']:.2g}, over the limit of {fdr['limit']}{tried}: it may be a chance find."))

    control = checks.get("control")
    if control:
        names = ", ".join(s["series"] for s in control["series"])
        kept = control["r_after"] / r if r else 0.0
        shown = f"Removing {names} takes r from {_r(r)} to {_r(control['r_after'])} ({kept:.0%} of the link left)"
        if kept >= 0.5:
            out.append(CheckResult(rid, "control", "ok", shown + "."))
        else:
            out.append(CheckResult(rid, "control", "flag", shown + ": that shared cause explains most of it."))
    return out


def forecast_beats_baseline(forecast: dict) -> bool:
    """Better in most places, and (when tested) reliably so."""
    reliable = forecast["q"] <= forecast.get("fdr_limit", 0.05) if "q" in forecast else True
    return forecast["gain_median"] > 0 and forecast["places_improved"] > 0.5 and reliable


def _check_forecast(rid: str, forecast: dict) -> list[CheckResult]:
    out = []
    shares = forecast["places_improved"] + forecast["places_worse"]
    if shares > 1 + 1e-9:
        out.append(CheckResult(rid, "forecast", "inconsistent",
                           f"Better in {forecast['places_improved']:.0%} and worse in {forecast['places_worse']:.0%} "
                           "of places adds up to more than all of them."))
    shown = (f"adding X cuts the typical forecast error by {forecast['gain_median']:.1%} against {forecast['baseline']}, "
             f"better in {forecast['places_improved']:.0%} of places and worse in {forecast['places_worse']:.0%}")
    if "q" in forecast:
        shown += f" (q = {forecast['q']:.2g})"
    if forecast_beats_baseline(forecast):
        out.append(CheckResult(rid, "forecast", "ok", shown[0].upper() + shown[1:] + "."))
    else:
        out.append(CheckResult(rid, "forecast", "flag", shown[0].upper() + shown[1:] + ": not a reliable improvement."))
    beyond = forecast.get("beyond_shared")
    if beyond and beyond["gain_median"] <= 0:
        out.append(CheckResult(rid, "forecast beyond shared movement", "flag",
                           "Once the forecast knows how Y moved in other places that period, X adds nothing "
                           f"({beyond['gain_median']:+.1%})."))
    if forecast["scored_on"] == "held_out":
        out.append(CheckResult(rid, "forecast places", "note",
                           "Scored on the places that also confirmed the link, which flatters a link that only just "
                           "passed. Places new to the run would be a harder test."))
    return out


def _versions_named(source: dict, name: str) -> list[tuple[dict, dict]]:
    """Earlier versions recorded under any of the source's files with this name: (current file, version).
    A version without its own name has the file's name."""
    return [(f, v) for f in source["files"] for v in f.get("versions", []) if v.get("name", f["name"]) == name]


def _tie(entry: dict, source: dict, where: str) -> tuple[str, str]:
    """Tie one file a run read to the dataset source: (status, message)."""
    name = Path(entry["file"]).name
    sha = entry.get("sha256")
    listed = {f["name"]: f for f in source["files"]}
    earlier = _versions_named(source, name)
    if name not in listed and not earlier:
        return "inconsistent", f"The run read {name}, which {where} doesn't list, now or as an earlier version."
    if sha is None:
        return "note", (f"The run didn't record a fingerprint for {name}, so it can't be tied to the exact file "
                        f"{where} describes.")
    if name in listed and sha == listed[name]["sha256"]:
        return "ok", f"The run's {name} is the file {where} describes."
    match = next(((f, v) for f, v in earlier if v["sha256"] == sha), None)
    if match:
        current, version = match
        when = f" (retrieved {version['retrieved']})" if version.get("retrieved") else ""
        why = f" {version['note'].rstrip('.')}." if version.get("note") else ""
        if current["name"] == name:
            return "note", (f"The run read an earlier version of {name}{when}; the file has been rebuilt since.{why} "
                            "Rerunning on the current file may give a different answer.")
        return "note", (f"The run read {name}{when}, an earlier version of what {where} now lists as "
                        f"{current['name']}.{why}")
    return "inconsistent", (f"The run read a version of {name} that {where} doesn't record. "
                            "Rerun it, or add that version to the source.")


def check_runs(corpus: Corpus) -> list[CheckResult]:
    """For every analysis receipt, tie each file it read to a file in a dataset source, or to an earlier version
    of one (a file rebuilt as data grew, or converted to another format)."""
    out, seen = [], set()
    for item in corpus.items():
        run = (item.get("receipt") or {}).get("run")
        if not run:
            continue
        source_id = source_of(item["id"])
        for entry in run["data"]:
            key = (run["command"], entry["source"], entry["file"])
            if key in seen:
                continue
            seen.add(key)
            source = corpus.sources.get(entry["source"])
            if not source or source["kind"] != "dataset":
                continue  # reported as a problem with our files
            status, message = _tie(entry, source, f"sources/{entry['source']}")
            out.append(CheckResult(source_id, "data fingerprint", status, message))
    return out


# --- conclusions -------------------------------------------------------------

SCOPE_ROLES = {"supports", "extends", "applies"}
DIMENSIONS = ("intervention", "exposure", "outcome", "population")


def evidence_scope(corpus: Corpus, item_id: str) -> dict[str, str]:
    if item_id in corpus.findings:
        finding = corpus.findings[item_id]
        scope = {d: finding["estimand"][d]["concept"] for d in DIMENSIONS
                 if d in finding["estimand"] and "concept" in finding["estimand"][d]}
        sample = corpus.samples.get(finding["sample"])
        if "population" not in scope and sample and "concept" in sample["population"]:
            scope["population"] = sample["population"]["concept"]
        return scope
    if item_id in corpus.conclusions:
        return dict(corpus.conclusions[item_id].get("scope", {}))
    return {}


def check_scope(corpus: Corpus, vocab: Vocab, conclusion: dict) -> list[CheckResult]:
    scope = conclusion.get("scope") or {}
    premises = [p.id for p in corpus.premises(conclusion["id"]) if p.role in SCOPE_ROLES]
    evidence = [evidence_scope(corpus, p) for p in premises]
    out = []
    for dim in DIMENSIONS:
        if dim not in scope:
            continue
        measured = [e[dim] for e in evidence if dim in e]
        if not measured:
            continue
        relations = [(m, vocab.relate(scope[dim], m)) for m in measured]
        if any(r.kind in ("same", "narrower") for _, r in relations):
            continue
        m, r = relations[0]
        claim_label, evidence_label = vocab.label(scope[dim]), vocab.label(m)
        if r.kind == "broader":
            detail = (f"which is narrower (the link holds with confidence {r.confidence:.2f})")
            rules_note = "The rules lower the number for this (indirectness), unless the conclusion denies something."
        else:
            detail = "and the vocabulary has no link between the two"
            rules_note = "A mapping between the two is needed; until there is one, the rules don't lower the number."
        out.append(CheckResult(
            conclusion["id"], f"scope: {dim}", "flag",
            f"The conclusion is about {claim_label}; its evidence is about {evidence_label}, {detail}. {rules_note}",
        ))
    return out


# --- quotes ------------------------------------------------------------------


def source_text(root: Path, source: str) -> str | None:
    path = root / ".cache" / "sources" / source / "text.txt"
    return path.read_text(encoding="utf-8") if path.exists() else None


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def receipts(corpus: Corpus, source: str):
    """Every (item id, quote) pair that should be found in this source's text."""
    data = corpus.extracted[source]
    charts_seen = set()
    for kind in ("samples", "findings", "conclusions", "links"):
        for item in data.get(kind) or []:
            quote = (item.get("receipt") or {}).get("quote")
            if quote:
                yield item["id"], quote["exact"]
            housing = ((item.get("experimental_unit") or {}).get("receipt") or {}).get("quote")
            if housing:
                yield f"{item['id']} experimental unit", housing["exact"]
            for entry in item.get("where", []):
                chart = entry.get("chart")
                if chart and entry["figure"] not in charts_seen and "quote" in chart["receipt"]:
                    charts_seen.add(entry["figure"])  # one caption, however many findings it shows
                    yield item["id"], chart["receipt"]["quote"]["exact"]
            rob = ((item.get("design") or {}).get("risk_of_bias") or {}).get("domains", {})
            for name, domain in rob.items():
                if domain.get("quote"):
                    yield f"{item['id']} risk of bias ({name})", domain["quote"]
    for name, statement in (data.get("declared") or {}).items():
        if statement.get("quote"):
            yield f"{source} declared {name}", statement["quote"]
    for mapping in corpus.mappings:
        origin = mapping["receipt"].get("source")
        if origin and source_of(origin) == source and mapping["receipt"].get("quote"):
            yield f"mapping {mapping['subject']} -> {mapping['object']}", mapping["receipt"]["quote"]


def check_quotes(corpus: Corpus, source: str) -> tuple[int, int, bool]:
    """Returns (found, total, text_available) and records missing quotes as problems."""
    text = source_text(corpus.root, source)
    pairs = list(receipts(corpus, source))
    if text is None:
        return 0, len(pairs), False
    haystack = _squash(text)
    found = 0
    for item, quote in pairs:
        if _squash(quote) in haystack:
            found += 1
        else:
            corpus.problems.append(f"{item}: quote not found in {source}'s text: {quote!r}")
    return found, len(pairs), True


# --- all ---------------------------------------------------------------------


def run(corpus: Corpus) -> list[CheckResult]:
    vocab = Vocab(corpus)
    out: list[CheckResult] = []
    for finding in corpus.findings.values():
        printed_by = "the run reports" if corpus.kind(finding["id"]) == "analysis" else "the paper prints"
        for check in (check_p(finding, printed_by), check_df(corpus, finding), check_d_from_means(finding),
                      check_d_from_t(finding), check_direction(finding)):
            if check:
                out.append(check)
        out.extend(check_panel(corpus, finding))
    out.extend(check_runs(corpus))
    out.extend(r for r in (check_as_coded(corpus, link) for link in corpus.links) if r)
    for chart in corpus.charts():
        out.extend(check_chart(corpus, chart))
    for conclusion in corpus.conclusions.values():
        out.extend(check_scope(corpus, vocab, conclusion))
    out.sort(key=lambda r: (ORDER[r.status], r.item))
    return out
