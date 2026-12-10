"""The replication test: freeze first, predict blind, score only under the freeze."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import pytest

from checkable_findings import cli, validation

TOY = Path(__file__).parent / "fixtures" / "toy"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    (root / "validation").mkdir()
    shutil.copy(REPO / "validation" / "PLAN.md", root / "validation" / "PLAN.md")
    return root


SAMPLE = [{"case": "F1", "finding": "hart2007.f1", "replication_year": "2016", "replication": "rep2016",
           "original_n": "72", "original_p": "0.01"}]


def test_predictions_use_only_what_came_before(root):
    [row] = validation.predict(root, SAMPLE, "v0")
    assert row["as_of"] == 2015
    assert float(row["confidence"]) == pytest.approx(0.60)  # not yet contradicted by rep2016
    assert row["rules_sha256"] == validation.fingerprints(root, "v0")["rules_sha256"]
    assert (row["original_n"], row["original_p"]) == ("72", "0.01")  # the comparisons, written down beside it


def test_predict_refuses_a_sample_without_the_comparisons(root):
    """Otherwise the gap would first show up at scoring, once the outcomes are known."""
    with pytest.raises(ValueError, match="cfx cases"):
        validation.predict(root, [{**SAMPLE[0], "original_p": ""}], "v0")


def test_a_finding_missing_from_the_corpus_gets_no_number(root):
    [row] = validation.predict(root, [{**SAMPLE[0], "finding": "hart2007.f9"}], "v0")
    assert row["confidence"] == "" and "isn't in the corpus" in row["note"]


def test_scoring_is_refused_before_a_freeze(root):
    predictions = validation.predict(root, SAMPLE, "v0")
    with pytest.raises(PermissionError, match="aren't frozen"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}], "v0", 0.36)


def test_a_freeze_is_written_once_and_must_still_match(root):
    path = validation.write_freeze(root, "v0", "AB")
    assert path == root / "rules" / "v0.freeze.yaml"
    assert validation.check_freeze(root, "v0") == []
    with pytest.raises(ValueError, match="never redone"):
        validation.write_freeze(root, "v0", "AB")
    rules = root / "rules" / "v0.yaml"
    rules.write_text(rules.read_text() + "\n# a change\n")
    assert validation.check_freeze(root, "v0") == ["rules/v0.yaml has changed since it was frozen"]
    plan = root / "validation" / "PLAN.md"
    plan.write_text(plan.read_text() + "\nA late change.\n")
    assert "validation/PLAN.md has changed since the freeze" in validation.check_freeze(root, "v0")


def test_a_freeze_pins_the_scoring_code_too(root):
    """The pass test (Brier interval, AUC) must not change once outcomes are seen."""
    pinned = validation.fingerprints(root, "v0")["code_sha256"]
    assert {"confidence.py", "checks.py", "validation.py", "fred.py"} <= set(pinned)


def test_predictions_made_under_other_rules_are_refused(root):
    predictions = validation.predict(root, SAMPLE, "v0")
    predictions[0]["rules_sha256"] = "0" * 64
    validation.write_freeze(root, "v0", "AB")
    with pytest.raises(PermissionError, match="made under different rules"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}], "v0", 0.36)


def test_the_measures():
    p, y = [0.9, 0.8, 0.3, 0.2, 0.5], [1, 1, 0, 0, 1]
    assert validation.brier(p, y) == pytest.approx((0.01 + 0.04 + 0.09 + 0.04 + 0.25) / 5)
    assert validation.auc(p, y) == pytest.approx(1.0)
    assert validation.auc([0.5, 0.5], [1, 0]) == pytest.approx(0.5)
    assert validation.auc([0.2, 0.8], [1, 0]) == pytest.approx(0.0)
    bands = validation.calibration([0.1, 0.15, 0.9, 1.0], [0, 1, 1, 1], bins=5)
    assert bands[0][2:] == pytest.approx((0.125, 0.5, 2))
    assert bands[-1][2:] == pytest.approx((0.95, 1.0, 2))


def test_the_bootstrap_resamples_whole_papers():
    """Four findings from one paper: every draw takes that paper whole, so the interval has no width.
    Resampling findings one by one would give a wide interval here."""
    p, y = [0.9, 0.8, 0.2, 0.1], [1, 0, 1, 0]
    one_paper = validation.brier_gain_interval(p, y, ["a2008"] * 4, 0.36, draws=500)
    assert one_paper[0] == pytest.approx(one_paper[1])
    four_papers = validation.brier_gain_interval(p, y, ["a", "b", "c", "d"], 0.36, draws=500)
    assert four_papers[1] - four_papers[0] > 0.1


def test_scoring_after_a_freeze(root):
    sample = [{**SAMPLE[0], "case": f"F{i}", "original_n": n, "original_p": p}
              for i, (n, p) in enumerate([("40", "0.001"), ("200", "0.04"), ("300", "0.002"), ("30", "0.03")])]
    predictions = validation.predict(root, sample, "v0")
    for row, value in zip(predictions, ["0.9", "0.8", "0.2", "0.1"], strict=True):
        row["confidence"] = value
    outcomes = [{"case": "F0", "outcome": "success"}, {"case": "F1", "outcome": "success"},
                {"case": "F2", "outcome": "failure"}, {"case": "F3", "outcome": "failure"}]
    validation.write_freeze(root, "v0", "AB")
    s = validation.score(root, predictions, outcomes, "v0", 0.36, draws=200)
    assert s.n == 4 and s.papers == 1 and s.base_rate == 0.5 and s.auc == 1.0
    assert s.brier == pytest.approx(0.025)
    assert s.brier_constant == pytest.approx((2 * 0.64**2 + 2 * 0.36**2) / 4)
    assert s.auc_sample_size == pytest.approx(0.5)  # 40 and 200 replicated; 300 and 30 didn't
    assert s.auc_p_value == pytest.approx(0.5)  # .001 and .04 replicated; .002 and .03 didn't
    assert s.brier_passes and s.auc_passes and s.passes


def test_the_comparisons_rank_larger_samples_and_smaller_p_values_first(root):
    sample = [{**SAMPLE[0], "case": f"F{i}", "original_n": n, "original_p": p}
              for i, (n, p) in enumerate([("300", "0.04"), ("200", "0.03"), ("40", "0.002"), ("30", "0.001")])]
    predictions = validation.predict(root, sample, "v0")
    outcomes = [{"case": "F0", "outcome": "success"}, {"case": "F1", "outcome": "success"},
                {"case": "F2", "outcome": "failure"}, {"case": "F3", "outcome": "failure"}]
    validation.write_freeze(root, "v0", "AB")
    s = validation.score(root, predictions, outcomes, "v0", 0.36, draws=50)
    assert s.auc_sample_size == pytest.approx(1.0)  # the two largest samples replicated
    assert s.auc_p_value == pytest.approx(0.0)  # the two smallest p-values didn't
    assert s.auc == pytest.approx(0.5)  # every prediction is 0.60: all ties
    assert not s.auc_passes


def _score(**changes) -> validation.Score:
    """A score that passes both criteria, with some fields changed."""
    fields = {"n": 60, "base_rate": 0.35, "brier": 0.20, "brier_constant": 0.23, "log_loss": 0.6, "auc": 0.70,
              "brier_gain_interval": (0.01, 0.05), "calibration": [], "papers": 50, "auc_sample_size": 0.65,
              "auc_p_value": 0.60}
    return validation.Score(**{**fields, **changes})


def test_the_verdict_needs_both_criteria():
    assert _score().passes
    assert not _score(brier_gain_interval=(-0.01, 0.05)).passes  # better than the constant, but not clearly
    assert not _score(brier=0.24).passes  # worse than the constant
    assert not _score(auc_sample_size=0.72).passes  # sample size alone ranks better
    assert not _score(auc_p_value=0.70).passes  # equal isn't above
    assert not _score(auc=0.45, auc_sample_size=0.40, auc_p_value=0.40).passes  # beats both, but worse than chance
    assert not _score(auc=math.nan, auc_sample_size=math.nan, auc_p_value=math.nan).passes  # one outcome only
    assert not validation.Score(60, 0.35, 0.20, 0.23, 0.6, 0.70, (0.01, 0.05), []).passes  # no comparisons, no pass


def test_cases_without_a_usable_outcome_are_listed_not_scored(root):
    sample = [{**SAMPLE[0], "case": c} for c in ("F1", "F2", "F3", "F4", "F5")]
    sample[3]["finding"] = "hart2007.f9"  # not in the corpus
    predictions = validation.predict(root, sample, "v0")
    outcomes = [{"case": "F1", "outcome": "success"}, {"case": "F2", "outcome": "failure"},
                {"case": "F3", "outcome": "OS not significant"}, {"case": "F4", "outcome": "success"}]
    validation.write_freeze(root, "v0", "AB")
    s = validation.score(root, predictions, outcomes, "v0", 0.36, draws=50)
    assert s.n == 2
    assert s.dropped == [("F3", "outcome 'OS not significant'"),
                         ("F4", "hart2007.f9 isn't in the corpus as of 2015"),
                         ("F5", "no outcome")]


def test_scoring_needs_the_comparisons(root):
    predictions = validation.predict(root, SAMPLE, "v0")
    predictions[0]["original_n"] = ""  # a predictions file written before predict carried them
    validation.write_freeze(root, "v0", "AB")
    with pytest.raises(ValueError, match="criterion 2 can't be judged"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}], "v0", 0.36)


def test_commands(root, capsys):
    assert cli.main(["--root", str(root), "freeze"]) == 0
    assert "Not frozen" in capsys.readouterr().out
    assert not (root / "rules" / "v0.freeze.yaml").exists()
    sample = root / "validation" / "sample.csv"
    validation.write_csv(sample, [{k: v for k, v in SAMPLE[0].items() if k != "original_n"}])
    assert cli.main(["--root", str(root), "predict", "--sample", str(sample)]) == 1
    assert "cfx cases" in capsys.readouterr().err
    validation.write_csv(sample, SAMPLE)
    assert cli.main(["--root", str(root), "predict", "--sample", str(sample)]) == 0
    outcomes = root / "validation" / "outcomes.csv"
    validation.write_csv(outcomes, [{"case": "F1", "outcome": "failure"}])
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 1
    assert "Scoring refused" in capsys.readouterr().err
    assert cli.main(["--root", str(root), "freeze", "--confirm"]) == 1  # needs --by
    assert cli.main(["--root", str(root), "freeze", "--confirm", "--by", "AB"]) == 0
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 0
    out = capsys.readouterr().out
    assert "1 case from 1 paper; 0% replicated." in out
    assert "2. AUC above 0.5 and above both comparisons: no" in out  # one outcome only: no AUC
    assert out.rstrip().endswith("Rules v0 fail.")
