"""The rulebook, rule by rule: what each one does to the numbers, shown by leaving it out."""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest

from checkable_findings import checks, confidence, links
from checkable_findings.corpus import load, load_rules

ROOT = Path(__file__).resolve().parents[1]
TOY = Path(__file__).parent / "fixtures" / "toy"
LINEUP = Path(__file__).parent / "fixtures" / "lineup"


def judge(root: Path, rules: dict | None = None, **load_options) -> tuple:
    """Under the corpus's own rulebook, or the rules given."""
    corpus = load(root, **load_options)
    assert corpus.problems == []
    return corpus, confidence.judge(corpus, rules or load_rules(root), checks.run(corpus))


def without(*keys: str, root: Path = ROOT) -> dict:
    """The rulebook with some rules left out ("imprecision.n_counts" for a nested one)."""
    rules = copy.deepcopy(load_rules(root))
    for key in keys:
        *path, last = key.split(".")
        node = rules
        for part in path:
            node = node[part]
        del node[last]
    return rules


@pytest.fixture(scope="module")
def real():
    return judge(ROOT)[1]


# --- imprecision ------------------------------------------------------------------------------


def test_a_meta_analysis_is_judged_by_its_interval_not_its_count_of_effects(real):
    """Dang's three 'reliable' tasks: 39 effects, g = 0.42 (0.32 to 0.51). Counted as people, that's small."""
    dang = real.findings["dang2018.f3"]
    assert dang.base == pytest.approx(0.70)
    assert "n = 39, interval 0.19 wide: precise enough" in confidence.describe_steps(dang)  # no unit recorded
    _, counted = judge(ROOT, without("imprecision.pooled_by_interval"))
    assert counted.findings["dang2018.f3"].base == pytest.approx(0.50)
    assert "imprecise (39 people)" in confidence.describe_steps(counted.findings["dang2018.f3"])


def test_hedges_g_intervals_are_judged_too(real):
    assert "n = 142, interval 0.14 wide" in confidence.describe_steps(real.findings["dang2018.f1"])
    _, d_only = judge(ROOT, without("imprecision.measures"))
    assert "n = 142 but no interval" in confidence.describe_steps(d_only.findings["dang2018.f1"])  # g isn't read


def test_a_meta_analysis_without_an_interval_says_its_precision_is_not_judged(real):
    carter = real.findings["carter2014.f5"]  # funnel asymmetry: a slope, no interval for d
    assert "n = 198 but no interval, so precision isn't judged" in confidence.describe_steps(carter)
    assert carter.coverage[0] == "imprecision: no interval to judge it by"


# --- indirectness ---------------------------------------------------------------------------------


def test_a_route_narrower_than_its_conclusion_steps_down(real):
    """Xu et al.'s general claim, through its own studies: one task, undergraduates. Two dimensions, two levels."""
    route = next(r for r in real.conclusions["xu2014.c2"].routes if r.name == "this-study")
    assert route.indirect == ["intervention (narrower)", "population (narrower)"]
    assert (route.raw, route.indirect_step, route.value) == (pytest.approx(0.50), 0.20, pytest.approx(0.30))


def test_a_conclusion_that_denies_is_not_charged_for_indirectness(real):
    """Lurquin's "ego depletion may not be a reliable effect", through its own narrow study: known narrower, but a
    denial isn't charged until the vocabulary can say which evidence is necessary for a claim."""
    c = real.conclusions["lurquin2016.c2"]
    route = next(r for r in c.routes if r.name == "this-study")
    assert route.indirect == [] and route.indirect_step == 0
    assert route.exempt == ["intervention (narrower)", "outcome (narrower)", "population (narrower)"]
    assert route.value == pytest.approx(0.80)
    text = "\n".join(confidence.explain(load(ROOT), real, "lurquin2016.c2"))
    assert "the conclusion denies something, so indirectness isn't charged" in text


def test_denies_comes_from_the_record_or_a_no_reliable_effect_answer():
    assert confidence.denies({"denies": True})
    assert confidence.denies({"answers": {"question": "q", "stance": "no_reliable_effect"}})
    assert not confidence.denies({"answers": {"question": "q", "stance": "effect"}})
    assert not confidence.denies({})


def test_evidence_with_no_link_to_the_conclusion_is_flagged_not_charged():
    """The field guide's scheduling advice is about employees; the vocabulary has no link to its evidence's
    undergraduates. An unknown isn't known indirectness: it stays a flag, and costs nothing."""
    _, j = judge(TOY)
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
    _, j = judge(tmp_path, leave_out={"rep2016"})
    assert j.conclusions["hart2007.c1"].confidence == pytest.approx(0.02)


