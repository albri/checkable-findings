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


def _freeze(root: Path, sample: list[dict]) -> None:
    validation.write_csv(root / "validation" / "sample.csv", sample)
    validation.write_freeze(root, "AB")


def _scored(root: Path, cases: list[tuple], draws: int = 200, **score_options) -> validation.Score:
    """cases: (finding, confidence, original n, original p, outcome[, es_o, es_r]). Findings needn't be in the
    corpus: the confidence is set by hand after predicting, as if the rules had given it."""
    sample = [{"case": f"F{i}", "finding": c[0], "replication_year": "2016", "replication": "",
               "original_n": c[2], "original_p": c[3]} for i, c in enumerate(cases)]
    predictions = validation.predict(root, sample)
    for row, c in zip(predictions, cases, strict=True):
        row["confidence"] = c[1]
    outcomes = [{"case": f"F{i}", "outcome": c[4], **({"es_o": c[5], "es_r": c[6]} if len(c) > 5 else {})}
                for i, c in enumerate(cases)]
    _freeze(root, sample)
    return validation.score(root, predictions, outcomes, draws=draws, **score_options)


def test_predictions_use_only_what_came_before(root):
    [row] = validation.predict(root, SAMPLE)
    assert row["as_of"] == 2015
    assert float(row["confidence"]) == pytest.approx(0.60)  # not yet contradicted by rep2016
    assert row["rules_sha256"] == validation.fingerprints(root)["rules_sha256"]
    assert row["corpus_sha256"] == validation.corpus_fingerprint(root)
    assert (row["original_n"], row["original_p"]) == ("72", "0.01")  # the comparisons, written down beside it


def test_predict_refuses_a_sample_without_the_comparisons(root):
    """Otherwise the gap would first show up at scoring, once the outcomes are known."""
    with pytest.raises(ValueError, match="checkable cases"):
        validation.predict(root, [{**SAMPLE[0], "original_p": ""}])


def test_a_finding_missing_from_the_corpus_gets_no_number(root):
    [row] = validation.predict(root, [{**SAMPLE[0], "finding": "hart2007.f9"}])
    assert row["confidence"] == "" and "isn't in the corpus" in row["note"]


def test_scoring_is_refused_before_a_freeze(root):
    predictions = validation.predict(root, SAMPLE)
    with pytest.raises(PermissionError, match="isn't frozen"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}])


def test_a_freeze_needs_the_sample(root):
    with pytest.raises(ValueError, match="checkable cases"):
        validation.write_freeze(root, "AB")


def test_a_freeze_is_written_once_and_must_still_match(root):
    _freeze(root, SAMPLE)
    assert validation.freeze_path(root) == root / "validation" / "freeze.yaml"
    assert validation.check_freeze(root) == []
    with pytest.raises(ValueError, match="never redone"):
        validation.write_freeze(root, "AB")
    rules = root / "rules" / "rules.yaml"
    rules.write_text(rules.read_text() + "\n# a change\n")
    assert validation.check_freeze(root) == ["rules/rules.yaml has changed since the freeze"]
    plan = root / "validation" / "PLAN.md"
    plan.write_text(plan.read_text() + "\nA late change.\n")
    assert "validation/PLAN.md has changed since the freeze" in validation.check_freeze(root)


def test_a_freeze_pins_the_corpus_and_the_sample(root):
    """A record edited, or a case added, after the freeze would change what is scored."""
    _freeze(root, SAMPLE)
    hart = root / "extracted" / "hart2007.yaml"
    hart.write_text(hart.read_text() + "\n# a late edit\n")
    validation.write_csv(root / "validation" / "sample.csv", [*SAMPLE, {**SAMPLE[0], "case": "F2"}])
    problems = validation.check_freeze(root)
    assert "the corpus (.) has changed since the freeze" in problems
    assert "validation/sample.csv has changed since the freeze" in problems


