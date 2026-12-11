"""The test against replications: freeze, predict, then score.

The order matters, and this module enforces it:

1. **Freeze.** Record fingerprints of the rulebook, the code that applies it and
   scores it, the plan, the corpus the predictions come from and the sample,
   with a date and who agreed. Only a person can do this
   (`checkable freeze --confirm --by NAME`).
2. **Predict.** For each sampled case (an original finding and its
   replication), load the literature as it stood the year before the
   replication, without it, and record the original finding's confidence.
   Predictions carry the fingerprints of the rules and corpus they used, and
   the original's n and p for the two rankings they're compared with. They
   never look at outcomes.
3. **Score.** Compare predictions and the two rankings with replication
   outcomes, and decide the pass test. Refused unless a freeze exists, still
   matches, and every prediction was made under it.

validation/PLAN.md says what is scored and what counts as a pass.
"""

from __future__ import annotations

import csv
import hashlib
import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from . import checks, confidence
from .corpus import SCHEMA_DIR, load, load_rules, rules_path, source_of

CODE_DIR = Path(__file__).resolve().parent
# The code a freeze pins: what turns records into confidence, and what scores it (the pass test lives
# here, so it can't change once outcomes are seen). fred.py reads FReD for the draw and the sample.
CODE_FILES = ("confidence.py", "checks.py", "stats.py", "vocab.py", "corpus.py", "lineup.py", "validation.py",
              "fred.py")
PLAN = SCHEMA_DIR.parent / "validation" / "PLAN.md"
FREEZE = Path("validation") / "freeze.yaml"
SAMPLE = Path("validation") / "sample.csv"
# What a corpus's fingerprint covers: everything a prediction is made from. Folders and files that
# aren't there are skipped; anything under a dot-folder (.cache/, the private copies) never counts.
CORPUS_PARTS = ("sources", "extracted", "vocab", "questions", "reviews", "cases.csv", "review.csv")
# The original's n and p from FReD, which `checkable cases` writes into the sample: the two rankings PLAN.md compares the
# rules with. `predict` copies them beside each confidence, so all three are written down before any outcome is.
COMPARISONS = ("original_n", "original_p")
# Recalibration's logistic fit is held this little towards zero, so it always converges.
RIDGE = 0.001


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _shown(path: Path, root: Path | str) -> str:
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def plan_path(root: Path | str) -> Path:
    path = Path(root) / "validation" / "PLAN.md"
    return path if path.exists() else PLAN


def corpus_root(root: Path | str) -> Path:
    """The corpus the test predicts from: validation/corpus, or the root itself when it has no such folder."""
    path = Path(root) / "validation" / "corpus"
    return path if path.is_dir() else Path(root)


def corpus_fingerprint(corpus: Path | str) -> str:
    """One sha256 over every record a prediction can read: each file's path and its own sha256, in order."""
    corpus = Path(corpus)
    digest = hashlib.sha256()
    for part in CORPUS_PARTS:
        path = corpus / part
        files = [path] if path.is_file() else sorted(f for f in path.rglob("*") if f.is_file()) if path.is_dir() else []
        for file in files:
            rel = file.relative_to(corpus)
            if any(piece.startswith(".") for piece in rel.parts):
                continue
            digest.update(f"{rel.as_posix()}\t{_sha(file)}\n".encode())
    return digest.hexdigest()


def fingerprints(root: Path | str) -> dict:
    """What a freeze pins: the rulebook, the code, the plan, the corpus and the sample. The rulebook is the one
    predict reads: the corpus's own, if it carries one."""
    corpus, sample = corpus_root(root), Path(root) / SAMPLE
    rules = rules_path(corpus)
    return {
        "rules_file": _shown(rules, root),
        "rules_sha256": _sha(rules),
        "code_sha256": {name: _sha(CODE_DIR / name) for name in CODE_FILES},
        "plan_sha256": _sha(plan_path(root)),
        "corpus": _shown(corpus, root),
        "corpus_sha256": corpus_fingerprint(corpus),
        "sample_sha256": _sha(sample) if sample.exists() else None,
    }


def freeze_path(root: Path | str) -> Path:
    return Path(root) / FREEZE


def proposed_freeze(root: Path | str) -> dict:
    return {**fingerprints(root), "proposed": date.today().isoformat()}