# --- routes add up, but only so far ----------------------------------------------------------------


def test_routes_add_at_most_one_level_above_the_strongest():
    """The field guide's 'fatigue lowers diligence' before the replication: 0.60 and 0.50 would add up to 0.80."""
    _, j = judge(TOY, leave_out={"rep2016"})
    c = j.conclusions["studyr2017.c1"]
    assert c.combined == pytest.approx(0.80)
    assert c.capped_at == pytest.approx(0.70) and c.confidence == pytest.approx(0.70)
    _, uncapped = judge(TOY, without("routes_add_up_to", root=TOY), leave_out={"rep2016"})
    assert uncapped.conclusions["studyr2017.c1"].confidence == pytest.approx(0.80)
    _, j = judge(TOY)
    assert j.conclusions["studyr2017.c1"].capped_at is None  # 0.12 and 0.50 add up to 0.56, under 0.60
    assert j.conclusions["studyr2017.c1"].confidence == pytest.approx(0.56)


# --- questions ---------------------------------------------------------------------------------------


def test_the_pooled_findings_get_a_certainty_the_grade_way(real):
    q = real.questions["depletion-performance"]
    assert (q.k, q.shows) == (9, "no_reliable_effect")
    assert [s.grade for s in q.steps if s.change] == ["start", "risk_of_bias", "indirectness", "publication_bias"]
    assert q.certainty == pytest.approx(0.50)
    assert judge(ROOT, without("questions"))[1].questions == {}  # without the rule, questions move nothing


def test_a_conclusion_the_pool_goes_against_is_contradicted(real):
    """Dang's review says the effect is real; the nine findings that answer the question pool to about zero."""
    assert real.conclusions["dang2018.c1"].confidence == pytest.approx(0.70 * (1 - 0.50))
    assert judge(ROOT, without("questions"))[1].conclusions["dang2018.c1"].confidence == pytest.approx(0.70)
    text = "\n".join(confidence.explain(load(ROOT), real, "dang2018.c1"))
    assert "it says the effect is real, but the findings that answer the question show no reliable effect" in text
    assert "× (1 − 0.50)" in text


def test_a_conclusion_the_pool_agrees_with_gains_a_route_that_counts_once(real):
    """Lurquin's general claim. The pool shares studies with its other routes, so everything counts once, at the
    strongest: its own study, 0.80 (a denial, so not stepped down). Without the questions rule and the limit on
    how far routes add up, its separate routes would add up to 0.97."""
    c = real.conclusions["lurquin2016.c2"]
    assert any(r.question == "depletion-performance" for r in c.routes)
    assert len(c.clusters) == 1
    assert c.confidence == pytest.approx(0.80)
    loose = judge(ROOT, without("questions", "routes_add_up_to", "indirectness"))[1]
    assert loose.conclusions["lurquin2016.c2"].confidence == pytest.approx(0.97)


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
    _, j = judge(_with_answer(tmp_path, "no_reliable_effect"))
    q = j.questions["persistence"]
    assert q.shows == "no_reliable_effect"
    assert j.conclusions["a2008.c1"].confidence == pytest.approx(q.certainty)


def test_a_systematic_search_takes_away_the_publication_bias_step(tmp_path):
    _, by_hand = judge(_with_answer(tmp_path / "a", "no_reliable_effect"))
    _, searched = judge(_with_answer(tmp_path / "b", "no_reliable_effect", "systematic"))
    assert searched.questions["persistence"].certainty == pytest.approx(by_hand.questions["persistence"].certainty + 0.10)


def test_an_answer_to_a_question_that_does_not_exist_is_a_problem(tmp_path):
    root = _with_answer(tmp_path, "effect")
    path = root / "extracted" / "a2008.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("question: persistence", "question: nowhere"),
                    encoding="utf-8")
    assert load(root).problems == ["a2008.c1: answers question nowhere, which isn't in questions/"]


