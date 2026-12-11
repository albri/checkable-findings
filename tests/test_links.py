"""Links between sources, and what changes when one enters."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from checkable_findings import checks, cli, confidence, links
from checkable_findings.corpus import load, load_rules

TOY = Path(__file__).parent / "fixtures" / "toy"


def test_replication_entering_matches_the_field_guide():
    moved, conclusions, _ = links.enters(TOY, "rep2016")
    by_id = {c.id: c for c in conclusions}
    assert by_id["studyq2015.c1"].before == pytest.approx(0.60)
    assert by_id["studyq2015.c1"].after == pytest.approx(0.12)
    assert by_id["studyr2017.c1"].before == pytest.approx(0.70)  # two routes, held to one step above the stronger
    assert by_id["studyr2017.c1"].after == pytest.approx(0.56)
    assert [f.id for f in moved] == ["hart2007.f1"]
    assert "contradicted by rep2016.f1" in moved[0].why[0]
    assert "its premise hart2007.c1 went from 0.60 to 0.12" in by_id["okafor2011.c1"].why


ROOT = Path(__file__).resolve().parents[1]


def test_a_replication_entering_the_real_corpus():
    """Vadillo et al. (2018) reanalyse the Many Labs 3 replication with the Stroop task that Dang's
    meta-analysis singled out, and say their result contradicts it. When Vadillo enters, Dang's
    Stroop-only estimate falls. Vohs et al. (2021) cites none of the other corpus papers and none of them
    can cite it, yet its preregistered finding joins the pool for the question, so the pool grows more
    certain of no effect and Dang's review, which says there is one, falls."""
    moved, conclusions, pooled = links.enters(ROOT, "vadillo2018")
    assert [(f.id, f.before, f.after) for f in moved] == [("dang2018.f6", 0.70, pytest.approx(0.21))]
    assert "contradicted by vadillo2018.f1" in moved[0].why[0]
    assert [(c.id, c.before, c.after) for c in conclusions] == [("dang2018.c1", pytest.approx(0.42), pytest.approx(0.35))]
    moved, conclusions, pooled = links.enters(ROOT, "vohs2021")
    assert moved == []
    assert [(c.id, c.before, c.after) for c in conclusions] == [("dang2018.c1", pytest.approx(0.49), pytest.approx(0.35))]
    assert pooled == [
        "depletion-performance: d = -0.03 [-0.21, +0.15] from 8 → d = +0.01 [-0.10, +0.12] from 9",
        "depletion-performance (preregistered only): d = -0.22 [-0.50, +0.06] from 1 → d = -0.05 [-0.31, +0.22] from 2",
        "depletion-persistence: d = +0.07 [-0.18, +0.32] from 4 → d = +0.09 [-0.05, +0.23] from 5",
        "depletion-persistence (preregistered only): nothing lined up → d = +0.12 [-0.00, +0.24] from 1",
    ]


def test_a_source_that_is_read_but_moves_nothing():
    """Lurquin's general claim reads Carter 2013, but Carter 2014 (same lab, higher) already counts for it."""
    corpus = load(ROOT)
    assert links.readers(corpus, "carter2013") == ["lurquin2016.c2"]
    moved, conclusions, pooled = links.enters(ROOT, "carter2013")
    lines = links.describe_enters("carter2013", "the Checkable Findings rules of 2026-12-11", moved, conclusions, pooled, links.readers(corpus, "carter2013"))
    assert lines[2].startswith("Read by lurquin2016.c2, but that number doesn't move")
    assert "Line-ups" in lines  # Carter 2013's finding does line up for the broader question


def test_a_meta_analysis_entering_the_real_corpus():
    _, conclusions, _ = links.enters(ROOT, "carter2014")
    assert {c.id: (c.before, c.after) for c in conclusions} == {
        "carter2013.c3": (pytest.approx(0.60), pytest.approx(0.70)),
        "xu2014.c2": (pytest.approx(0.30), pytest.approx(0.79)),
    }


