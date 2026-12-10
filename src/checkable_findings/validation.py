"""The test against replications: freeze the rules, predict, then score.

The order matters, and this module enforces it:

1. **Freeze.** Record fingerprints of the rule file, the code that applies it
   and the scoring plan, with a date and who agreed. Only a person can do this
   (`cfx freeze --confirm --by NAME`).
2. **Predict.** For each sampled case (an original finding and its
   replication), load the literature as it stood the year before the
   replication, without it, and record the original finding's confidence. Predictions carry the fingerprint of the rules
   they used, and the original's n and p for the two rankings they're compared with. They never look at outcomes.
3. **Score.** Compare predictions and the two rankings with replication outcomes,
   and decide the pass test. Refused unless a freeze exists, still matches the
   rules, code and plan, and every prediction was made under it.

validation/PLAN.md says what is scored and what counts as a pass.
"""

from __future__ import annotations

import csv
import hashlib
import math
import random
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from . import checks, confidence
from .corpus import SCHEMA_DIR, load, load_rules, rules_path, source_of

CODE_DIR = Path(__file__).resolve().parent
# The code a freeze pins: what turns records into confidence, and what scores it (the pass test lives
# here, so it can't change once outcomes are seen). fred.py reads FReD for the draw.
CODE_FILES = ("confidence.py", "checks.py", "stats.py", "vocab.py", "corpus.py", "validation.py", "fred.py")
PLAN = SCHEMA_DIR.parent / "validation" / "PLAN.md"
# The original's n and p from FReD, which `cfx cases` writes into the sample: the two rankings PLAN.md compares the
# rules with. `predict` copies them beside each confidence, so all three are written down before any outcome is.
COMPARISONS = ("original_n", "original_p")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan_path(root: Path | str) -> Path:
    path = Path(root) / "validation" / "PLAN.md"
    return path if path.exists() else PLAN


def fingerprints(root: Path | str, rules_name: str) -> dict:
    """What a freeze pins: the rule file, the code that applies it, and the plan."""
    return {
        "rules_file": f"rules/{rules_name}.yaml",
        "rules_sha256": _sha(rules_path(root, rules_name)),
        "code_sha256": {name: _sha(CODE_DIR / name) for name in CODE_FILES},
        "plan_sha256": _sha(plan_path(root)),
    }


def freeze_path(root: Path | str, rules_name: str) -> Path:
    return rules_path(root, rules_name).with_suffix(".freeze.yaml")


def proposed_freeze(root: Path | str, rules_name: str) -> dict:
    return {"rules": rules_name, **fingerprints(root, rules_name), "proposed": date.today().isoformat()}


