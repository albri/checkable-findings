"""Drawing the validation sample from FReD, the FORRT Replication Database.

validation/PLAN.md says which FReD rows are eligible and how 150 are drawn. This module does
that without reading any replication outcome:

- It reads the original study's columns, which say what to extract and whether the original
  was significant.
- `es_value_r` and `n_r` are read only to check that something is there.
- `year_r` and `entry_id` are read only to pick each finding's earliest replication.

The replication's effect size, p-value, verdict and quote are never read: `read()` drops them
as each row comes in.

Whether the original was significant follows the FReD R package at release 2026.11.2: its
`significance_r` criterion as the FReD Explorer calls it, from the effect size converted to r
and the sample size (R/effect_size_transformations.R and R/replication_outcomes.R). An original
it codes "OS not significant", or whose significance it can't work out, isn't eligible.
"""

from __future__ import annotations

import csv
import math
import random
import re
from pathlib import Path

from . import stats

CONCEPT_DOI = "10.5281/zenodo.24461606"  # every FReD release on Zenodo (R/zenodo.R in the FReD package)

# The only columns kept from each row.
ORIGINAL = ["effect_uid", "entry_id", "doi_o", "ref_o", "study_o", "description", "n_o", "es_value_o",
            "es_type_o", "es_not_convertible_o", "title_o", "author_o", "journal_o", "year_o", "volume_o",
            "issue_o", "pages_o", "language_o"]
PRESENCE_ONLY = ["es_value_r", "n_r"]  # only whether they're filled in
ORDER_ONLY = ["year_r"]  # only to find the earliest replication
COLUMNS = ORIGINAL + PRESENCE_ONLY + ORDER_ONLY

_MISSING = {"", "NA"}
_NUMBER = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)


def read(path: Path | str) -> list[dict]:
    """FReD's rows, keeping only COLUMNS. Everything else is dropped as the row is read."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        absent = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if absent:
            raise ValueError(f"{path}: no column {', '.join(absent)}")
        return [{c: (row.get(c) or "").strip() for c in COLUMNS} for row in reader]


def number(text: str | None) -> float | None:
    """R's as.numeric for the values FReD holds: missing, or not a plain number, gives None."""
    if text is None:
        return None
    text = text.strip()
    if text in _MISSING or not _NUMBER.fullmatch(text):
        return None
    return float(text)


# --- effect size to r, as convert_effect_sizes() and add_common_effect_sizes() do ---------------

CANNOT_CONVERT = {"beta (std)", "partial etasq", "χ2", "b (unstd)", "b", "etasq (partial)", "cramer's v",
                  "dz", "cohen's dz", "hazards ratio", "hazard ratio", "beta", "percentage",
                  "squared seminpartial correlation (sr2)", "regression coefficient",
                  "unstandardized coefficient", "cohen's h", "h"}
TYPES = {
    "or": "or", "odds ratio": "or",
    "d": "d", "cohen's d": "d", "hedges' g": "d", "hedges'g": "d", "hedge's g": "d", "hedges g": "d",
    "hedgesg": "d", "smd": "d",
    "etasq": "eta2", "etaq": "eta2", "eta^2": "eta2", "η²": "eta2",
    "f": "f", "cohen's f": "f",
    "f2": "f2", "f^2": "f2", "f²": "f2", "cohen's f^2": "f2", "f-square": "f2", "f-squared": "f2",
    "r": "r", "phi": "r", "φ": "r",
    "r2": "r2", "r^2": "r2", "r²": "r2", "r-square": "r2", "r-squared": "r2",
    "test statistic": "test-stat", "test statistics": "test-stat", "test": "test-stat",
}

_NUM = r"(-?(?:\d+\.?\d*|\.\d+))"
_DF = r"(\d+(?:\.\d+)?)"
_T = re.compile(r"t\(\s*" + _DF + r"\s*\)\s*=\s*" + _NUM, re.IGNORECASE | re.ASCII)
_F = re.compile(r"f\(\s*" + _DF + r"\s*,\s*" + _DF + r"\s*\)\s*=\s*(\d+\.?\d*|\.\d+)", re.IGNORECASE | re.ASCII)
_Z = re.compile(r"z\s*=\s*" + _NUM + r"\s*,\s*n\s*=\s*(\d+)\s*,?", re.IGNORECASE | re.ASCII)
_CHI = re.compile(r"x(?:2|²)\s*\(\s*" + _DF + r"\s*(?:,\s*(?:n\s*=\s*)?" + _DF + r"\s*)?\)\s*=\s*(\d*\.?\d+)(?![\d.])",
                  re.IGNORECASE | re.ASCII)