def test_a_notice_that_retracts_a_whole_paper_says_what_fell_and_why(tmp_path):
    """A notice links to the paper, not to its findings. The report used to say "Read by hart2007, but
    that number doesn't move" while listing hart2007's finding falling to the floor."""
    shutil.copytree(TOY, tmp_path, dirs_exist_ok=True)
    (tmp_path / "extracted" / "rep2016.yaml").unlink()
    (tmp_path / "extracted" / "hart2007n.yaml").write_text(
        """source: hart2007n
kind: notice
year: 2016
extracted: {by: test, date: 2026-12-11, checked_by_person: false}
links:
  - {id: hart2007n.l1, from: hart2007n, to: hart2007, role: retracts, receipt: {quote: {exact: "is retracted"}}}
""",
        encoding="utf-8",
    )
    moved, conclusions, pooled = links.enters(tmp_path, "hart2007n")
    assert [(f.id, f.before, f.after, f.why) for f in moved] == [
        ("hart2007.f1", pytest.approx(0.60), pytest.approx(0.02), ["retracted (hart2007n.l1)"])]
    assert links.readers(load(tmp_path), "hart2007n") == ["hart2007"]
    lines = links.describe_enters("hart2007n", "the rules", moved, conclusions, pooled,
                                  links.readers(load(tmp_path), "hart2007n"))
    assert not any(line.startswith("Read by") for line in lines)
    assert "hart2007.c1: 0.60 → 0.02" in "\n".join(lines)


def test_a_source_nothing_depends_on():
    moved, conclusions, pooled = links.enters(TOY, "studyr2017")
    assert moved == conclusions == pooled == []
    lines = links.describe_enters("studyr2017", "the Checkable Findings rules of 2026-12-11", moved, conclusions, pooled)
    assert "Nothing else changes" in lines[-1]


def test_gather_links():
    corpus = load(TOY)
    found = links.gather(corpus)
    roles = {(link.source, link.target): (link.role, link.moves) for link in found}
    assert roles[("okafor2011.c1", "hart2007.c1")] == ("extends", True)
    assert roles[("rep2016.f1", "hart2007.f1")] == ("contradicts", True)


def test_a_replication_that_did_not_hold_counts_as_a_contradiction(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    path = root / "extracted" / "rep2016.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("role: contradicts", "role: replicates\n    verdict: did_not_hold"),
                    encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    link = next(link for link in links.gather(corpus) if link.source == "rep2016.f1")
    assert (link.role, link.kind, link.moves) == ("replicates", "contradiction", True)
    judgement = confidence.judge(corpus, load_rules(root), [])
    assert judgement.findings["hart2007.f1"].final == pytest.approx(0.12)


def test_citations_that_build_on_a_source_are_shown_but_never_count(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    path = root / "extracted" / "studyr2017.yaml"
    text = path.read_text(encoding="utf-8").rstrip() + "\n"
    text += ("  - id: studyr2017.l3\n    from: studyr2017\n    to: hart2007.f1\n    role: applies\n"
             "    receipt: {quote: {exact: \"we used the same task\"}}\n")
    path.write_text(text, encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    link = next(link for link in links.gather(corpus) if link.source == "studyr2017")
    assert link.role == "applies" and not link.moves
    before = confidence.judge(load(TOY), load_rules(TOY), [])
    after = confidence.judge(corpus, load_rules(root), checks.run(corpus))
    assert after.conclusions["studyr2017.c1"].confidence == pytest.approx(before.conclusions["studyr2017.c1"].confidence)


def test_a_premise_on_a_whole_source_that_has_arrived_is_listed(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    path = root / "extracted" / "studyr2017.yaml"
    text = path.read_text(encoding="utf-8").rstrip() + "\n"
    path.write_text(text + "  - {id: studyr2017.l3, from: hart2007, to: studyr2017.c1, role: supports, route: extra}\n",
                    encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    judgement = confidence.judge(corpus, load_rules(root), [])
    assert any("rests on hart2007 as a whole, which is in the corpus now" in p for p in judgement.pending)


def test_commands(tmp_path, capsys):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    assert cli.main(["--root", str(root), "links"]) == 0
    assert "count towards confidence now" in capsys.readouterr().out
    assert cli.main(["--root", str(root), "enters", "rep2016", "--write"]) == 0
    assert "studyq2015.c1: 0.60 → 0.12" in capsys.readouterr().out
    assert (root / "judged" / "enters-rep2016.md").exists()
    assert cli.main(["--root", str(root), "enters", "nobody2020"]) == 1
