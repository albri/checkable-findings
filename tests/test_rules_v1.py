"""Rules v1: each of the nine revisions, and that v0's numbers don't move."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from checkable_findings import checks, confidence, links
from checkable_findings.corpus import load, load_rules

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
    """Xu et al.'s general claim, through its own studies: one task, undergraduates. Two dimensions, two levels."""
    route = next(r for r in real["v1"].conclusions["xu2014.c2"].routes if r.name == "this-study")
    assert route.indirect == ["intervention (narrower)", "population (narrower)"]
    assert (route.raw, route.indirect_step, route.value) == (pytest.approx(0.50), 0.20, pytest.approx(0.30))


def test_a_conclusion_that_denies_is_not_charged_for_indirectness(real):
    """Lurquin's "ego depletion may not be a reliable effect", through its own narrow study: known narrower, but a
    denial isn't charged until the vocabulary can say which evidence is necessary for a claim."""
    c = real["v1"].conclusions["lurquin2016.c2"]
    route = next(r for r in c.routes if r.name == "this-study")
    assert route.indirect == [] and route.indirect_step == 0
    assert route.exempt == ["intervention (narrower)", "outcome (narrower)", "population (narrower)"]
    assert route.value == pytest.approx(0.80)
    text = "\n".join(confidence.explain(load(ROOT), real["v1"], "lurquin2016.c2"))
    assert "the conclusion denies something, so indirectness isn't charged" in text


def test_denies_comes_from_the_record_or_a_no_reliable_effect_answer():
    assert confidence.denies({"denies": True})
    assert confidence.denies({"answers": {"question": "q", "stance": "no_reliable_effect"}})
    assert not confidence.denies({"answers": {"question": "q", "stance": "effect"}})
    assert not confidence.denies({})


def test_evidence_with_no_link_to_the_conclusion_is_flagged_not_charged():
    """The field guide's scheduling advice is about employees; the vocabulary has no link to its evidence's
    undergraduates. An unknown isn't known indirectness: it stays a flag, and the number is v0's."""
    _, j = judge(TOY, "v1")
    route = j.conclusions["studyq2015.c1"].routes[0]
    assert route.indirect == [] and route.unlinked == ["population"]
    assert j.conclusions["studyq2015.c1"].confidence == pytest.approx(0.12)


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
    """Lurquin's general claim: 0.97 under v0, where its routes add up. Under v1 the pool shares studies with
    them, so everything counts once, at the strongest: its own study, 0.80 (a denial, so not stepped down)."""
    c = real["v1"].conclusions["lurquin2016.c2"]
    assert any(r.question == "depletion-performance" for r in c.routes)
    assert len(c.clusters) == 1
    assert real["v0"].conclusions["lurquin2016.c2"].confidence == pytest.approx(0.97)
    assert c.confidence == pytest.approx(0.80)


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


# --- 6: a rebuttal counts -----------------------------------------------------------------------


def _toy_with(tmp_path: Path, *contradictions: tuple[str, str]) -> Path:
    """The toy corpus with more contradiction links, each written in the file of the finding it comes from."""
    shutil.copytree(TOY, tmp_path, dirs_exist_ok=True)
    for n, (source, target) in enumerate(contradictions, start=1):
        path = tmp_path / "extracted" / f"{source.split('.')[0]}.yaml"
        path.write_text(path.read_text(encoding="utf-8") + (
            f"  - {{id: {source.split('.')[0]}.l{90 + n}, from: {source}, to: {target}, role: contradicts}}\n"),
            encoding="utf-8")
    return tmp_path


def test_a_contradicting_finding_that_is_itself_contradicted_counts_for_less(tmp_path):
    """The replication (0.80) contradicts Hart's finding (0.60); a later study (0.50) contradicts the replication.
    v0 still counts the replication at 0.80, so Hart stays at 0.12 whatever happens to the replication."""
    root = _toy_with(tmp_path, ("studyr2017.f1", "rep2016.f1"))
    _, v0 = judge(root, "v0")
    corpus, v1 = judge(root, "v1")
    assert v0.findings["rep2016.f1"].final == pytest.approx(0.40)
    assert v0.findings["hart2007.f1"].final == pytest.approx(0.12)
    assert v1.findings["hart2007.f1"].final == pytest.approx(0.60 * (1 - 0.40))
    assert v1.findings["hart2007.f1"].contradictors_started_at == {"rep2016.f1": pytest.approx(0.80)}
    text = "\n".join(confidence.explain(corpus, v1, "hart2007.c1"))
    assert "rep2016.f1 counts at 0.40, after its own contradiction (it started at 0.80)" in text


def test_entering_says_which_contradictor_moved(tmp_path):
    root = _toy_with(tmp_path, ("studyr2017.f1", "rep2016.f1"))
    findings, _, _ = links.enters(root, "studyr2017", "v1")
    hart = next(c for c in findings if c.id == "hart2007.f1")
    assert (hart.before, hart.after) == (pytest.approx(0.12), pytest.approx(0.36))
    assert hart.why == ["rep2016.f1, which contradicts it, went from 0.80 to 0.40"]