def test_a_freeze_pins_the_rulebook_predict_reads(root):
    """A test corpus that carries its own rulebook is judged under it, so that is the file the freeze pins;
    otherwise predictions made from it would never match the freeze."""
    corpus = root / "validation" / "corpus"
    shutil.copytree(TOY, corpus)
    own = corpus / "rules" / "rules.yaml"
    own.write_text(own.read_text(encoding="utf-8") + "\n# the test corpus's own copy\n", encoding="utf-8")
    pinned = validation.fingerprints(root)
    assert pinned["rules_file"] == "validation/corpus/rules/rules.yaml"
    (row,) = validation.predict(corpus, SAMPLE)
    assert row["rules_sha256"] == pinned["rules_sha256"]
    assert row["corpus_sha256"] == pinned["corpus_sha256"]


def test_the_corpus_fingerprint_skips_private_copies(root):
    before = validation.corpus_fingerprint(root)
    (root / "sources" / ".cache").mkdir(parents=True, exist_ok=True)
    (root / "sources" / ".cache" / "paper.pdf").write_bytes(b"%PDF a private copy")
    (root / "judged").mkdir(exist_ok=True)
    (root / "judged" / "REPORT.md").write_text("output, not a record\n")
    assert validation.corpus_fingerprint(root) == before


def test_a_freeze_pins_the_scoring_code_too(root):
    """The pass test (AUC, its intervals) must not change once outcomes are seen."""
    pinned = validation.fingerprints(root)["code_sha256"]
    assert {"confidence.py", "checks.py", "lineup.py", "validation.py", "fred.py"} <= set(pinned)


def test_predictions_made_under_other_rules_or_from_another_corpus_are_refused(root):
    predictions = validation.predict(root, SAMPLE)
    predictions[0]["rules_sha256"] = "0" * 64
    predictions[0]["corpus_sha256"] = "1" * 64
    _freeze(root, SAMPLE)
    with pytest.raises(PermissionError, match="made under different rules.*made from a different corpus"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}])


def test_predictions_must_cover_the_frozen_sample(root):
    predictions = validation.predict(root, SAMPLE)
    _freeze(root, [*SAMPLE, {**SAMPLE[0], "case": "F2"}])
    with pytest.raises(PermissionError, match="don't match validation/sample.csv"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}])


def test_the_measures():
    p, y = [0.9, 0.8, 0.3, 0.2, 0.5], [1, 1, 0, 0, 1]
    assert validation.brier(p, y) == pytest.approx((0.01 + 0.04 + 0.09 + 0.04 + 0.25) / 5)
    assert validation.auc(p, y) == pytest.approx(1.0)
    assert validation.auc([0.5, 0.5], [1, 0]) == pytest.approx(0.5)
    assert validation.auc([0.2, 0.8], [1, 0]) == pytest.approx(0.0)
    bands = validation.calibration([0.1, 0.15, 0.9, 1.0], [0, 1, 1, 1], bins=5)
    assert bands[0][2:] == pytest.approx((0.125, 0.5, 2))
    assert bands[-1][2:] == pytest.approx((0.95, 1.0, 2))
    assert validation.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert validation.spearman([1, 1, 2, 2], [4, 3, 2, 1]) == pytest.approx(-math.sqrt(0.8))  # ties at their average
    assert math.isnan(validation.spearman([1, 1, 1], [1, 2, 3]))


def test_the_logistic_fit_recovers_a_known_relation():
    x = [i / 100 for i in range(100)] * 20
    y = [1 if (j * 7919) % 100 < 100 * (1 / (1 + math.exp(-(-2 + 4 * xi)))) else 0 for j, xi in enumerate(x)]
    a, b = validation.logistic_fit(x, y)
    assert a == pytest.approx(-2, abs=0.4) and b == pytest.approx(4, abs=0.7)


def test_leaving_one_paper_out_never_uses_that_papers_outcomes():
    p, y, papers = [0.2, 0.2, 0.8, 0.8, 0.5], [0, 0, 1, 1, 1], ["a", "a", "b", "b", "c"]
    recalibrated, base = validation.leave_one_paper_out(p, y, papers)
    assert base == pytest.approx([1.0, 1.0, 1 / 3, 1 / 3, 0.5])  # the other papers' share replicated
    flipped = validation.leave_one_paper_out(p, [1, 1, 1, 1, 1], papers)[0]
    assert flipped[2:4] != recalibrated[2:4] and flipped[4] != recalibrated[4]
    one = validation.leave_one_paper_out([0.2, 0.8], [0, 1], ["a", "a"])
    assert all(math.isnan(v) for v in one[0] + one[1])


