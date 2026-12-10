from pathlib import Path

from checkable_findings import checks
from checkable_findings.corpus import Corpus


def finding(**overrides):
    base = {
        "id": "test2020.f1",
        "label": "a test",
        "sample": "test2020.s1",
        "estimand": {"outcome": {"as_written": "x"}},
        "design": {"kind": "randomised_experiment", "preregistered": True},
        "where": [{"form": "text"}],
        "receipt": {"quote": {"exact": "abc"}},
    }
    base.update(overrides)
    return base


def corpus_with(*findings, n=200):
    corpus = Corpus(root=Path("."))
    corpus.extracted["test2020"] = {"source": "test2020", "kind": "paper", "year": 2020}
    corpus.samples["test2020.s1"] = {"id": "test2020.s1", "n": n, "population": {"as_written": "x"}}
    for f in findings:
        corpus.findings[f["id"]] = f
    return corpus


def t_test(statistic, p, df=198):
    return {"kind": "t", "statistic": statistic, "df": [df], "p": p, "design": {"kind": "independent"}}


def test_p_that_recomputes_is_ok():
    assert checks.check_p(finding(test=t_test("1.46", ".146"))).status == "ok"


def test_p_off_by_rounding_noise_is_inconsistent_not_a_decision_error():
    result = checks.check_p(finding(test={"kind": "F", "statistic": "0.86", "df": [1, 196], "p": ".362"}))
    assert result.status == "inconsistent"


def test_p_on_the_wrong_side_of_05_is_a_decision_error():
    result = checks.check_p(finding(test=t_test("1.20", "<.05")))
    assert result.status == "decision_error"


def test_df_must_fit_the_sample():
    good = finding(test=t_test("1.46", ".146"))
    bad = finding(test={"kind": "F", "statistic": "762.82", "df": [4, 796], "p": "<.001",
                       "design": {"kind": "mixed_within", "groups": 2, "levels": 5}})
    corpus = corpus_with(good)
    assert checks.check_df(corpus, good).status == "ok"
    note = checks.check_df(corpus, bad)
    assert note.status == "note" and "(4, 792)" in note.message


def test_an_f_comparing_two_groups_has_one_numerator_df():
    f = finding(test={"kind": "F", "statistic": "4.14", "df": [1, 198], "p": ".043",
                      "design": {"kind": "independent"}})
    assert checks.check_df(corpus_with(f), f).status == "ok"
    paired = finding(test={"kind": "F", "statistic": "26.50", "df": [1, 14], "p": "<.001",
                           "design": {"kind": "paired"}})
    assert checks.check_df(corpus_with(paired, n=15), paired).status == "ok"


def test_a_t_for_one_regression_term_has_one_df():
    term = finding(test={"kind": "t", "statistic": "0.163", "df": [2059], "p": ".871",
                         "design": {"kind": "regression_term", "predictors": 2}})
    assert checks.check_df(corpus_with(term, n=2062), term).status == "ok"


def test_d_from_means_and_from_t():
    r = finding(
        groups={"a": {"n": 100, "mean": ".39", "sd": ".14"}, "b": {"n": 100, "mean": ".36", "sd": ".13"}},
        test=t_test("1.46", ".146"),
        estimate={"measure": "cohens_d", "value": "0.22"},
    )
    assert checks.check_d_from_means(r).status == "ok"  # rounded means allow a wide range
    assert checks.check_d_from_t(r).status == "inconsistent"  # t says 0.21
    r["estimate"]["value"] = "0.21"
    assert checks.check_d_from_t(r).status == "ok"


def chart(f, rows, error_bars="standard_error"):
    """Put a figure's bars on a finding, and return the corpus's view of that figure."""
    drawn = {
        "encoding": {"y": "score", "error_bars": error_bars},
        "measured": {"image": "x.png", "method": "test", "pixel_tolerance": 1.5,
                     "calibration": {"value_low": 0, "row_low": 400, "value_high": 10, "row_high": 0}},
        "receipt": {"quote": {"exact": "abc"}},
    }
    f["where"].append({"form": "figure", "figure": 1, "chart": drawn, "rows": rows})
    [found] = corpus_with(f).charts()
    return found


def test_figure_rows_are_compared_with_the_text_and_error_bars_are_typed():
    f = finding(groups={"a": {"n": 100, "mean": "2.19", "sd": "2.50"}, "b": {"n": 100, "mean": "4.69", "sd": "2.67"}})
    rows = [{"x": "a", "group": "a", "mean": 2.20, "error_half": 0.25},
            {"x": "b", "group": "b", "mean": 4.70, "error_half": 2.67}]
    drawn = chart(f, rows)
    results = checks.check_chart(corpus_with(f), drawn)
    bars = [r for r in results if r.check == "bar vs text"]
    types = [r for r in results if r.check == "error bar type"]
    assert [r.status for r in bars] == ["ok", "ok"]
    assert [r.status for r in types] == ["ok", "inconsistent"]  # the second bar is a standard deviation
    assert "standard deviation" in types[1].message
    assert all(r.item == "test2020.f1" for r in results)  # about the finding the bars belong to


def test_a_constant_shift_across_bars_is_called_out():
    f = finding(groups={"a": {"n": 100, "mean": "2.19", "sd": "2.50"}, "b": {"n": 100, "mean": "7.26", "sd": "2.48"}})
    rows = [{"x": "a", "series": "s", "group": "a", "mean": 3.20},
            {"x": "b", "series": "s", "group": "b", "mean": 8.26}]
    results = checks.check_chart(corpus_with(f), chart(f, rows))
    assert [r.status for r in results] == ["inconsistent", "inconsistent", "note"]
    assert "same amount" in results[-1].message and results[-1].message.startswith("In Figure 1")


def test_a_meta_analysis_entry_is_compared_with_the_study_itself():
    # Like lurquin2016.f1: d = 0.22, the depletion group remembered slightly more.
    study = finding(groups={"depletion": {"n": 100, "mean": ".39", "sd": ".14"},
                           "control": {"n": 100, "mean": ".36", "sd": ".13"}},
                   estimate={"measure": "cohens_d", "value": "0.22"})
    corpus = corpus_with(study)

    def entered(value, positive_means="intervention_lower", to="test2020.f1"):
        dep = {"id": "meta2018.l1", "from": "meta2018.f1", "to": to, "role": "mentions",
               "as_coded": {"measure": "hedges_g", "value": value, "positive_means": positive_means}}
        return checks.check_as_coded(corpus, dep)

    # Positive g means depletion lowered performance, so this study goes in as negative.
    right = entered("-0.22")
    assert right.status == "ok" and "-0.226 to -0.214" in right.message
    flipped = entered("0.22")
    assert flipped.status == "inconsistent" and "opposite sign" in flipped.message
    assert entered("-0.42").status == "inconsistent"
    assert entered("0.22", positive_means="intervention_higher").status == "ok"
    assert entered("-0.22", to="other2019.f1").status == "note"


def test_d_from_t_skips_a_t_with_no_printed_statistic():
    r = finding(groups={"a": {"n": 40}, "b": {"n": 40}}, test={"kind": "t", "p": "<.05"},
                estimate={"measure": "cohens_d", "value": "0.5"})
    assert checks.check_d_from_t(r) is None
