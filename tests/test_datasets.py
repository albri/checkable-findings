"""The shared format for datasets and links found in them, using the worked example."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from checkable_findings import checks, cli, confidence
from checkable_findings.corpus import _validators, load, load_rules

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "county-floods"
STUDY = "linkfinder-r2-us-county"
F1, C1 = f"{STUDY}.f1", f"{STUDY}.c1"


@pytest.fixture
def corpus():
    loaded = load(EXAMPLE)
    assert loaded.problems == []
    return loaded


def by_check(check_results, check):
    return [r for r in check_results if r.check == check]


def test_example_loads_with_datasets_and_an_analysis(corpus):
    assert {s["kind"] for s in corpus.sources.values()} == {"dataset"}
    assert len(corpus.sources) == 3
    assert corpus.extracted[STUDY]["kind"] == "analysis"


def test_example_checks(corpus):
    check_results = checks.run(corpus)
    status = {r.check: r.status for r in check_results if r.item == F1}
    assert status == {
        "p from test": "ok",
        "df from sample": "ok",
        "held-out places": "ok",
        "interval": "note",
        "placebo": "ok",
        "early and late halves": "ok",
        "false discoveries": "ok",
        "control": "ok",
    }
    prints = by_check(check_results, "data fingerprint")
    assert [r.status for r in prints] == ["ok", "ok", "ok"]
    assert "72% of the link left" in by_check(check_results, "control")[0].message


def test_example_confidence(corpus):
    rules = load_rules(EXAMPLE, "v0")  # the example has no rules/, so the repository's are used
    judgement = confidence.judge(corpus, rules, checks.run(corpus))
    result = judgement.findings[F1]
    assert result.base == pytest.approx(0.30)
    reasons = [s.reason for s in result.steps]
    assert "imprecise (40 places)" in reasons
    assert any(r.startswith("at least twice the placebo") for r in reasons)
    assert any(r.startswith("removing total precipitation (mm) leaves r = 0.24") for r in reasons)
    assert judgement.conclusions[C1].confidence == pytest.approx(0.30)


def test_no_quote_checks_for_analyses(corpus):
    _, quotes = cli.run_checks(corpus)
    assert quotes == {}
    assert list(checks.receipts(corpus, STUDY)) == []


@pytest.mark.parametrize(
    ("change", "check", "status", "step"),
    [
        ({"placebo": {"r_max": 0.20, "passed": False}}, "placebo", "flag", -0.20),
        ({"placebo": {"r_max": 0.20, "passed": True}}, "placebo", "inconsistent", -0.20),
        ({"halves": {"r_early": 0.30, "r_late": -0.05, "same_direction": False}}, "early and late halves", "flag", -0.20),
        ({"halves": {"r_early": 0.30, "r_late": -0.05, "same_direction": True}}, "early and late halves", "inconsistent", -0.20),
    ],
)
def test_failed_panel_checks(corpus, change, check, status, step):
    result = corpus.findings[F1]
    result["panel"]["checks"].update(change)
    found = by_check(checks.check_panel(corpus, result), check)
    assert [f.status for f in found] == [status]
    judgement = confidence.judge(corpus, load_rules(EXAMPLE, "v0"), [])
    assert judgement.findings[F1].base == pytest.approx(0.30 + step)


def test_control_that_explains_most_of_the_link(corpus):
    result = corpus.findings[F1]
    result["panel"]["checks"]["control"]["r_after"] = 0.10
    assert by_check(checks.check_panel(corpus, result), "control")[0].status == "flag"
    judgement = confidence.judge(corpus, load_rules(EXAMPLE, "v0"), [])
    assert any("less than half the link" in flag for flag in judgement.findings[F1].flags)
    assert judgement.findings[F1].base == pytest.approx(0.30)  # flagged, not scored, in v0


def test_held_out_places_must_match_the_sample(corpus):
    corpus.findings[F1]["panel"]["held_out"]["places"] = 41
    assert by_check(checks.check_panel(corpus, corpus.findings[F1]), "held-out places")[0].status == "inconsistent"


def test_fingerprints(corpus):
    run = corpus.samples[f"{STUDY}.s1"]["receipt"]["run"]  # shared with r1 and c1 in the file
    run["data"][0]["sha256"] = "0" * 64
    del run["data"][1]["sha256"]
    run["data"][2]["file"] = "elsewhere/other.csv"
    statuses = [r.status for r in checks.check_runs(corpus)]
    assert statuses == ["inconsistent", "note", "inconsistent"]


def test_links_to_datasets_must_exist(tmp_path):
    import shutil

    root = tmp_path / "corpus"
    shutil.copytree(EXAMPLE, root)
    path = root / "extracted" / f"{STUDY}.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("source: fema-nfip-claims-us-county\n        series:", "source: fema-claims\n        series:")
        .replace('series: "total precipitation (mm)"\n              concept', 'series: "rain"\n              concept'),
        encoding="utf-8",
    )
    problems = load(root).problems
    assert any("dataset fema-claims isn't in sources/" in p for p in problems)
    assert any("has no series called 'rain'" in p for p in problems)


def test_scope_flags_cover_exposure(corpus):
    corpus.conclusions[C1]["scope"]["exposure"] = "precipitation"
    from checkable_findings.vocab import Vocab

    found = checks.check_scope(corpus, Vocab(corpus), corpus.conclusions[C1])
    assert [f.check for f in found] == ["scope: exposure"]


# --- the schemas themselves ------------------------------------------------------


@pytest.fixture(scope="module")
def validators():
    return _validators()


def errors(validator, data):
    return [e.message for e in validator.iter_errors(data)]


def test_dataset_source_needs_its_fields(validators, corpus):
    good = copy.deepcopy(corpus.sources["fema-nfip-claims-us-county"])
    assert errors(validators["source"], good) == []
    for field in ("licence", "place_scheme", "periods", "made", "files"):
        bad = copy.deepcopy(good)
        del bad[field]
        assert errors(validators["source"], bad), field
    bad = copy.deepcopy(good)
    bad["place_scheme"] = "US Counties"
    assert errors(validators["source"], bad)
    other = copy.deepcopy(good)
    other["place_scheme"] = "other"
    assert errors(validators["source"], other)  # 'other' needs a place_scheme_detail
    other["place_scheme_detail"] = "NHS trust codes as issued by NHS England"
    assert errors(validators["source"], other) == []
    new = copy.deepcopy(good)
    new["place_scheme"] = "nhs-icb"
    new["series"][0] |= {"as_published": "Number of claims", "publisher_code": "NFIP-CNT"}
    new["files"][0]["built_from"] = [{"name": "page-1.json", "sha256": "a" * 64, "retrieved": "2026-12-01"}]
    new["files"][0]["versions"] = [{"sha256": "b" * 64, "retrieved": "2026-11-01"}]
    assert errors(validators["source"], new) == []
    bad = copy.deepcopy(good)
    bad["files"][0]["sha256"] = "not-a-hash"
    assert errors(validators["source"], bad)


def test_a_paper_source_still_validates(validators):
    lurquin = load(Path(__file__).resolve().parents[1]).sources["lurquin2016"]
    assert errors(validators["source"], lurquin) == []
    assert errors(validators["source"], {**lurquin, "kind": "dataset"})


def test_panel_link_needs_a_panel(validators, corpus):
    result = copy.deepcopy(corpus.findings[F1])
    assert errors(validators["finding"], result) == []
    del result["panel"]
    assert errors(validators["finding"], result)
    for part in ("placebo", "halves"):
        broken = copy.deepcopy(corpus.findings[F1])
        del broken["panel"]["checks"][part]
        assert errors(validators["finding"], broken), part


def test_a_receipt_needs_a_quote_or_a_run(validators):
    assert errors(validators["receipt"], {"by": "someone"})
    assert errors(validators["receipt"], {"run": {"tool": "x", "command": "x", "data": []}})
    assert errors(validators["receipt"], {"quote": {"exact": "some words"}}) == []


def test_fetch_explains_datasets(capsys):
    assert cli.main(["--root", str(EXAMPLE), "fetch", "fema-nfip-claims-us-county"]) == 0
    assert "cfx doesn't download datasets" in capsys.readouterr().out


# --- the gaps linkfinder listed ----------------------------------------------------


def judge_r1(corpus):
    return confidence.judge(corpus, load_rules(EXAMPLE, "v0"), [])


def test_the_test_says_what_it_tests(corpus):
    found = by_check(checks.run(corpus), "p from test")[0]
    assert "(a test of the 40 held-out counties' own correlations" in found.message


@pytest.mark.parametrize("part", ["placebo", "halves"])
def test_checks_that_could_not_run(validators, corpus, part):
    result = corpus.findings[F1]
    result["panel"]["checks"][part] = {"computed": False, "why": "too few periods"}
    assert errors(validators["finding"], result) == []
    found = [f for f in checks.check_panel(corpus, result) if "wasn't run" in f.message]
    assert [f.status for f in found] == ["flag"]
    assert judge_r1(corpus).findings[F1].base == pytest.approx(0.20)


def test_flags_are_shown_and_one_costs(validators, corpus):
    result = corpus.findings[F1]
    result["panel"]["flags"] = [{"kind": "share_of_whole", "side": "y"}]
    assert errors(validators["finding"], result) == []
    assert [f.status for f in checks.check_panel(corpus, result) if f.check.startswith("flag:")] == ["flag"]
    judgement = judge_r1(corpus)
    assert judgement.findings[F1].base == pytest.approx(0.30)
    assert any("share of whole" in flag for flag in judgement.findings[F1].flags)
    result["panel"]["flags"].append({"kind": "made_from_other_side", "side": "x"})
    assert judge_r1(corpus).findings[F1].base == pytest.approx(0.05)  # 0.30 - 0.30, floored


def test_modelled_data_and_mixed_place_codes_are_reported(corpus):
    corpus.sources["fema-nfip-claims-us-county"]["made"] = "modelled"
    corpus.sources["wikipedia-pageviews-us-county"]["place_scheme"] = "us-county-fips-2010"
    found = {r.check: r.status for r in checks.check_panel(corpus, corpus.findings[F1])}
    assert found["how the data was made"] == "flag"
    assert found["place codes"] == "note"


def test_a_run_that_read_an_earlier_version(corpus):
    source = corpus.sources["fema-nfip-claims-us-county"]["files"][0]
    run = corpus.samples[f"{STUDY}.s1"]["receipt"]["run"]
    run["data"][1]["sha256"] = "c" * 64
    source["versions"] = [{"sha256": "c" * 64, "retrieved": "2026-11-01"}]
    statuses = [r.status for r in checks.check_runs(corpus)]
    assert statuses == ["ok", "note", "ok"]


def forecast_result(corpus, **forecast):
    result = copy.deepcopy(corpus.findings[F1])
    result["id"] = f"{STUDY}.f2"
    result["design"] = {"kind": "panel_forecast", "preregistered": False}
    result["estimate"] = {"measure": "forecast_gain", "value": "0.064"}
    result["test"] = {"kind": "wilcoxon", "p": "2.0e-20", "of": "the places' error ratios, one-sided"}
    del result["panel"]["checks"]
    result["panel"]["forecast"] = {
        "baseline": "last period plus this place's usual change for the time of year",
        "error": "squared_log", "scored_on": "new", "split_after": "2020-12",
        "gain_median": 0.064, "places_improved": 0.87, "places_worse": 0.13, "p": 2.0e-20, "q": 1.0e-19,
        "beyond_shared": {"gain_median": 0.047, "places_improved": 0.77, "places_worse": 0.23},
        **forecast,
    }
    return result


def test_forecasts(validators, corpus):
    result = forecast_result(corpus)
    assert errors(validators["finding"], result) == []
    no_forecast = copy.deepcopy(result)
    del no_forecast["panel"]["forecast"]
    assert errors(validators["finding"], no_forecast)
    assert {r.check: r.status for r in checks.check_panel(corpus, result)}["forecast"] == "ok"
    corpus.findings[result["id"]] = result
    assert judge_r1(corpus).findings[result["id"]].base == pytest.approx(0.30)


def test_forecast_that_does_not_help(corpus):
    result = forecast_result(corpus, gain_median=-0.01, places_improved=0.45, places_worse=0.55, scored_on="held_out",
                             beyond_shared={"gain_median": -0.002, "places_improved": 0.4, "places_worse": 0.6})
    found = {r.check: r.status for r in checks.check_panel(corpus, result)}
    assert found["forecast"] == "flag"
    assert found["forecast beyond shared movement"] == "flag"
    assert found["forecast places"] == "note"
    corpus.findings[result["id"]] = result
    assert judge_r1(corpus).findings[result["id"]].base == pytest.approx(0.10)


def test_a_sample_can_name_many_places(validators, corpus):
    sample = copy.deepcopy(corpus.samples[f"{STUDY}.s1"])
    sample["place"] = ["GBR", "FRA", "DEU"]
    assert errors(validators["sample"], sample) == []


def test_concepts_defined_twice_are_a_problem(tmp_path):
    import shutil

    root = tmp_path / "corpus"
    shutil.copytree(EXAMPLE, root)
    (root / "vocab" / "linkfinder.yaml").write_text(
        "concepts:\n  - id: precipitation\n    label: rain gauge total\n", encoding="utf-8")
    assert any("concept precipitation is defined twice" in p for p in load(root).problems)


def test_unregistered_place_schemes_must_explain_themselves(tmp_path):
    import shutil

    root = tmp_path / "corpus"
    shutil.copytree(EXAMPLE, root)
    path = root / "sources" / "fema-nfip-claims-us-county" / "source.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("place_scheme: us-county-fips",
                                                             "place_scheme: us-tract"), encoding="utf-8")
    assert any("place scheme us-tract isn't in the registry" in p for p in load(root).problems)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "place_scheme: us-tract", "place_scheme: us-tract\nplace_scheme_detail: Census tracts, 2020"), encoding="utf-8")
    assert not any("registry" in p for p in load(root).problems)


def test_a_forecast_without_checks_loads_from_a_file(tmp_path):
    """Regression: linkfinder's re-export crashed the loader when a forecast had no panel.checks."""
    import shutil

    import yaml as pyyaml

    root = tmp_path / "corpus"
    shutil.copytree(EXAMPLE, root)
    path = root / "extracted" / f"{STUDY}.yaml"
    data = load(EXAMPLE).extracted[STUDY]
    forecast = forecast_result(load(EXAMPLE))
    forecast["panel"]["forecast"]["p"] = "PLACEHOLDER"
    data["findings"].append(forecast)
    text = pyyaml.safe_dump(data, sort_keys=False).replace("PLACEHOLDER", "4e-08")  # YAML 1.2 style float
    path.write_text(text, encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    assert corpus.findings[f"{STUDY}.f2"]["panel"]["forecast"]["p"] == pytest.approx(4e-08)
    assert {r.check for r in checks.run(corpus) if r.item == f"{STUDY}.f2"} >= {"forecast", "held-out places"}


def test_a_run_that_read_a_file_since_converted_to_another_format(corpus):
    """linkfinder converted its CSVs to Parquet; old runs read x.csv, the source now lists x.parquet."""
    source = corpus.sources["fema-nfip-claims-us-county"]
    run = corpus.samples[f"{STUDY}.s1"]["receipt"]["run"]
    csv_sha = run["data"][1]["sha256"]
    source["files"][0] |= {"name": "fema_nfip_claims_county_monthly.parquet", "sha256": "d" * 64,
                           "versions": [{"name": "fema_nfip_claims_county_monthly.csv", "sha256": csv_sha,
                                         "note": "converted to Parquet; every value checked identical"}]}
    found = checks.check_runs(corpus)[1]
    assert found.status == "note"
    assert "now lists as fema_nfip_claims_county_monthly.parquet" in found.message
    assert "every value checked identical" in found.message
    run["data"][1]["sha256"] = "e" * 64
    assert checks.check_runs(corpus)[1].status == "inconsistent"  # a CSV the source never recorded