def test_the_bootstrap_resamples_whole_papers():
    """Four findings from one paper: every draw takes that paper whole, so the interval has no width.
    Resampling findings one by one would give a wide interval here."""
    p, y = [0.9, 0.8, 0.2, 0.1], [1, 0, 1, 0]

    def gain(idx):
        return validation.brier([0.36] * len(idx), [y[i] for i in idx]) - validation.brier([p[i] for i in idx],
                                                                                         [y[i] for i in idx])

    one_paper = validation.paper_interval(["a2008"] * 4, gain, draws=500)
    assert one_paper[0] == pytest.approx(one_paper[1])
    four_papers = validation.paper_interval(["a", "b", "c", "d"], gain, draws=500)
    assert four_papers[1] - four_papers[0] > 0.1


def test_scoring_after_a_freeze(root):
    cases = [(f"p{i}2010.f1", c, n, p, o) for i, (c, n, p, o) in enumerate([
        ("0.9", "40", "0.001", "success"), ("0.8", "200", "0.04", "success"), ("0.7", "150", "0.01", "success"),
        ("0.6", "60", "0.03", "success"), ("0.4", "300", "0.002", "failure"), ("0.3", "30", "0.03", "failure"),
        ("0.2", "100", "0.02", "failure"), ("0.1", "80", "0.005", "failure")])]
    s = _scored(root, cases)
    assert (s.n, s.papers, s.base_rate) == (8, 8, 0.5)
    assert s.auc == 1.0 and s.auc_interval == (1.0, 1.0)  # every draw that has both outcomes ranks them perfectly
    assert s.auc_sample_size == pytest.approx(8 / 16)
    assert s.auc_p_value == pytest.approx(6.5 / 16)  # .03 against .03 is a tie
    assert s.discriminates and s.above_comparisons and s.passes
    assert s.brier_raw == pytest.approx(sum((c - o) ** 2 for c, o in zip(
        [0.9, 0.8, 0.7, 0.6, 0.4, 0.3, 0.2, 0.1], [1, 1, 1, 1, 0, 0, 0, 0], strict=True)) / 8)
    assert s.brier < s.brier_base_rate  # recalibrated without each paper, still better than the base rate
    assert math.isnan(s.shrinkage) and s.shrinkage_n == 0  # no effect sizes given


def test_the_comparisons_rank_larger_samples_and_smaller_p_values_first(root):
    cases = [(f"p{i}2010.f1", "0.6", n, p, o) for i, (n, p, o) in enumerate([
        ("300", "0.04", "success"), ("200", "0.03", "success"), ("40", "0.002", "failure"), ("30", "0.001", "failure")])]
    s = _scored(root, cases, draws=50)
    assert s.auc_sample_size == pytest.approx(1.0)  # the two largest samples replicated
    assert s.auc_p_value == pytest.approx(0.0)  # the two smallest p-values didn't
    assert s.auc == pytest.approx(0.5)  # every prediction is 0.60: all ties
    assert not s.discriminates and not s.above_comparisons


def test_shrinkage_is_the_rank_correlation_with_the_effect_kept(root):
    cases = [(f"p{i}2010.f1", c, "100", "0.01", "success", "0.4", r)
             for i, (c, r) in enumerate([("0.8", "0.36"), ("0.6", "0.2"), ("0.4", "0.1"), ("0.2", "0.0")])]
    cases.append(("p92010.f1", "0.1", "100", "0.01", "failure", "", "0.1"))  # no original effect: left out
    s = _scored(root, cases, draws=50)
    assert s.shrinkage_n == 4 and s.shrinkage == pytest.approx(1.0)