def _chi2_to_r(text: str) -> tuple[bool, float | None]:
    """(is it a chi-squared statistic, its r). Only chi2(1) with an N and chi2 / N <= 1 converts."""
    text = re.sub(r"^[χΧ]", "x", text.strip())
    m = _CHI.match(text)
    if not m:
        return False, None
    df, n, chi = float(m.group(1)), float(m.group(2)) if m.group(2) else None, float(m.group(3))
    if df != 1 or n is None or n <= 0 or chi / n > 1:
        return True, None
    return True, math.sqrt(chi / n)


def _test_stat_to_r(text: str) -> float | None:
    is_chi, r = _chi2_to_r(text)
    if is_chi:
        return r
    text = text.strip()
    if m := _T.fullmatch(text):
        df, t = float(m.group(1)), float(m.group(2))
        return None if df <= 0 else t / math.sqrt(t * t + df)
    if m := _F.fullmatch(text):
        df1, df2, f = float(m.group(1)), float(m.group(2)), float(m.group(3))
        if df1 == 1 and df2 > 0 and f >= 0:
            t = math.sqrt(f)
            return t / math.sqrt(t * t + df2)
        return None
    if m := _Z.fullmatch(text):
        z, n = float(m.group(1)), float(m.group(2))
        return None if n <= 0 else z / math.sqrt(z * z + n)
    return None


def _d_to_r(d: float) -> float:
    return d / math.sqrt(d * d + 4)


def to_r(value: str, kind: str, not_convertible: str = "") -> float | None:
    """An effect size as r, the way the FReD package converts it, or None where it doesn't."""
    if value in _MISSING or kind in _MISSING or not_convertible.strip() not in _MISSING:
        return None
    kind = kind.lower().replace("’", "'")
    if kind in CANNOT_CONVERT or kind not in TYPES:
        return None
    kind = TYPES[kind]
    r: float | None
    if kind == "test-stat":
        r = _test_stat_to_r(value)
    else:
        x = number(value)
        if x is None:
            return None
        if kind == "r":
            r = x
        elif kind == "r2":
            r = math.sqrt(x) if 0 <= x <= 1 else None
        elif kind == "d":
            r = _d_to_r(x)
        elif kind == "or":
            r = _d_to_r(math.log(x) * math.sqrt(3) / math.pi) if x > 0 else None
        elif kind == "eta2":
            r = _d_to_r(2 * math.sqrt(x / (1 - x))) if 0 <= x < 1 else None
        elif kind == "f":
            r = _d_to_r(2 * x)
        else:  # f2
            r = math.sqrt(x / (1 + x)) if x >= 0 else None
    if r is None or math.isnan(r) or abs(r) > 1:
        return None
    if abs(r) == 1:
        return math.copysign(0.9999, r)
    return r


def p_from_r(r: float | None, n: float | None) -> float | None:
    """FReD's p_from_r: two-tailed, from r and N, when N > 2 and |r| < 1."""
    if r is None or n is None or n <= 2 or abs(r) >= 1:
        return None
    return stats.p_from_r(r, n - 2)


def original_p(row: dict) -> float | None:
    """The original's p as FReD's significance_r criterion works it out: from its effect size as r, and n_o."""
    return p_from_r(to_r(row["es_value_o"], row["es_type_o"], row["es_not_convertible_o"]), number(row["n_o"]))


def original_significant(row: dict) -> bool | None:
    """True, False, or None when FReD can't tell (no r, or no usable N)."""
    p = original_p(row)
    return None if p is None else p < 0.05


# --- eligibility and the draw ----------------------------------------------------------------------

def finding_key(row: dict) -> tuple[str, ...]:
    """One original finding: the same paper, study, sample size and effect size."""
    return (row["doi_o"].lower(), row["study_o"].lower(), row["n_o"], re.sub(r"\s+", "", row["es_value_o"].lower()))


def _order(row: dict) -> tuple:
    year = number(row["year_r"])
    entry = number(row["entry_id"])
    return (year if year is not None else math.inf, entry if entry is not None else math.inf, row["effect_uid"])


