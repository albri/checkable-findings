"""Rules v1: each of the five revisions, and that v0's numbers don't move."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from groundwork import checks, confidence
from groundwork.corpus import load, load_rules

ROOT = Path(__file__).resolve().parents[1]
TOY = Path(__file__).parent / "fixtures" / "toy"
LINEUP = Path(__file__).parent / "fixtures" / "lineup"


def judge(root: Path, rules: str, **load_options) -> tuple:
    corpus = load(root, **load_options)
    assert corpus.problems == []
    return corpus, confidence.judge(corpus, load_rules(ROOT, rules), checks.run(corpus))


@pytest.fixture(scope="module")
def real():
    return {name: judge(ROOT, name)[1] for name in ("v0", "v1")}


# --- 1 and 2: imprecision ----------------------------------------------------------------


def test_a_meta_analysis_is_judged_by_its_interval_not_its_count_of_effects(real):
    """Dang's three 'reliable' tasks: 39 effects, g = 0.42 (0.32 to 0.51). v0 called that 39 people."""
    v0, v1 = real["v0"].findings["dang2018.f3"], real["v1"].findings["dang2018.f3"]
    assert v0.base == pytest.approx(0.50) and "imprecise (39 people)" in confidence.describe_steps(v0)
    assert v1.base == pytest.approx(0.70)
    assert "39 effects, interval 0.19 wide: precise enough" in confidence.describe_steps(v1)


def test_hedges_g_intervals_are_judged_too(real):
    assert "interval" not in confidence.describe_steps(real["v0"].findings["dang2018.f1"])
    assert "142 effects, interval 0.14 wide" in confidence.describe_steps(real["v1"].findings["dang2018.f1"])


def test_a_meta_analysis_without_an_interval_says_its_precision_is_not_judged(real):
    carter = real["v1"].findings["carter2014.f5"]  # funnel asymmetry: a slope, no interval for d
    assert "198 effects but no interval, so precision isn't judged" in confidence.describe_steps(carter)
    assert carter.coverage[0] == "imprecision: no interval to judge it by"


# --- 3: indirectness -------------------------------------------------------------------------


def test_a_route_narrower_than_its_conclusion_steps_down(real):
    """Lurquin's general claim, through its own study: undergraduates, one task, one memory test."""
    route = next(r for r in real["v1"].conclusions["lurquin2016.c2"].routes if r.name == "this-study")
    assert route.indirect == ["intervention (narrower)", "outcome (narrower)", "population (narrower)"]
    assert (route.raw, route.indirect_step, route.value) == (pytest.approx(0.80), 0.20, pytest.approx(0.60))
    direct = next(r for r in real["v1"].conclusions["lurquin2016.c2"].routes if r.name == "carter2014")
    assert direct.indirect == [] and direct.value == pytest.approx(0.70)  # a review as broad as the claim


def test_evidence_with_no_link_to_the_conclusion_counts_as_indirect():
    """The field guide's scheduling advice is about employees; its evidence is about undergraduates."""
    _, j = judge(TOY, "v1")
    route = j.conclusions["studyq2015.c1"].routes[0]
    assert route.indirect == ["population (not linked)"]
    assert j.conclusions["studyq2015.c1"].confidence == pytest.approx(0.05)  # 0.12 - 0.10, held at the floor


def test_the_floor_never_lifts_a_route_without_an_indirectness_step(tmp_path):
    """A retracted finding sits at 0.02, below the 0.05 floor; what rests on it stays at 0.02."""
    shutil.copytree(TOY, tmp_path, dirs_exist_ok=True)
    (tmp_path / "extracted" / "hart2007n.yaml").write_text(
        "source: hart2007n\nkind: notice\nyear: 2016\n"
        "extracted: {by: test, date: 2026-12-10, checked_by_person: false}\n"
        "links:\n  - {id: hart2007n.l1, from: hart2007n, to: hart2007, role: retracts, "
        "receipt: {quote: {exact: \"is retracted\"}}}\n", encoding="utf-8")
    _, j = judge(tmp_path, "v1", leave_out={"rep2016"})
    assert j.conclusions["hart2007.c1"].confidence == pytest.approx(0.02)


# --- 4: routes add up, but only so far --------------------------------------------------------


