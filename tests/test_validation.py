"""The replication test: freeze first, predict blind, score only under the freeze."""

from __future__ import annotations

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


SAMPLE = [{"case": "F1", "finding": "hart2007.f1", "replication_year": "2016", "replication": "rep2016"}]


def test_predictions_use_only_what_came_before(root):
    [row] = validation.predict(root, SAMPLE, "v0")
    assert row["as_of"] == 2015
    assert float(row["confidence"]) == pytest.approx(0.60)  # not yet contradicted by rep2016
    assert row["rules_sha256"] == validation.fingerprints(root, "v0")["rules_sha256"]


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
    sample = [{"case": f"F{i}", "finding": "hart2007.f1", "replication_year": "2016", "replication": "rep2016"}
              for i in range(4)]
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


def test_commands(root, capsys):
    assert cli.main(["--root", str(root), "freeze"]) == 0
    assert "Not frozen" in capsys.readouterr().out
    assert not (root / "rules" / "v0.freeze.yaml").exists()
    sample = root / "validation" / "sample.csv"
    validation.write_csv(sample, SAMPLE)
    assert cli.main(["--root", str(root), "predict", "--sample", str(sample)]) == 0
    outcomes = root / "validation" / "outcomes.csv"
    validation.write_csv(outcomes, [{"case": "F1", "outcome": "failure"}])
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 1
    assert "Scoring refused" in capsys.readouterr().err
    assert cli.main(["--root", str(root), "freeze", "--confirm"]) == 1  # needs --by
    assert cli.main(["--root", str(root), "freeze", "--confirm", "--by", "AB"]) == 0
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 0
    assert "1 case from 1 paper; 0% replicated." in capsys.readouterr().out