def write_freeze(root: Path | str, by: str) -> Path:
    path = freeze_path(root)
    if path.exists():
        raise ValueError(f"{FREEZE.as_posix()} already exists. A freeze is never redone; a changed method is a new test "
                         "on a fresh draw.")
    if not (Path(root) / SAMPLE).exists():
        raise ValueError(f"{SAMPLE.as_posix()} is missing, so there is no sample to freeze. Run `checkable cases` first.")
    record = {**fingerprints(root), "frozen": date.today().isoformat(), "frozen_by": by,
              "statement": ("These rules, this code, this plan, this corpus and this sample were fixed before any "
                            "replication outcome in the sample was looked at.")}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Written by `checkable freeze --confirm`. Never edit; a changed method is a new test.\n"
                    + yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
    return path


def read_freeze(root: Path | str) -> dict | None:
    path = freeze_path(root)
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None


def check_freeze(root: Path | str) -> list[str]:
    """Why scoring isn't allowed yet; empty when it is."""
    record = read_freeze(root)
    if record is None:
        return [(f"the test isn't frozen (no {FREEZE.as_posix()}). A person must run "
                 "`checkable freeze --confirm --by NAME` first.")]
    now = fingerprints(root)
    problems = []
    if record["rules_sha256"] != now["rules_sha256"]:
        problems.append(f"{record['rules_file']} has changed since the freeze")
    for name, sha in record["code_sha256"].items():
        if now["code_sha256"].get(name) != sha:
            problems.append(f"{name} has changed since the freeze")
    if record["plan_sha256"] != now["plan_sha256"]:
        problems.append("validation/PLAN.md has changed since the freeze")
    if record["corpus_sha256"] != now["corpus_sha256"]:
        problems.append(f"the corpus ({record['corpus']}) has changed since the freeze")
    if record["sample_sha256"] != now["sample_sha256"]:
        problems.append(f"{SAMPLE.as_posix()} has changed since the freeze")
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


def predict(root: Path | str, sample: list[dict]) -> list[dict]:
    """root: the corpus the predictions come from. sample rows: case (the FReD pair's label), finding (the original
    finding's id), replication_year, replication (its source id, if in the corpus), original_n and original_p (the
    comparisons). Each prediction uses the literature as of the year before the replication, without it."""
    missing = [row.get("case", "?") for row in sample if not all(row.get(c) for c in COMPARISONS)]
    if missing:
        # Refused here rather than at scoring, so the gap can't first show up once outcomes exist.
        raise ValueError(f"{len(missing)} sample row{'s' if len(missing) != 1 else ''} lack the original's n or p "
                         f"({', '.join(missing[:5])}). Rerun `checkable cases --fred <fred.csv>`, then predict.")
    rules = load_rules(root)
    rules_sha, corpus_sha = _sha(rules_path(root)), corpus_fingerprint(root)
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
                    "original_n": row["original_n"], "original_p": row["original_p"], "rules": rules["name"],
                    "rules_sha256": rules_sha, "corpus_sha256": corpus_sha, "note": note})
    return out


# --- scoring ------------------------------------------------------------------------------

Interval = tuple[float, float]
NO_INTERVAL: Interval = (math.nan, math.nan)


@dataclass
class Score:
    n: int
    papers: int  # the papers the findings come from: the bootstrap's unit
    base_rate: float
    # The main test: does the confidence rank findings that replicated above findings that didn't?
    auc: float
    auc_interval: Interval  # bootstrap 95% interval, resampling papers
    auc_sample_size: float  # a comparison, on the same cases: the original's n alone, larger first
    auc_p_value: float  # the other: the original's p alone, smaller first
    gap_sample_size_interval: Interval  # for AUC - auc_sample_size, resampling papers
    gap_p_value_interval: Interval  # for AUC - auc_p_value
    # Secondary: the confidence recalibrated, leaving out each paper in turn, against the base rate the same way.
    brier: float
    brier_base_rate: float
    brier_gain_interval: Interval  # for brier_base_rate - brier, resampling papers
    brier_raw: float  # the confidence read as a probability, without recalibration
    log_loss: float  # of the recalibrated predictions
    calibration: list[tuple[float, float, float, float, int]]  # raw confidence: (low, high, mean, share replicated, n)
    # Secondary: does higher confidence go with less shrinkage (replication effect / original effect, both as r)?
    shrinkage: float = math.nan  # Spearman correlation
    shrinkage_interval: Interval = NO_INTERVAL
    shrinkage_n: int = 0
    dropped: list[tuple[str, str]] = field(default_factory=list)  # (case, why it wasn't scored)

    # The pass test in validation/PLAN.md. It lives here so the freeze pins it with the code that scores.

    @property
    def discriminates(self) -> bool:
        """Criterion 1: the AUC's interval lies above 0.5. An AUC that can't be worked out (every case had the same
        outcome) is NaN, which is above nothing."""
        return self.auc_interval[0] > 0.5

    @property
    def above_comparisons(self) -> bool:
        """Criterion 2: the AUC is above both comparisons on the same cases. Equal isn't above."""
        return self.auc > self.auc_sample_size and self.auc > self.auc_p_value

    @property
    def passes(self) -> bool:
        """Both criteria hold. Anything else is a fail."""
        return self.discriminates and self.above_comparisons