def write_freeze(root: Path | str, rules_name: str, by: str) -> Path:
    path = freeze_path(root, rules_name)
    if path.exists():
        raise ValueError(f"{path.name} already exists. A freeze is never redone; make a new dated rule set instead.")
    record = {"rules": rules_name, **fingerprints(root, rules_name), "frozen": date.today().isoformat(), "frozen_by": by,
              "statement": ("These rules, this code and this plan were fixed before any replication outcome "
                            "in the sample was looked at.")}
    path.write_text("# Written by `cfx freeze --confirm`. Never edit; a changed rule set needs a new name.\n"
                    + yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
    return path


def check_freeze(root: Path | str, rules_name: str) -> list[str]:
    """Why scoring isn't allowed yet; empty when it is."""
    path = freeze_path(root, rules_name)
    if not path.exists():
        return [(f"rules {rules_name} aren't frozen (no rules/{path.name}). A person must run "
                f"`cfx freeze --rules {rules_name} --confirm --by NAME` first.")]
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    now = fingerprints(root, rules_name)
    problems = []
    if record["rules_sha256"] != now["rules_sha256"]:
        problems.append(f"rules/{rules_name}.yaml has changed since it was frozen")
    for name, sha in record["code_sha256"].items():
        if now["code_sha256"].get(name) != sha:
            problems.append(f"{name} has changed since the freeze")
    if record["plan_sha256"] != now["plan_sha256"]:
        problems.append("validation/PLAN.md has changed since the freeze")
    return problems


# --- predicting ---------------------------------------------------------------------------


def read_csv(path: Path | str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path | str, rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def predict(root: Path | str, sample: list[dict], rules_name: str) -> list[dict]:
    """sample rows: case (the FReD pair's label), finding (the original finding's id), replication_year,
    replication (its source id, if in the corpus), original_n and original_p (the comparisons). Each prediction
    uses the literature as of the year before the replication, without it."""
    missing = [row.get("case", "?") for row in sample if not all(row.get(c) for c in COMPARISONS)]
    if missing:
        # Refused here rather than at scoring, so the gap can't first show up once outcomes exist.
        raise ValueError(f"{len(missing)} sample row{'s' if len(missing) != 1 else ''} lack the original's n or p "
                         f"({', '.join(missing[:5])}). Rerun `cfx cases --fred <fred.csv>`, then predict.")
    rules = load_rules(root, rules_name)
    rules_sha = fingerprints(root, rules_name)["rules_sha256"]
    out = []
    for row in sample:
        as_of = int(row["replication_year"]) - 1
        leave_out = {row["replication"]} if row.get("replication") else set()
        corpus = load(root, as_of=as_of, leave_out=leave_out)
        if row["finding"] not in corpus.findings:
            value, note = "", f"{row['finding']} isn't in the corpus as of {as_of}"
        else:
            judgement = confidence.judge(corpus, rules, checks.run(corpus))
            value, note = f"{judgement.findings[row['finding']].final:.4f}", ""
        out.append({"case": row["case"], "finding": row["finding"], "as_of": as_of, "confidence": value,
                    "original_n": row["original_n"], "original_p": row["original_p"], "rules": rules_name,
                    "rules_sha256": rules_sha, "note": note})
    return out


# --- scoring ------------------------------------------------------------------------------


@dataclass
class Score:
    n: int
    base_rate: float
    brier: float
    brier_constant: float  # always predicting the base rate of an earlier sample (see PLAN.md)
    log_loss: float
    auc: float
    brier_gain_interval: tuple[float, float]  # bootstrap 95% interval for brier_constant - brier, resampling papers
    calibration: list[tuple[float, float, float, float, int]]  # (low, high, mean prediction, share replicated, n)
    papers: int = 0  # the papers the findings come from: the bootstrap's unit
    auc_sample_size: float = math.nan  # a comparison, on the same cases: the original's n alone, larger first
    auc_p_value: float = math.nan  # the other: the original's p alone, smaller first
    dropped: list[tuple[str, str]] = field(default_factory=list)  # (case, why it wasn't scored)

    # The pass test in validation/PLAN.md. It lives here so the freeze pins it with the code that scores.

    @property
    def brier_passes(self) -> bool:
        """Criterion 1: the Brier score beats the constant's, and the interval for the improvement lies above zero."""
        return self.brier < self.brier_constant and self.brier_gain_interval[0] > 0

    @property
    def auc_passes(self) -> bool:
        """Criterion 2: the AUC is above 0.5 and above both comparisons. Equal isn't above, and an AUC that can't be
        worked out (every case had the same outcome) is NaN, which is above nothing."""
        return self.auc > 0.5 and self.auc > self.auc_sample_size and self.auc > self.auc_p_value

    @property
    def passes(self) -> bool:
        """Both criteria hold. Anything else is a fail."""
        return self.brier_passes and self.auc_passes


def brier(p: list[float], y: list[int]) -> float:
    return sum((a - b) ** 2 for a, b in zip(p, y, strict=True)) / len(p)


def log_loss(p: list[float], y: list[int], eps: float = 1e-6) -> float:
    return -sum(b * math.log(max(a, eps)) + (1 - b) * math.log(max(1 - a, eps)) for a, b in zip(p, y, strict=True)) / len(p)


def auc(p: list[float], y: list[int]) -> float:
    """The chance that a case that replicated got a higher number than one that didn't (ties count half)."""
    pos = [a for a, b in zip(p, y, strict=True) if b == 1]
    neg = [a for a, b in zip(p, y, strict=True) if b == 0]
    if not pos or not neg:
        return float("nan")
    wins = sum(1.0 if a > b else 0.5 if a == b else 0.0 for a in pos for b in neg)
    return wins / (len(pos) * len(neg))


def calibration(p: list[float], y: list[int], bins: int = 5) -> list[tuple[float, float, float, float, int]]:
    out = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        members = [(a, b) for a, b in zip(p, y, strict=True) if lo <= a < hi or (i == bins - 1 and a == 1.0)]
        if members:
            out.append((lo, hi, sum(a for a, _ in members) / len(members), sum(b for _, b in members) / len(members),
                        len(members)))
    return out


def score(root: Path | str, predictions: list[dict], outcomes: list[dict], rules_name: str, constant: float,
          seed: int = 1, draws: int = 2000) -> Score:
    """outcomes rows: case, outcome (success or failure). constant: the earlier sample's replication rate."""
    problems = check_freeze(root, rules_name)
    frozen_sha = fingerprints(root, rules_name)["rules_sha256"]
    stale = [row["case"] for row in predictions if row["rules_sha256"] != frozen_sha]
    if stale:
        problems.append(f"{len(stale)} predictions were made under different rules ({', '.join(stale[:5])})")
    if problems:
        raise PermissionError("Scoring refused: " + "; ".join(problems))
    by_case = {row["case"]: row["outcome"] for row in outcomes}
    used, dropped = [], []
    for row in predictions:
        outcome = by_case.get(row["case"])
        if not row["confidence"]:
            dropped.append((row["case"], row.get("note") or "no prediction"))
        elif outcome not in ("success", "failure"):  # PLAN.md: dropped, and listed with the value
            dropped.append((row["case"], "no outcome" if outcome is None else f"outcome {outcome!r}"))
        else:
            used.append(row)
    if not used:
        raise ValueError("no prediction has a usable outcome")
    lacking = [row["case"] for row in used if not all(row.get(c) for c in COMPARISONS)]
    if lacking:
        raise ValueError(f"criterion 2 can't be judged: {len(lacking)} predictions lack the original's n or p "
                         f"({', '.join(lacking[:5])}). They should have come from `cfx cases`, through `cfx predict`.")
    p = [float(row["confidence"]) for row in used]
    y = [1 if by_case[row["case"]] == "success" else 0 for row in used]
    papers = [source_of(row["finding"]) for row in used]
    interval = brier_gain_interval(p, y, papers, constant, seed, draws)
    by_n = auc([float(row["original_n"]) for row in used], y)  # larger samples rank higher
    by_p = auc([-float(row["original_p"]) for row in used], y)  # smaller p-values rank higher
    return Score(len(p), sum(y) / len(y), brier(p, y), brier([constant] * len(p), y), log_loss(p, y), auc(p, y),
                 interval, calibration(p, y), len(set(papers)), by_n, by_p, dropped)


def brier_gain_interval(p: list[float], y: list[int], papers: list[str], constant: float, seed: int = 1,
                        draws: int = 2000) -> tuple[float, float]:
    """Bootstrap 95% interval for (Brier of the constant) - (Brier of the predictions).

    Findings from one paper aren't independent, so each draw resamples whole papers, with replacement, and
    takes every finding of each paper drawn (validation/PLAN.md).
    """
    by_paper: dict[str, list[int]] = {}
    for i, paper in enumerate(papers):
        by_paper.setdefault(paper, []).append(i)
    keys = sorted(by_paper)
    rng = random.Random(seed)
    gains = []
    for _ in range(draws):
        idx = [i for _ in keys for i in by_paper[keys[rng.randrange(len(keys))]]]
        bp, by = [p[i] for i in idx], [y[i] for i in idx]
        gains.append(brier([constant] * len(bp), by) - brier(bp, by))
    gains.sort()
    return gains[int(0.025 * draws)], gains[int(0.975 * draws) - 1]