# --- a rebuttal counts --------------------------------------------------------------------------------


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
    Counted at its start, the replication would hold Hart at 0.12 whatever happened to it."""
    root = _toy_with(tmp_path, ("studyr2017.f1", "rep2016.f1"))
    corpus, j = judge(root)
    assert j.findings["rep2016.f1"].final == pytest.approx(0.40)
    assert j.findings["hart2007.f1"].final == pytest.approx(0.60 * (1 - 0.40))
    assert j.findings["hart2007.f1"].contradictors_started_at == {"rep2016.f1": pytest.approx(0.80)}
    _, at_start = judge(root, without("contradicting_findings_count_at", root=root))
    assert at_start.findings["hart2007.f1"].final == pytest.approx(0.12)
    text = "\n".join(confidence.explain(corpus, j, "hart2007.c1"))
    assert "rep2016.f1 counts at 0.40, after its own contradiction (it started at 0.80)" in text


def test_entering_says_which_contradictor_moved(tmp_path):
    root = _toy_with(tmp_path, ("studyr2017.f1", "rep2016.f1"))
    findings, _, _ = links.enters(root, "studyr2017")
    hart = next(c for c in findings if c.id == "hart2007.f1")
    assert (hart.before, hart.after) == (pytest.approx(0.12), pytest.approx(0.36))
    assert hart.why == ["rep2016.f1, which contradicts it, went from 0.80 to 0.40"]


def test_findings_that_contradict_each_other_count_at_their_start(tmp_path):
    """Hart and the replication contradict each other: each counts at its starting confidence, so nothing goes
    round in circles."""
    root = _toy_with(tmp_path, ("hart2007.f1", "rep2016.f1"))
    _, j = judge(root)
    for fid, value in (("hart2007.f1", 0.60 * (1 - 0.80)), ("rep2016.f1", 0.80 * (1 - 0.60))):
        assert j.findings[fid].final == pytest.approx(value)
    assert "It and hart2007.f1 contradict each other in a loop" in j.findings["rep2016.f1"].flags[0]


def test_a_finding_outside_a_loop_still_counts_at_its_current_value(tmp_path):
    """The later study (0.50) contradicts the replication from outside the loop: it counts in full, while Hart,
    inside the loop, counts at its start."""
    root = _toy_with(tmp_path, ("hart2007.f1", "rep2016.f1"), ("studyr2017.f1", "rep2016.f1"))
    _, j = judge(root)
    assert j.findings["rep2016.f1"].final == pytest.approx(0.80 * (1 - 0.60) * (1 - 0.50))
    assert j.findings["hart2007.f1"].final == pytest.approx(0.60 * (1 - 0.80))


# --- evidence that isn't an experiment on people -----------------------------------------------------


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
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(0.70)
    assert "the design for a descriptive question" in confidence.describe_steps(j.findings["studyr2017.f1"])
    _, causal = judge(root, without("start_by_question", root=root))
    assert causal.findings["studyr2017.f1"].base == pytest.approx(0.50)


def test_a_question_left_out_is_causal():
    _, toy = judge(TOY)
    assert toy.findings["studyr2017.f1"].base == pytest.approx(0.50)


def test_a_sample_that_does_not_count_people_is_not_small_for_having_few(tmp_path):
    """74 trials. Read as 74 people, that's a small sample; the rules say it has no interval to judge by."""
    def trials(data):
        data["samples"][0].update(n=74, unit="trials")
        data["findings"][0].pop("groups", None)

    root = _toy_changed(tmp_path, "studyr2017", trials)
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(0.50)
    assert "74 trials but no interval, so precision isn't judged" in confidence.describe_steps(j.findings["studyr2017.f1"])
    assert j.findings["studyr2017.f1"].coverage[0] == "imprecision: no interval to judge it by"
    _, counted = judge(root, without("imprecision.by_interval_for", root=root))
    assert counted.findings["studyr2017.f1"].base == pytest.approx(0.40)
    assert "imprecise (74 trials)" in confidence.describe_steps(counted.findings["studyr2017.f1"])


@pytest.mark.parametrize("unit", ["studies", "study", "Meta-analyses", "follow-up projects"])
def test_a_sample_of_studies_is_still_judged_by_its_interval(tmp_path, unit):
    """Research counts as research in the singular or the plural, whatever the case."""
    def studies(data):
        data["samples"][0].update(n=12, unit=unit)

    root = _toy_changed(tmp_path, "studyr2017", studies)
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(0.50)  # 0.60, not preregistered
    assert f"12 {unit} but no interval, so precision isn't judged" in confidence.describe_steps(j.findings["studyr2017.f1"])


COD = "Gadus morhua"


def _sample(**fields):
    def change(data):
        data["samples"][0].update(fields)
    return change