def gap_verdict(interval: Interval) -> str:
    """Whether the rules add to a comparison: 'yes' when the gap's interval lies above zero, 'no' when it lies below,
    otherwise "can't tell". The pilot isn't sized to settle this; the confirmatory draw is."""
    lo, hi = interval
    return "yes" if lo > 0 else "no" if hi < 0 else "can't tell"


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


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1  # ties share the average rank
        i = j + 1
    return ranks


def spearman(a: list[float], b: list[float]) -> float:
    """Rank correlation, ties at their average rank. NaN when either side has no spread."""
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    va, vb = sum((x - ma) ** 2 for x in ra), sum((y - mb) ** 2 for y in rb)
    return cov / math.sqrt(va * vb) if va > 0 and vb > 0 else float("nan")


def _sigmoid(z: float) -> float:
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def logistic_fit(x: list[float], y: list[int], ridge: float = RIDGE) -> tuple[float, float]:
    """(a, b) for P(y = 1) = 1 / (1 + exp(-(a + b x))), by Newton's method, both held towards zero by `ridge`."""
    a = b = 0.0
    for _ in range(100):
        ga, gb, haa, hab, hbb = -ridge * a, -ridge * b, ridge, 0.0, ridge
        for xi, yi in zip(x, y, strict=True):
            p = _sigmoid(a + b * xi)
            w = p * (1 - p)
            ga, gb = ga + yi - p, gb + (yi - p) * xi
            haa, hab, hbb = haa + w, hab + w * xi, hbb + w * xi * xi
        det = haa * hbb - hab * hab
        da, db = (hbb * ga - hab * gb) / det, (haa * gb - hab * ga) / det
        a, b = a + da, b + db
        if abs(da) + abs(db) < 1e-12:
            break
    return a, b


def _by_paper(papers: list[str]) -> dict[str, list[int]]:
    by_paper: dict[str, list[int]] = {}
    for i, paper in enumerate(papers):
        by_paper.setdefault(paper, []).append(i)
    return by_paper


def leave_one_paper_out(p: list[float], y: list[int], papers: list[str]) -> tuple[list[float], list[float]]:
    """(recalibrated predictions, base-rate predictions). Each finding's are fitted on the other papers only: a
    logistic fit of outcome on confidence, and the share of the other papers' findings that replicated. NaN for
    every finding when there is only one paper."""
    recalibrated, base = [math.nan] * len(p), [math.nan] * len(p)
    for paper, members in _by_paper(papers).items():
        train = [i for i in range(len(p)) if papers[i] != paper]
        if not train:
            continue
        a, b = logistic_fit([p[i] for i in train], [y[i] for i in train])
        rate = sum(y[i] for i in train) / len(train)
        for i in members:
            recalibrated[i], base[i] = _sigmoid(a + b * p[i]), rate
    return recalibrated, base


def paper_interval(papers: list[str], statistic: Callable[[list[int]], float], seed: int = 1,
                   draws: int = 2000) -> Interval:
    """Bootstrap 95% interval for a statistic of the findings. Findings from one paper aren't independent, so each
    draw resamples whole papers, with replacement, and takes every finding of each paper drawn
    (validation/PLAN.md). Draws where the statistic can't be worked out (NaN) are left out."""
    by_paper = _by_paper(papers)
    keys = sorted(by_paper)
    rng = random.Random(seed)
    values = []
    for _ in range(draws):
        idx = [i for _ in keys for i in by_paper[keys[rng.randrange(len(keys))]]]
        value = statistic(idx)
        if not math.isnan(value):
            values.append(value)
    if not values:
        return NO_INTERVAL
    values.sort()
    return values[int(0.025 * len(values))], values[max(int(0.975 * len(values)) - 1, 0)]