def test_routes_add_at_most_one_level_above_the_strongest():
    """The field guide's 'fatigue lowers diligence' before the replication: 0.60 and 0.50 would add up to 0.80."""
    _, j = judge(TOY, "v1", leave_out={"rep2016"})
    c = j.conclusions["studyr2017.c1"]
    assert c.combined == pytest.approx(0.80)
    assert c.capped_at == pytest.approx(0.70) and c.confidence == pytest.approx(0.70)
    _, j = judge(TOY, "v1")
    assert j.conclusions["studyr2017.c1"].capped_at is None  # 0.12 and 0.50 add up to 0.56, under 0.60
    assert j.conclusions["studyr2017.c1"].confidence == pytest.approx(0.56)


# --- 5: questions ---------------------------------------------------------------------------------


def test_the_pooled_findings_get_a_certainty_the_grade_way(real):
    q = real["v1"].questions["depletion-performance"]
    assert (q.k, q.shows) == (9, "no_reliable_effect")
    assert [s.grade for s in q.steps if s.change] == ["start", "risk_of_bias", "indirectness", "publication_bias"]
    assert q.certainty == pytest.approx(0.50)
    assert real["v0"].questions == {}  # v0 has no questions block, so questions move nothing


def test_a_conclusion_the_pool_goes_against_is_contradicted(real):
    """Dang's review says the effect is real; the nine findings that answer the question pool to about zero."""
    assert real["v0"].conclusions["dang2018.c1"].confidence == pytest.approx(0.70)
    assert real["v1"].conclusions["dang2018.c1"].confidence == pytest.approx(0.70 * (1 - 0.50))
    text = "\n".join(confidence.explain(load(ROOT), real["v1"], "dang2018.c1"))
    assert "it says the effect is real, but the findings that answer the question show no reliable effect" in text
    assert "× (1 − 0.50)" in text


def test_a_conclusion_the_pool_agrees_with_gains_a_route_that_counts_once(real):
    """Lurquin's general claim: 0.97 under v0. Under v1 its narrow routes step down, and the pool shares
    studies with them, so everything counts once, at the strongest (Carter and McCullough's review)."""
    c = real["v1"].conclusions["lurquin2016.c2"]
    assert any(r.question == "depletion-performance" for r in c.routes)
    assert len(c.clusters) == 1
    assert real["v0"].conclusions["lurquin2016.c2"].confidence == pytest.approx(0.97)
    assert c.confidence == pytest.approx(0.70)


def _with_answer(tmp_path: Path, stance: str, search: str = "") -> Path:
    shutil.copytree(LINEUP, tmp_path, dirs_exist_ok=True)
    path = tmp_path / "extracted" / "a2008.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("conclusions: []", (
        "conclusions:\n  - id: a2008.c1\n    says: Depletion is real.\n"
        f"    answers: {{question: persistence, stance: {stance}}}\n    receipt: {{quote: {{exact: \"a result\"}}}}")),
        encoding="utf-8")
    if search:
        q = tmp_path / "questions" / "persistence.yaml"
        q.write_text(q.read_text(encoding="utf-8") + f"search: {{kind: {search}, note: a test}}\n", encoding="utf-8")
    return tmp_path


def test_with_nothing_else_under_it_a_conclusion_takes_the_pools_certainty(tmp_path):
    _, j = judge(_with_answer(tmp_path, "no_reliable_effect"), "v1")
    q = j.questions["persistence"]
    assert q.shows == "no_reliable_effect"
    assert j.conclusions["a2008.c1"].confidence == pytest.approx(q.certainty)


def test_a_systematic_search_takes_away_the_publication_bias_step(tmp_path):
    _, by_hand = judge(_with_answer(tmp_path / "a", "no_reliable_effect"), "v1")
    _, searched = judge(_with_answer(tmp_path / "b", "no_reliable_effect", "systematic"), "v1")
    assert searched.questions["persistence"].certainty == pytest.approx(by_hand.questions["persistence"].certainty + 0.10)


def test_an_answer_to_a_question_that_does_not_exist_is_a_problem(tmp_path):
    root = _with_answer(tmp_path, "effect")
    path = root / "extracted" / "a2008.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("question: persistence", "question: nowhere"),
                    encoding="utf-8")
    assert load(root).problems == ["a2008.c1: answers question nowhere, which isn't in questions/"]


# --- v0 stays as it was -----------------------------------------------------------------------------


def test_v0_numbers_are_unchanged(real):
    """The numbers the write-up quotes for v0."""
    assert real["v0"].findings["dang2018.f6"].final == pytest.approx(0.15)
    assert real["v0"].conclusions["lurquin2016.c2"].confidence == pytest.approx(0.97)
    _, toy = judge(TOY, "v0")
    assert toy.conclusions["studyq2015.c1"].confidence == pytest.approx(0.12)
    assert toy.conclusions["studyr2017.c1"].confidence == pytest.approx(0.56)