@pytest.mark.parametrize("fields, base, step", [
    ({"n": 40, "unit": "fish", "species": COD, "experimental_unit": {"unit": "fish", "n": 40}}, 0.30, "imprecise (40 fish)"),
    ({"n": 80, "unit": "fish", "species": COD, "experimental_unit": {"unit": "fish", "n": 80}}, 0.40, "imprecise (80 fish)"),
    ({"n": 120, "unit": "fish", "species": COD, "experimental_unit": {"unit": "fish", "n": 120}}, 0.50,
     "120 fish: precise enough"),
    ({"n": 40, "unit": "people"}, 0.30, "imprecise (40 people)"),
])
def test_what_was_treated_one_by_one_is_counted_one_by_one(tmp_path, fields, base, step):
    """Fish each in a tank of its own, or people: what n counts got the treatment independently, so the
    thresholds apply to it, and the fish lose nothing for housing because the record says how they were kept."""
    root = _toy_changed(tmp_path, "studyr2017", _sample(**fields))
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(base)
    assert step in confidence.describe_steps(j.findings["studyr2017.f1"])
    assert "housing" not in confidence.describe_steps(j.findings["studyr2017.f1"])


@pytest.mark.parametrize("fields, size, as_counted", [
    ({"n": 120, "unit": "fish", "species": COD}, "120 fish", 0.50),
    ({"n": 120, "species": [COD, "Pollachius virens"]}, "120 animals", 0.50),
    ({"n": 40, "unit": "fish", "species": COD}, "40 fish", 0.30),
])
def test_animals_whose_housing_is_not_reported_are_read_as_the_worst_case(tmp_path, fields, size, as_counted):
    """Without an experimental unit the record can't show whether the fish shared a handful of tanks, so
    its imprecision is read as a very small sample, whatever the fish n: one step of 0.20 in place of the
    step its n would get, never both. 0.60 - 0.20 - 0.10 for 120 fish and for 40."""
    root = _toy_changed(tmp_path, "studyr2017", _sample(**fields))
    _, j = judge(root)
    finding = j.findings["studyr2017.f1"]
    assert finding.base == pytest.approx(0.30)
    imprecision = [s for s in finding.steps if s.grade == "imprecision"]
    assert [s.change for s in imprecision] == [pytest.approx(-0.20)]
    assert imprecision[0].reason == f"housing not reported, so read as the worst case: a very small sample ({size})"
    assert any(flag.startswith("Housing not reported") for flag in finding.flags)
    _, ignored = judge(root, without("imprecision.housing_not_reported", root=root))
    assert ignored.findings["studyr2017.f1"].base == pytest.approx(as_counted)


def test_animals_in_shared_tanks_are_judged_on_the_tanks_and_lose_nothing_for_housing(tmp_path):
    root = _toy_changed(tmp_path, "studyr2017", _sample(
        n=120, unit="fish", species=COD, experimental_unit={"unit": "tanks", "n": 4}))
    _, j = judge(root)
    finding = j.findings["studyr2017.f1"]
    assert finding.base == pytest.approx(0.30)  # 0.60, 4 tanks -0.20, not preregistered -0.10
    assert "imprecise (4 tanks)" in confidence.describe_steps(finding)
    assert "housing" not in confidence.describe_steps(finding)
    assert not any("Housing" in flag for flag in finding.flags)


@pytest.mark.parametrize("fields, base", [
    ({}, 0.50),                                 # 900 people, no unit
    ({"n": 120, "unit": "people"}, 0.50),
    ({"n": 12, "unit": "studies"}, 0.50),       # judged by its interval: there is none
    ({"n": 120, "unit": "fish"}, 0.50),         # no species: not marked as animals
])
def test_samples_that_are_not_marked_as_animals_take_no_housing_step(tmp_path, fields, base):
    root = _toy_changed(tmp_path, "studyr2017", _sample(**fields))
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(base)
    assert "housing" not in confidence.describe_steps(j.findings["studyr2017.f1"])


@pytest.mark.parametrize("fields", [
    {"n": 12, "unit": "studies", "species": COD},
    {"n": 30, "unit": "trials", "species": [COD, "Pollachius virens"]},
])
def test_research_on_animals_is_judged_by_its_interval_and_takes_no_housing_step(tmp_path, fields):
    """A sample of studies of fish has no n of fish for the worst case to replace: like any sample of research,
    only its interval says how precise it is, and here there is none. 0.60 - 0.10 (not preregistered)."""
    root = _toy_changed(tmp_path, "studyr2017", _sample(**fields))
    _, j = judge(root)
    finding = j.findings["studyr2017.f1"]
    assert finding.base == pytest.approx(0.50)
    assert "but no interval, so precision isn't judged" in confidence.describe_steps(finding)
    assert "housing" not in confidence.describe_steps(finding)
    assert not any("Housing" in flag for flag in finding.flags)


def test_no_finding_in_the_corpus_or_the_toy_takes_a_housing_step(real):
    _, toy = judge(TOY)
    for judgement in (real, toy):
        assert not any("housing" in confidence.describe_steps(f) for f in judgement.findings.values())