def _score(**changes) -> validation.Score:
    """A score that passes both criteria, with some fields changed."""
    fields = {"n": 60, "papers": 50, "base_rate": 0.35, "auc": 0.70, "auc_interval": (0.58, 0.81),
              "auc_sample_size": 0.65, "auc_p_value": 0.60, "gap_sample_size_interval": (-0.05, 0.15),
              "gap_p_value_interval": (0.01, 0.20), "brier": 0.20, "brier_base_rate": 0.23,
              "brier_gain_interval": (0.01, 0.05), "brier_raw": 0.25, "log_loss": 0.6, "calibration": []}
    return validation.Score(**{**fields, **changes})


def test_the_verdict_needs_both_criteria():
    assert _score().passes
    assert not _score(auc_interval=(0.49, 0.81)).passes  # above 0.5, but not clearly
    assert not _score(auc_sample_size=0.72).passes  # sample size alone ranks better
    assert not _score(auc_p_value=0.70).passes  # equal isn't above
    assert not _score(auc=math.nan, auc_interval=validation.NO_INTERVAL, auc_sample_size=math.nan,
                      auc_p_value=math.nan).passes  # one outcome only
    assert _score(brier=0.30).passes  # the Brier score is secondary: it doesn't decide


def test_whether_the_rules_add_to_a_comparison():
    assert validation.gap_verdict((0.01, 0.20)) == "yes"
    assert validation.gap_verdict((-0.20, -0.01)) == "no"
    assert validation.gap_verdict((-0.05, 0.15)) == "can't tell"
    assert validation.gap_verdict(validation.NO_INTERVAL) == "can't tell"


def test_cases_without_a_usable_outcome_are_listed_not_scored(root):
    sample = [{**SAMPLE[0], "case": c} for c in ("F1", "F2", "F3", "F4", "F5")]
    sample[3]["finding"] = "hart2007.f9"  # not in the corpus
    predictions = validation.predict(root, sample)
    outcomes = [{"case": "F1", "outcome": "success"}, {"case": "F2", "outcome": "failure"},
                {"case": "F3", "outcome": "OS not significant"}, {"case": "F4", "outcome": "success"}]
    _freeze(root, sample)
    s = validation.score(root, predictions, outcomes, draws=50)
    assert s.n == 2
    assert s.dropped == [("F3", "outcome 'OS not significant'"),
                         ("F4", "hart2007.f9 isn't in the corpus as of 2015"),
                         ("F5", "no outcome")]


def test_scoring_needs_the_comparisons(root):
    predictions = validation.predict(root, SAMPLE)
    predictions[0]["original_n"] = ""  # a predictions file written before predict carried them
    _freeze(root, SAMPLE)
    with pytest.raises(ValueError, match="criterion 2 can't be judged"):
        validation.score(root, predictions, [{"case": "F1", "outcome": "failure"}])


def test_commands(root, capsys):
    assert cli.main(["--root", str(root), "freeze"]) == 0
    assert "Not frozen" in capsys.readouterr().out
    assert not validation.freeze_path(root).exists()
    sample = root / "validation" / "sample.csv"
    predictions = root / "validation" / "predictions.csv"
    validation.write_csv(sample, [{k: v for k, v in SAMPLE[0].items() if k != "original_n"}])
    assert cli.main(["--root", str(root), "predict", "--sample", str(sample), "--out", str(predictions)]) == 1
    assert "checkable cases" in capsys.readouterr().err
    validation.write_csv(sample, SAMPLE)
    assert cli.main(["--root", str(root), "predict", "--sample", str(sample), "--out", str(predictions)]) == 0
    outcomes = root / "validation" / "outcomes.csv"
    validation.write_csv(outcomes, [{"case": "F1", "outcome": "failure"}])
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 1
    assert "Scoring refused" in capsys.readouterr().err
    assert cli.main(["--root", str(root), "freeze", "--confirm"]) == 1  # needs --by
    assert cli.main(["--root", str(root), "freeze", "--confirm", "--by", "AB"]) == 0
    assert cli.main(["--root", str(root), "score", "--outcomes", str(outcomes)]) == 0
    out = capsys.readouterr().out
    assert "1 case from 1 paper; 0% replicated." in out
    assert "1. The AUC's interval lies above 0.5: no" in out  # one outcome only: no AUC
    assert "The rules fail the pilot." in out
    assert "Shrinkage: not worked out" in out
