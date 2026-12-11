"""The real corpus: it must load cleanly, and the checker must find what we know is there."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from checkable_findings import checks, confidence
from checkable_findings.corpus import load, load_rules

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "sources" / "lurquin2016"


@pytest.fixture(scope="module")
def corpus():
    c = load(ROOT)
    assert c.problems == []
    return c


@pytest.fixture(scope="module")
def check_results(corpus):
    return checks.run(corpus)


def by_status(check_results, status, source="lurquin2016"):
    return sorted((r.item, r.check) for r in check_results if r.status == status and r.item.startswith(source + "."))


def test_known_findings_in_lurquin2016(check_results):
    assert by_status(check_results, "decision_error") == []
    assert by_status(check_results, "inconsistent") == [
        ("lurquin2016.f1", "d from t"),
        ("lurquin2016.f15", "bar vs text"),
        ("lurquin2016.f16", "bar vs text"),
        ("lurquin2016.f17", "p from test"),
        ("lurquin2016.f18", "p from test"),
    ]
    assert by_status(check_results, "note") == [
        ("lurquin2016.f15", "bar vs text"),
        ("lurquin2016.f2", "df from sample"),
        ("lurquin2016.f3", "df from sample"),
    ]
    # Its general claim (c2) used to be flagged as broader than its evidence. Carter and McCullough's
    # meta-analysis (carter2014.c1) is now in the corpus and is as broad as the claim, so the flags go.
    assert by_status(check_results, "flag") == []


def test_figure_1_error_bars_are_standard_errors(check_results):
    figure_1 = [r for r in check_results if r.message.startswith("Figure 1,")]
    assert len(figure_1) == 4 and all(r.status == "ok" and r.item == "lurquin2016.f1" for r in figure_1)


def test_confidence_for_lurquin2016(corpus, check_results):
    j = confidence.judge(corpus, load_rules(ROOT), check_results)
    assert j.conclusions["lurquin2016.c1"].confidence == pytest.approx(0.80)
    # c2 rests on its own study, on three papers now in the corpus (only Carter et al. (2015) is missing) and on
    # the pooled findings that answer its question. The pool shares studies with the other routes, so they all
    # count once, at the strongest: Lurquin's own study, 0.80.
    assert j.conclusions["lurquin2016.c2"].confidence == pytest.approx(0.80)
    assert (j.conclusions["lurquin2016.c2"].read, j.conclusions["lurquin2016.c2"].total) == (4, 5)
    assert j.conclusions["lurquin2016.c3"].confidence == pytest.approx(0.50)
    assert j.conclusions["lurquin2016.c4"].confidence is None
    waiting = [p for p in j.pending if p.startswith("lurquin2016.")]
    assert len(waiting) == 2  # the two contradictions wait for Schmeichel (2007) and Healey et al. (2011)


@pytest.mark.skipif(not (CACHE / "text.txt").exists(), reason="run `checkable fetch lurquin2016` first")
def test_every_quote_is_in_the_source(corpus):
    found, total, available = checks.check_quotes(corpus, "lurquin2016")
    assert available and found == total and total > 30


@pytest.mark.skipif(not (CACHE / "figure-4.png").exists(), reason="run `checkable fetch lurquin2016` first")
def test_figure_rows_can_be_measured_again(corpus):
    for chart in corpus.charts():
        measured = chart.chart["measured"]
        cal = measured["calibration"]
        out = subprocess.run(
            [sys.executable, "-I", str(ROOT / "extract" / "digitise_bars.py"), str(CACHE / measured["image"]),
             "--low", str(cal["value_low"]), str(cal["row_low"]), "--high", str(cal["value_high"]), str(cal["row_high"])],
            capture_output=True, text=True, check=True,
        ).stdout
        bars = [json.loads(line) for line in out.splitlines()]
        rows = [row for _, row in chart.rows]
        assert [b["mean"] for b in bars] == [r["mean"] for r in rows]
        assert [b["error_half"] for b in bars] == [r["error_half"] for r in rows]


def test_short_cite_reads_every_author_style():
    from checkable_findings.corpus import short_cite
    assert short_cite("stanley2013", "Stanley, T. D., and Doucouliagos, H. (2013). Meta-regression.") == \
        "Stanley and Doucouliagos (2013)"
    assert short_cite("boat2017", "Boat R., Taylor I. M. (2017). Prior self-control.") == "Boat and Taylor (2017)"
    assert short_cite("dang2021", "Dang J., Barker P., Baumert A. (2021). A multilab.") == "Dang et al. (2021)"
    assert short_cite("carter2014", "Carter EC, McCullough ME. Publication bias.") == "Carter and McCullough (2014)"
    assert short_cite("xu2014", "Xu X, Demos KE, Leahey TM, et al. Failure.") == "Xu et al. (2014)"
    assert short_cite("vb2016", "von Bastian CC, Oberauer K. Distinct.") == "von Bastian and Oberauer (2016)"