def test_the_experimental_unit_has_a_quote_of_its_own_and_it_is_checked(tmp_path):
    """A sample keeps the quote for its n and, beside it, the one that says how the animals were kept."""
    housing = {"unit": "tanks", "n": 4, "receipt": {"quote": {"exact": "two tanks per treatment"}}}
    root = _toy_changed(tmp_path, "studyr2017", _sample(species=COD, experimental_unit=housing))
    text = root / ".cache" / "sources" / "studyr2017" / "text.txt"
    text.parent.mkdir(parents=True)
    text.write_text("Staff at three firms. Fish were held in two tanks per\ntreatment. Then diligence fell. "
                    "So fatigue lowers diligence.", encoding="utf-8")
    corpus = load(root)
    assert ("studyr2017.s1 experimental unit", "two tanks per treatment") in list(checks.receipts(corpus, "studyr2017"))
    assert checks.check_quotes(corpus, "studyr2017") == (4, 4, True)
    text.write_text("Staff at three firms. Then diligence fell. So fatigue lowers diligence.", encoding="utf-8")
    corpus = load(root)
    assert checks.check_quotes(corpus, "studyr2017") == (3, 4, True)
    missing = "studyr2017.s1 experimental unit: quote not found in studyr2017's text: 'two tanks per treatment'"
    assert corpus.problems == [missing]


def test_fish_that_share_a_tank_are_counted_as_tanks(tmp_path):
    """120 fish in 2 tanks per CO2 level. The CO2 was set per tank and the fish in a tank share its water,
    so 4 tanks are what's independent: a very small sample, however many fish."""
    def tanks(data):
        data["samples"][0].update(n=120, unit="fish", experimental_unit={"unit": "tanks", "n": 4})

    root = _toy_changed(tmp_path, "studyr2017", tanks)
    _, j = judge(root)
    assert j.findings["studyr2017.f1"].base == pytest.approx(0.30)  # 0.60, 4 tanks -0.20, not preregistered -0.10
    assert "imprecise (4 tanks)" in confidence.describe_steps(j.findings["studyr2017.f1"])
    _, counted = judge(root, without("imprecision.n_counts", root=root))
    assert counted.findings["studyr2017.f1"].base == pytest.approx(0.50)
    assert "120 fish: precise enough" in confidence.describe_steps(counted.findings["studyr2017.f1"])


def test_a_meta_analysis_says_what_its_n_counts_or_gives_it_bare(tmp_path):
    """A review's n can be participants or studies. It is printed with the unit the record gives, and
    never called effects when the record doesn't say so."""
    def review(unit):
        def change(data):
            data["findings"][0]["design"]["kind"] = "meta_analysis"
            data["samples"][0]["n"] = 2438
            if unit:
                data["samples"][0]["unit"] = unit
        return change

    for unit, words in (("participants", "2438 participants"), (None, "n = 2438")):
        root = _toy_changed(tmp_path / (unit or "bare"), "studyr2017", review(unit))
        _, j = judge(root)
        assert f"{words} but no interval, so precision isn't judged" in confidence.describe_steps(j.findings["studyr2017.f1"])


def test_a_case_report_is_not_marked_down_twice_for_being_one_case(tmp_path):
    def one_case(data):
        data["findings"][0]["design"]["kind"] = "case_report"

    root = _toy_changed(tmp_path, "hart2007", one_case)
    _, j = judge(root)
    assert j.findings["hart2007.f1"].base == pytest.approx(0.20)  # 0.30, not preregistered
    assert "one case" in confidence.describe_steps(j.findings["hart2007.f1"])
    _, twice = judge(root, without("imprecision.not_for", root=root))
    assert twice.findings["hart2007.f1"].base == pytest.approx(0.10)  # 0.30, small sample, not preregistered


# --- the numbers the write-up quotes ------------------------------------------------------------------


def test_the_numbers_the_write_up_quotes(real):
    assert real.findings["dang2018.f6"].final == pytest.approx(0.21)  # Vadillo's reanalysis: 0.70 to 0.21
    assert real.conclusions["lurquin2016.c2"].confidence == pytest.approx(0.80)
    assert real.conclusions["dang2018.c1"].confidence == pytest.approx(0.35)
    _, toy = judge(TOY)
    assert toy.findings["hart2007.f1"].base == pytest.approx(0.60)  # Paper A: 72 students, not preregistered
    assert toy.conclusions["studyq2015.c1"].confidence == pytest.approx(0.12)
    assert toy.conclusions["studyr2017.c1"].confidence == pytest.approx(0.56)
