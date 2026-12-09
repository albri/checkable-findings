"""The real corpus: it must load cleanly, and the checker must find what we know is there."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from groundwork import checks, confidence
from groundwork.corpus import load, load_rules

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "sources" / "lurquin2016"


@pytest.fixture(scope="module")
def corpus():
    c = load(ROOT)
    assert c.problems == []
    return c


@pytest.fixture(scope="module")
def findings(corpus):
    return checks.run(corpus)


def by_status(findings, status):
    return sorted((f.item, f.check) for f in findings if f.status == status)


def test_known_findings_in_lurquin2016(findings):
    assert by_status(findings, "decision_error") == []
    assert by_status(findings, "inconsistent") == [
        ("lurquin2016.f4", "bar vs text"),
        ("lurquin2016.f4", "bar vs text"),
        ("lurquin2016.r1", "d from t"),
        ("lurquin2016.r17", "p from test"),
        ("lurquin2016.r18", "p from test"),
    ]
    assert by_status(findings, "note") == [
        ("lurquin2016.f4", "bar vs text"),
        ("lurquin2016.r2", "df from sample"),
        ("lurquin2016.r3", "df from sample"),
    ]
    assert by_status(findings, "flag") == [
        ("lurquin2016.c2", "scope: intervention"),
        ("lurquin2016.c2", "scope: outcome"),
        ("lurquin2016.c2", "scope: population"),
    ]


def test_figure_1_error_bars_are_standard_errors(findings):
    f1 = [f for f in findings if f.item == "lurquin2016.f1"]
    assert f1 and all(f.status == "ok" for f in f1)


def test_confidence_for_lurquin2016(corpus, findings):
    j = confidence.judge(corpus, load_rules(ROOT, "v0"), findings)
    assert j.claims["lurquin2016.c1"].confidence == pytest.approx(0.80)
    assert j.claims["lurquin2016.c2"].confidence == pytest.approx(0.80)
    assert (j.claims["lurquin2016.c2"].read, j.claims["lurquin2016.c2"].total) == (1, 5)
    assert j.claims["lurquin2016.c3"].confidence == pytest.approx(0.50)
    assert j.claims["lurquin2016.c4"].confidence is None
    assert len(j.pending) == 2  # the two contradictions wait for Schmeichel (2007) and Healey et al. (2011)


@pytest.mark.skipif(not (CACHE / "text.txt").exists(), reason="run `groundwork fetch lurquin2016` first")
def test_every_quote_is_in_the_source(corpus):
    found, total, available = checks.check_quotes(corpus, "lurquin2016")
    assert available and found == total and total > 30


@pytest.mark.skipif(not (CACHE / "figure-4.png").exists(), reason="run `groundwork fetch lurquin2016` first")
def test_figure_rows_can_be_measured_again(corpus):
    for figure in corpus.figures.values():
        cal = figure["measured"]["calibration"]
        out = subprocess.run(
            [sys.executable, "-I", str(ROOT / "extract" / "digitise_bars.py"), str(CACHE / figure["measured"]["image"]),
             "--low", str(cal["value_low"]), str(cal["row_low"]), "--high", str(cal["value_high"]), str(cal["row_high"])],
            capture_output=True, text=True, check=True,
        ).stdout
        bars = [json.loads(line) for line in out.splitlines()]
        assert [b["mean"] for b in bars] == [r["mean"] for r in figure["rows"]]
        assert [b["error_half"] for b in bars] == [r["error_half"] for r in figure["rows"]]