def test_findings_that_contradict_each_other_count_at_their_start(tmp_path):
    """Hart and the replication contradict each other: each counts at its starting confidence, as in v0."""
    root = _toy_with(tmp_path, ("hart2007.f1", "rep2016.f1"))
    _, v0 = judge(root, "v0")
    _, v1 = judge(root, "v1")
    for fid, value in (("hart2007.f1", 0.60 * (1 - 0.80)), ("rep2016.f1", 0.80 * (1 - 0.60))):
        assert v0.findings[fid].final == pytest.approx(value)
        assert v1.findings[fid].final == pytest.approx(value)
    assert "It and hart2007.f1 contradict each other in a loop" in v1.findings["rep2016.f1"].flags[0]
    assert v0.findings["rep2016.f1"].flags == []


def test_a_finding_outside_a_loop_still_counts_at_its_current_value(tmp_path):
    """The later study (0.50) contradicts the replication from outside the loop: it counts in full, while Hart,
    inside the loop, counts at its start."""
    root = _toy_with(tmp_path, ("hart2007.f1", "rep2016.f1"), ("studyr2017.f1", "rep2016.f1"))
    _, v1 = judge(root, "v1")
    assert v1.findings["rep2016.f1"].final == pytest.approx(0.80 * (1 - 0.60) * (1 - 0.50))
    assert v1.findings["hart2007.f1"].final == pytest.approx(0.60 * (1 - 0.80))


# --- 7 to 9: evidence that isn't an experiment on people -------------------------------------------


def _toy_changed(tmp_path: Path, source: str, change) -> Path:
    """The toy literature with one extracted file changed."""
    import yaml

    shutil.copytree(TOY, tmp_path, dirs_exist_ok=True)
    path = tmp_path / "extracted" / f"{source}.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return tmp_path


def test_an_observational_study_of_a_descriptive_question_starts_where_an_experiment_does(tmp_path):
    """900 people, not preregistered. As a causal claim it is 0.60 - 0.10; as a count of how often, 0.80 - 0.10."""
    def descriptive(data):
        data["findings"][0]["design"]["question"] = "descriptive"

    root = _toy_changed(tmp_path, "studyr2017", descriptive)
    _, v0 = judge(root, "v0")
    _, v1 = judge(root, "v1")
    assert v0.findings["studyr2017.f1"].base == pytest.approx(0.50)  # v0 has no such rule
    assert v1.findings["studyr2017.f1"].base == pytest.approx(0.70)
    assert "the design for a descriptive question" in confidence.describe_steps(v1.findings["studyr2017.f1"])


def test_a_question_left_out_is_causal(real):
    _, toy = judge(TOY, "v1")
    assert toy.findings["studyr2017.f1"].base == pytest.approx(0.50)


def test_a_sample_that_does_not_count_people_is_not_small_for_having_few(tmp_path):
    """74 trials. v0 reads that as 74 people and steps down; v1 says it has no interval to judge by."""
    def trials(data):
        data["samples"][0].update(n=74, unit="trials")
        data["findings"][0].pop("groups", None)

    root = _toy_changed(tmp_path, "studyr2017", trials)
    _, v0 = judge(root, "v0")
    _, v1 = judge(root, "v1")
    assert v0.findings["studyr2017.f1"].base == pytest.approx(0.40)
    assert "imprecise (74 people)" in confidence.describe_steps(v0.findings["studyr2017.f1"])
    assert v1.findings["studyr2017.f1"].base == pytest.approx(0.50)
    assert "74 trials but no interval, so precision isn't judged" in confidence.describe_steps(v1.findings["studyr2017.f1"])
    assert v1.findings["studyr2017.f1"].coverage[0] == "imprecision: no interval to judge it by"


def test_a_case_report_is_not_marked_down_twice_for_being_one_case(tmp_path):
    def one_case(data):
        data["findings"][0]["design"]["kind"] = "case_report"

    root = _toy_changed(tmp_path, "hart2007", one_case)
    _, v0 = judge(root, "v0")
    _, v1 = judge(root, "v1")
    assert v0.findings["hart2007.f1"].base == pytest.approx(0.10)  # 0.30, small sample, not preregistered
    assert v1.findings["hart2007.f1"].base == pytest.approx(0.20)  # 0.30, not preregistered
    assert "one case" in confidence.describe_steps(v1.findings["hart2007.f1"])


# --- v0 stays as it was -----------------------------------------------------------------------------


def test_v0_numbers_are_unchanged(real):
    """The numbers the write-up quotes for v0."""
    assert real["v0"].findings["dang2018.f6"].final == pytest.approx(0.15)
    assert real["v0"].conclusions["lurquin2016.c2"].confidence == pytest.approx(0.97)
    _, toy = judge(TOY, "v0")
    assert toy.conclusions["studyq2015.c1"].confidence == pytest.approx(0.12)
    assert toy.conclusions["studyr2017.c1"].confidence == pytest.approx(0.56)