def score(root: Path | str, predictions: list[dict], outcomes: list[dict], seed: int = 1,
          draws: int = 2000) -> Score:
    """outcomes rows: case, outcome (success or failure), and optionally es_o and es_r (both as r) for shrinkage."""
    problems = check_freeze(root)
    record = read_freeze(root)
    if record:
        stale = [row["case"] for row in predictions if row["rules_sha256"] != record["rules_sha256"]]
        if stale:
            problems.append(f"{len(stale)} predictions were made under different rules ({', '.join(stale[:5])})")
        elsewhere = [row["case"] for row in predictions if row.get("corpus_sha256") != record["corpus_sha256"]]
        if elsewhere:
            problems.append(f"{len(elsewhere)} predictions were made from a different corpus "
                            f"({', '.join(elsewhere[:5])})")
    sample = Path(root) / SAMPLE
    if sample.exists():
        wanted = {(row["case"], row["finding"]) for row in read_csv(sample)}
        made = {(row["case"], row["finding"]) for row in predictions}
        if wanted != made:
            problems.append(f"the predictions don't match {SAMPLE.as_posix()} ({len(wanted - made)} missing, "
                            f"{len(made - wanted)} not in it)")
    if problems:
        raise PermissionError("Scoring refused: " + "; ".join(problems))
    by_case = {row["case"]: row for row in outcomes}
    used, dropped = [], []
    for row in predictions:
        outcome = by_case.get(row["case"], {}).get("outcome")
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
                         f"({', '.join(lacking[:5])}). They should have come from `checkable cases`, through `checkable predict`.")
    p = [float(row["confidence"]) for row in used]
    y = [1 if by_case[row["case"]]["outcome"] == "success" else 0 for row in used]
    papers = [source_of(row["finding"]) for row in used]
    by_n = [float(row["original_n"]) for row in used]  # larger samples rank higher
    by_p = [-float(row["original_p"]) for row in used]  # smaller p-values rank higher

    def pick(values: list[float], idx: list[int]) -> list[float]:
        return [values[i] for i in idx]

    def yy(idx: list[int]) -> list[int]:
        return [y[i] for i in idx]

    auc_interval = paper_interval(papers, lambda idx: auc(pick(p, idx), yy(idx)), seed, draws)
    gap_n = paper_interval(papers, lambda idx: auc(pick(p, idx), yy(idx)) - auc(pick(by_n, idx), yy(idx)), seed, draws)
    gap_p = paper_interval(papers, lambda idx: auc(pick(p, idx), yy(idx)) - auc(pick(by_p, idx), yy(idx)), seed, draws)

    recalibrated, base = leave_one_paper_out(p, y, papers)
    if math.isnan(recalibrated[0]):
        brier_recal = brier_base = log_recal = math.nan
        gain = NO_INTERVAL
    else:
        brier_recal, brier_base, log_recal = brier(recalibrated, y), brier(base, y), log_loss(recalibrated, y)
        gain = paper_interval(papers, lambda idx: brier(pick(base, idx), yy(idx))
                              - brier(pick(recalibrated, idx), yy(idx)), seed, draws)

    shrink_idx, ratio = [], []
    for i, row in enumerate(used):
        effects = by_case[row["case"]]
        try:
            es_o, es_r = float(effects.get("es_o", "")), float(effects.get("es_r", ""))
        except ValueError:
            continue
        if es_o != 0 and not (math.isnan(es_o) or math.isnan(es_r)):
            shrink_idx.append(i)
            ratio.append(es_r / es_o)
    shrinkage, shrinkage_interval = math.nan, NO_INTERVAL
    if len(shrink_idx) >= 3:
        conf = [p[i] for i in shrink_idx]
        shrinkage = spearman(conf, ratio)
        shrinkage_interval = paper_interval([papers[i] for i in shrink_idx],
                                            lambda idx: spearman(pick(conf, idx), pick(ratio, idx)), seed, draws)

    return Score(n=len(p), papers=len(set(papers)), base_rate=sum(y) / len(y),
                 auc=auc(p, y), auc_interval=auc_interval, auc_sample_size=auc(by_n, y), auc_p_value=auc(by_p, y),
                 gap_sample_size_interval=gap_n, gap_p_value_interval=gap_p,
                 brier=brier_recal, brier_base_rate=brier_base, brier_gain_interval=gain, brier_raw=brier(p, y),
                 log_loss=log_recal, calibration=calibration(p, y), shrinkage=shrinkage,
                 shrinkage_interval=shrinkage_interval, shrinkage_n=len(shrink_idx), dropped=dropped)
