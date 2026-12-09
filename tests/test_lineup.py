"""lineup: which findings line up, and how they pool."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import pytest
from scipy import stats as sp

from groundwork import checks, cli, lineup
from groundwork.corpus import load
from groundwork.stats import t_quantile

FIXTURE = Path(__file__).parent / "fixtures" / "lineup"


@pytest.fixture
def question():
    return lineup.load_question(FIXTURE, None)


def run(question, **kwargs):
    corpus = load(FIXTURE, as_of=kwargs.pop("as_of", None))
    assert corpus.problems == []
    return corpus, lineup.line_up(corpus, question, as_of=kwargs.get("as_of"), **kwargs)


# --- the arithmetic ------------------------------------------------------------------


def test_identical_effects_have_no_spread():
    p = lineup.pool([0.3, 0.3, 0.3], [0.1, 0.2, 0.3])
    assert p.tau2 == 0 and p.q == pytest.approx(0)
    assert p.estimate == pytest.approx(0.3)
    assert p.se == pytest.approx(math.sqrt(1 / (100 + 25 + 1 / 0.09)))


def test_two_equal_studies_closed_form():
    # With equal standard errors s: Q = (y1 - y2)^2 / (2 s^2), and tau^2 = (Q - 1) s^2.
    y1, y2, s = 0.8, 0.0, 0.2
    p = lineup.pool([y1, y2], [s, s])
    q = (y1 - y2) ** 2 / (2 * s**2)
    assert p.q == pytest.approx(q)
    assert p.tau2 == pytest.approx((q - 1) * s**2)
    assert p.estimate == pytest.approx(0.4)
    assert p.se == pytest.approx(math.sqrt((s**2 + p.tau2) / 2))
    assert p.i2 == pytest.approx((q - 1) / q)
    assert p.weights == pytest.approx([0.5, 0.5])


def test_random_effects_by_hand():
    y, s = [0.6, 0.3, 0.03, -0.1], [0.32, 0.13, 0.04, 0.14]
    w = [1 / x**2 for x in s]
    fixed = sum(a * b for a, b in zip(w, y, strict=True)) / sum(w)
    q = sum(a * (b - fixed) ** 2 for a, b in zip(w, y, strict=True))
    tau2 = (q - 3) / (sum(w) - sum(a * a for a in w) / sum(w))
    ws = [1 / (x**2 + tau2) for x in s]
    expected = sum(a * b for a, b in zip(ws, y, strict=True)) / sum(ws)
    p = lineup.pool(y, s)
    assert p.tau2 == pytest.approx(tau2)
    assert p.estimate == pytest.approx(expected)
    half = sp.t.ppf(0.975, 2) * math.sqrt(1 / sum(ws) + tau2)
    assert p.prediction == pytest.approx((expected - half, expected + half))


@pytest.mark.parametrize("df", [1, 2, 5, 39, 200])
def test_t_quantile(df):
    assert t_quantile(0.975, df) == pytest.approx(sp.t.ppf(0.975, df), rel=1e-9)


# --- what lines up --------------------------------------------------------------------


def test_what_lines_up(question):
    _, found = run(question)
    assert [e.id for e in found.entries] == ["a2008.f1", "b2012.f1", "c2016.f1", "d2016.f1"]
    assert [e.id for e in found.beside] == ["e2014.f1", "j2018.f1"]
    assert any("broader than persistence" in note for note in found.beside[1].notes)
    reasons = dict(found.refused)
    assert reasons["b2012.f2"].startswith("same people as b2012.f1")
    assert reasons["f2015.f1"] == "its outcome is working memory span, not persistence"
    assert "partial eta squared" in reasons["g2017.f1"]
    assert "no direction" in reasons["h2018.f1"]
    assert "isn't mapped to a shared concept" in reasons["i2019.f1"]


def test_effects_are_signed_by_the_hypothesis(question):
    _, found = run(question)
    by_id = {e.id: e for e in found.entries}
    assert by_id["a2008.f1"].d == pytest.approx(0.60)
    assert by_id["d2016.f1"].d == pytest.approx(-0.10)  # went the other way
    assert by_id["b2012.f1"].se == pytest.approx(0.50 / (2 * lineup.Z95))  # from its interval
    assert any("held at 0.70" in note for note in by_id["d2016.f1"].notes)


def test_pool_uses_the_lined_up_findings(question):
    _, found = run(question)
    direct = lineup.pool([e.d for e in found.entries], [e.se for e in found.entries])
    assert found.pool.estimate == pytest.approx(direct.estimate)
    assert sum(found.pool.weights) == pytest.approx(1)


def test_as_of(question):
    _, found = run(question, as_of=2012)
    assert [e.id for e in found.entries] == ["a2008.f1", "b2012.f1"]
    assert "c2016" in found.left_out and "e2014" in found.left_out


def test_preregistered_only(question):
    _, found = run(question, preregistered_only=True)
    assert [e.id for e in found.entries] == ["c2016.f1", "d2016.f1"]
    assert dict(found.refused)["a2008.f1"].startswith("not preregistered")


def test_command(tmp_path, capsys):
    root = tmp_path / "corpus"
    shutil.copytree(FIXTURE, root)
    assert cli.main(["--root", str(root), "lineup", "--by-year", "--write"]) == 0
    out = capsys.readouterr().out
    assert "Pooled (random effects): d = +0.12" in out
    assert "by 2012: d = +0.34" in out
    assert (root / "judged" / "lineup" / "persistence.yaml").exists()
    assert cli.main(["--root", str(root), "lineup", "--as-of", "2012", "--preregistered-only", "--write"]) == 0
    assert "Nothing lines up." in capsys.readouterr().out
    assert (root / "judged" / "lineup" / "persistence-as-of-2012-preregistered.yaml").exists()


def test_direction_is_checked_against_the_means():
    corpus = load(FIXTURE)
    result = corpus.findings["a2008.f1"]
    assert checks.check_direction(result).status == "ok"
    result["estimate"]["direction"] = "intervention_higher"
    assert checks.check_direction(result).status == "inconsistent"


def test_a_within_subjects_effect_takes_its_error_from_the_paired_test(tmp_path):
    """Boat et al. (2020): 29 people did both conditions. As two groups of 14 and 15 its interval would cross zero."""
    root = tmp_path / "corpus"
    shutil.copytree(FIXTURE, root)
    path = root / "extracted" / "a2008.yaml"
    text = path.read_text(encoding="utf-8")
    start = text.index("    groups:")
    end = text.index("\n", text.index("    estimate:"))
    path.write_text(text[:start] + (
        '    test: {kind: t, statistic: "2.8", df: [28], p: "0.008", design: {kind: paired}}\n'
        '    estimate: {measure: cohens_d, value: "0.38", direction: intervention_lower}') + text[end:], encoding="utf-8")
    corpus = load(root)
    found = lineup.line_up(corpus, lineup.load_question(root, None))
    entry = next(e for e in found.entries if e.id == "a2008.f1")
    assert entry.se == pytest.approx(0.38 / 2.652, rel=1e-3)  # z for p = .008
    assert entry.interval[0] > 0
    assert any("paired test" in note for note in entry.notes)