def earliest(rows: list[dict]) -> list[dict]:
    """Each original finding's earliest replication, in the order the findings first appear."""
    out: dict[tuple, dict] = {}
    for row in rows:
        key = finding_key(row)
        if key not in out or _order(row) < _order(out[key]):
            out[key] = row
    return list(out.values())


def why_not(row: dict) -> str | None:
    """The first reason a finding (as its earliest replication's row) isn't eligible, or None."""
    if row["es_value_o"] in _MISSING or number(row["n_o"]) is None:
        return "the original's effect size or sample size is missing"
    if row["es_value_r"] in _MISSING or number(row["n_r"]) is None:
        return "the replication's effect size or sample size is missing"
    significant = original_significant(row)
    if significant is None:
        return "FReD can't tell whether the original was significant (no effect size as r, or N of 2 or less)"
    if not significant:
        return "the original was not significant (FReD: OS not significant)"
    return None


def draw(rows: list[dict], size: int, seed: int) -> tuple[list[dict], dict]:
    """(the drawn rows, in draw order; counts of how the pool was narrowed)."""
    findings = earliest(rows)
    reasons: dict[str, int] = {}
    eligible = []
    for row in findings:
        reason = why_not(row)
        if reason is None:
            eligible.append(row)
        else:
            reasons[reason] = reasons.get(reason, 0) + 1
    eligible.sort(key=lambda r: r["effect_uid"])
    drawn = random.Random(seed).sample(eligible, size)
    counts = {"rows": len(rows), "findings": len(findings), "later_replications_dropped": len(rows) - len(findings),
              "not_eligible": dict(sorted(reasons.items(), key=lambda kv: -kv[1])), "eligible": len(eligible)}
    return drawn, counts


# --- what predict reads ------------------------------------------------------------------------------

def sample_rows(rows: list[dict], cases: list[dict]) -> tuple[list[dict], list[str]]:
    """(rows for validation/sample.csv, problems). One row per readable case: its finding, the year of the
    replication FReD pairs it with (year_r, read only to date the prediction), and the original's n and p, which
    the two comparison rankings in validation/PLAN.md use. The p is the one the draw judged significance by. The
    replication isn't in the corpus, so `replication` is empty. No outcome column is read."""
    by_uid = {row["effect_uid"]: row for row in rows}
    out, problems = [], []
    for case in cases:
        if case.get("status") != "extracted":
            continue
        row = by_uid.get(case["fred_effect_uid"])
        year = number(row["year_r"]) if row else None
        if year is None:
            problems.append(f"{case['case']}: no replication year for {case['fred_effect_uid']}")
            continue
        p = original_p(row)
        if p is None:  # the draw needed this p, so only a row that changed since could lack it
            problems.append(f"{case['case']}: FReD gives no p for the original of {case['fred_effect_uid']}")
            continue
        out.append({"case": case["case"], "effect_uid": case["fred_effect_uid"], "finding": case["finding"],
                    "replication_year": str(int(year)), "replication": "", "original_n": row["n_o"],
                    "original_p": f"{p:.12g}"})  # 12 significant figures: the last bits differ between machines
    return out, problems


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def readable_against_rest(rows: list[dict], drawn: list[str], readable: set[str]) -> list[dict]:
    """How the drawn findings that could be read compare with the rest of the draw, on what FReD records of the
    original: its n, its p (as the draw worked it out) and its year. For each: how many and the median on each side,
    and the chance that a readable finding's value is above another drawn finding's (ties count half; 0.5 means no
    difference). Original columns only; no outcome is read."""
    by_uid = {row["effect_uid"]: row for row in rows}
    measures = {"n": lambda r: number(r["n_o"]), "p": original_p, "year": lambda r: number(r["year_o"])}
    out = []
    for name, get in measures.items():
        sides: dict[bool, list[float]] = {True: [], False: []}
        for uid in drawn:
            value = get(by_uid[uid]) if uid in by_uid else None
            if value is not None:
                sides[uid in readable].append(value)
        ins, outs = sides[True], sides[False]
        wins = sum(1.0 if a > b else 0.5 if a == b else 0.0 for a in ins for b in outs)
        out.append({"measure": name, "readable": len(ins), "readable_median": _median(ins) if ins else None,
                    "rest": len(outs), "rest_median": _median(outs) if outs else None,
                    "chance_above": wins / (len(ins) * len(outs)) if ins and outs else None})
    return out
