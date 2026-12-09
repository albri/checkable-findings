from pathlib import Path

import pytest

from groundwork import checks, confidence
from groundwork.corpus import load, load_rules

TOY = Path(__file__).parent / "fixtures" / "toy"


def judge(root=TOY, **load_args):
    corpus = load(root, **load_args)
    assert corpus.problems == []
    rules = load_rules(root, "v0")
    return corpus, confidence.judge(corpus, rules, checks.run(corpus))


def conf(judgement, cid):
    return judgement.claims[cid].confidence


def test_field_guide_before_the_replication():
    _, j = judge(leave_out={"rep2016"})
    assert conf(j, "hart2007.c1") == pytest.approx(0.60)
    assert conf(j, "okafor2011.c1") == pytest.approx(0.60)
    assert conf(j, "studyp2014.c1") == pytest.approx(0.60)
    assert conf(j, "studyq2015.c1") == pytest.approx(0.60)
    assert conf(j, "studyr2017.c1") == pytest.approx(0.80)


def test_field_guide_after_the_replication():
    _, j = judge()
    assert j.results["hart2007.r1"].base == pytest.approx(0.60)
    assert j.results["hart2007.r1"].final == pytest.approx(0.12)
    assert conf(j, "studyq2015.c1") == pytest.approx(0.12)
    assert conf(j, "studyr2017.c1") == pytest.approx(0.56)


def test_as_of_leaves_out_later_papers():
    corpus = load(TOY, as_of=2015)
    assert "rep2016" in corpus.left_out and "studyr2017" in corpus.left_out
    assert "studyq2015" in corpus.studies


def test_scope_mismatch_is_flagged_not_scored():
    corpus, j = judge()
    flags = [f for f in checks.run(corpus) if f.status == "flag"]
    assert [(f.item, f.check) for f in flags] == [("studyq2015.c1", "scope: population")]
    assert conf(j, "studyq2015.c1") == pytest.approx(0.12)


def test_routes_through_the_same_sample_count_once(tmp_path):
    copy_toy(tmp_path)
    (tmp_path / "extracted" / "both2018.yaml").write_text(
        """study: both2018
kind: paper
year: 2018
extracted: {by: test, date: 2026-12-09, checked_by_person: false}
samples: []
results: []
claims:
  - id: both2018.c1
    says: Two routes that both lead back to Hart and Moreno's sample.
    rests_on:
      - {claim: okafor2011.c1, role: supports, route: a}
      - {claim: studyp2014.c1, role: supports, route: b}
    receipt: {quote: {exact: "abc"}}
""",
        encoding="utf-8",
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    claim = j.claims["both2018.c1"]
    assert claim.clusters == [["b", "a"]] or claim.clusters == [["a", "b"]]
    assert claim.confidence == pytest.approx(0.60)  # not 1 - 0.4 * 0.4 = 0.84


def test_retraction_sets_the_base_near_zero(tmp_path):
    copy_toy(tmp_path)
    (tmp_path / "outcomes").mkdir()
    (tmp_path / "outcomes" / "retractions.yaml").write_text(
        "outcomes:\n  - {paper: hart2007, kind: retraction, source: test}\n", encoding="utf-8"
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    assert j.results["hart2007.r1"].base == pytest.approx(0.02)
    assert conf(j, "studyq2015.c1") == pytest.approx(0.02)
    assert conf(j, "studyr2017.c1") == pytest.approx(1 - 0.98 * 0.5)


def test_unread_premises_are_skipped_and_reported(tmp_path):
    copy_toy(tmp_path)
    claim_file = tmp_path / "extracted" / "studyq2015.yaml"
    claim_file.write_text(
        claim_file.read_text(encoding="utf-8").replace(
            "rests_on: [{claim: okafor2011.c1, role: applies}]",
            "rests_on: [{claim: okafor2011.c1, role: applies}, {paper: nobody1999, role: supports, route: x}]",
        ),
        encoding="utf-8",
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    q = j.claims["studyq2015.c1"]
    assert (q.read, q.total) == (1, 2)
    assert q.confidence == pytest.approx(0.60)
    assert any("can't be read" in f for f in q.flags)


def test_loops_are_refused(tmp_path):
    copy_toy(tmp_path)
    hart = tmp_path / "extracted" / "hart2007.yaml"
    hart.write_text(
        hart.read_text(encoding="utf-8").replace(
            "rests_on: [{result: hart2007.r1, role: supports}]",
            "rests_on: [{result: hart2007.r1, role: supports}, {claim: okafor2011.c1, role: assumes}]",
        ),
        encoding="utf-8",
    )
    corpus = load(tmp_path)
    with pytest.raises(ValueError, match="loop"):
        confidence.judge(corpus, load_rules(tmp_path, "v0"), [])


def test_why_explains_the_numbers():
    corpus, j = judge()
    text = "\n".join(confidence.explain(corpus, j, "studyr2017.c1"))
    assert "0.60 × (1 − 0.80) = 0.12" in text
    assert "1 − (1 − 0.12) × (1 − 0.50) = 0.56" in text


def copy_toy(target: Path) -> None:
    import shutil

    shutil.copytree(TOY, target, dirs_exist_ok=True)
