from pathlib import Path

from groundwork import checks
from groundwork.corpus import Corpus


def result(**overrides):
    base = {
        "id": "test2020.r1",
        "label": "a test",
        "sample": "test2020.s1",
        "estimand": {"outcome": {"as_written": "x"}},
        "design": "randomised_experiment",
        "preregistered": True,
        "receipt": {"quote": {"exact": "abc"}},
    }
    base.update(overrides)
    return base


def corpus_with(*results, n=200):
    corpus = Corpus(root=Path("."))
    corpus.samples["test2020.s1"] = {"id": "test2020.s1", "n": n, "population": {"as_written": "x"}}
    for r in results:
        corpus.results[r["id"]] = r
    return corpus


def t_test(statistic, p, df=198):
    return {"kind": "t", "statistic": statistic, "df": [df], "p": p, "design": {"kind": "independent"}}


def test_p_that_recomputes_is_ok():
    assert checks.check_p(result(test=t_test("1.46", ".146"))).status == "ok"


def test_p_off_by_rounding_noise_is_inconsistent_not_a_decision_error():
    finding = checks.check_p(result(test={"kind": "F", "statistic": "0.86", "df": [1, 196], "p": ".362"}))
    assert finding.status == "inconsistent"


def test_p_on_the_wrong_side_of_05_is_a_decision_error():
    finding = checks.check_p(result(test=t_test("1.20", "<.05")))
    assert finding.status == "decision_error"


def test_df_must_fit_the_sample():
    good = result(test=t_test("1.46", ".146"))
    bad = result(test={"kind": "F", "statistic": "762.82", "df": [4, 796], "p": "<.001",
                       "design": {"kind": "mixed_within", "groups": 2, "levels": 5}})
    corpus = corpus_with(good)
    assert checks.check_df(corpus, good).status == "ok"
    note = checks.check_df(corpus, bad)
    assert note.status == "note" and "(4, 792)" in note.message


def test_d_from_means_and_from_t():
    r = result(
        groups={"a": {"n": 100, "mean": ".39", "sd": ".14"}, "b": {"n": 100, "mean": ".36", "sd": ".13"}},
        test=t_test("1.46", ".146"),
        estimate={"measure": "cohens_d", "value": "0.22"},
    )
    assert checks.check_d_from_means(r).status == "ok"  # rounded means allow a wide range
    assert checks.check_d_from_t(r).status == "inconsistent"  # t says 0.21
    r["estimate"]["value"] = "0.21"
    assert checks.check_d_from_t(r).status == "ok"


def figure(rows, error_bars="standard_error"):
    return {
        "id": "test2020.f1",
        "figure": 1,
        "encoding": {"y": "score", "error_bars": error_bars},
        "rows": rows,
        "measured": {"image": "x.png", "method": "test", "pixel_tolerance": 1.5,
                     "calibration": {"value_low": 0, "row_low": 400, "value_high": 10, "row_high": 0}},
        "receipt": {"quote": {"exact": "abc"}},
    }


def test_figure_rows_are_compared_with_the_text_and_error_bars_are_typed():
    r = result(groups={"a": {"n": 100, "mean": "2.19", "sd": "2.50"}, "b": {"n": 100, "mean": "4.69", "sd": "2.67"}})
    corpus = corpus_with(r)
    rows = [
        {"x": "a", "mean": 2.20, "error_half": 0.25, "compare_to": {"result": r["id"], "group": "a"}},
        {"x": "b", "mean": 4.70, "error_half": 2.67, "compare_to": {"result": r["id"], "group": "b"}},
    ]
    findings = checks.check_figure(corpus, figure(rows))
    bars = [f for f in findings if f.check == "bar vs text"]
    types = [f for f in findings if f.check == "error bar type"]
    assert [f.status for f in bars] == ["ok", "ok"]
    assert [f.status for f in types] == ["ok", "inconsistent"]  # the second bar is a standard deviation
    assert "standard deviation" in types[1].message


def test_a_constant_shift_across_bars_is_called_out():
    r = result(groups={"a": {"n": 100, "mean": "2.19", "sd": "2.50"}, "b": {"n": 100, "mean": "7.26", "sd": "2.48"}})
    corpus = corpus_with(r)
    rows = [
        {"x": "a", "series": "s", "mean": 3.20, "compare_to": {"result": r["id"], "group": "a"}},
        {"x": "b", "series": "s", "mean": 8.26, "compare_to": {"result": r["id"], "group": "b"}},
    ]
    findings = checks.check_figure(corpus, figure(rows))
    assert [f.status for f in findings] == ["inconsistent", "inconsistent", "note"]
    assert "same amount" in findings[-1].message


def test_a_meta_analysis_entry_is_compared_with_the_study_itself():
    # Like lurquin2016.r1: d = 0.22, the depletion group remembered slightly more.
    study = result(groups={"depletion": {"n": 100, "mean": ".39", "sd": ".14"},
                           "control": {"n": 100, "mean": ".36", "sd": ".13"}},
                   estimate={"measure": "cohens_d", "value": "0.22"})
    corpus = corpus_with(study)

    def entered(value, positive_means="intervention_lower", to="test2020.r1"):
        dep = {"id": "meta2018.d1", "from": "meta2018.r1", "to": to, "role": "mentions",
               "as_coded": {"measure": "hedges_g", "value": value, "positive_means": positive_means}}
        return checks.check_as_coded(corpus, dep)

    # Positive g means depletion lowered performance, so this study goes in as negative.
    right = entered("-0.22")
    assert right.status == "ok" and "-0.226 to -0.214" in right.message
    flipped = entered("0.22")
    assert flipped.status == "inconsistent" and "opposite sign" in flipped.message
    assert entered("-0.42").status == "inconsistent"
    assert entered("0.22", positive_means="intervention_higher").status == "ok"
    assert entered("-0.22", to="other2019.r1").status == "note"
