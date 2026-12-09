"""Links between studies, and what changes when one enters."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from groundwork import checks, cli, confidence, links
from groundwork.corpus import load, load_rules

TOY = Path(__file__).parent / "fixtures" / "toy"


def test_replication_entering_matches_the_field_guide():
    results, claims, _ = links.enters(TOY, "rep2016")
    by_id = {c.id: c for c in claims}
    assert by_id["studyq2015.c1"].before == pytest.approx(0.60)
    assert by_id["studyq2015.c1"].after == pytest.approx(0.12)
    assert by_id["studyr2017.c1"].before == pytest.approx(0.80)
    assert by_id["studyr2017.c1"].after == pytest.approx(0.56)
    assert [r.id for r in results] == ["hart2007.r1"]
    assert "contradicted by rep2016.r1" in results[0].why[0]
    assert "its premise hart2007.c1 went from 0.60 to 0.12" in by_id["okafor2011.c1"].why


def test_a_study_nothing_depends_on():
    results, claims, pooled = links.enters(TOY, "studyr2017")
    assert results == claims == pooled == []
    lines = links.describe_enters("studyr2017", "v0", results, claims, pooled)
    assert "Nothing else changes" in lines[-1]


def test_gather_links():
    corpus = load(TOY)
    found = links.gather(corpus)
    roles = {(link.source, link.target): (link.role, link.moves) for link in found}
    assert roles[("okafor2011.c1", "hart2007.c1")] == ("extends", True)
    assert roles[("rep2016.r1", "hart2007.r1")] == ("contradicts", True)


def test_citations_that_build_on_a_study_are_shown_but_never_count(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    path = root / "extracted" / "studyr2017.yaml"
    text = path.read_text(encoding="utf-8")
    text = text.rstrip() + "\n" if "dependencies:" in text else text.rstrip() + "\ndependencies:\n"
    text += ("  - id: studyr2017.d1\n    from: studyr2017\n    to: hart2007.r1\n    role: applies\n"
             "    receipt: {quote: {exact: \"we used the same task\"}}\n")
    path.write_text(text, encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    link = next(link for link in links.gather(corpus) if link.source == "studyr2017")
    assert link.role == "applies" and not link.moves
    before = confidence.judge(load(TOY), load_rules(TOY, "v0"), [])
    after = confidence.judge(corpus, load_rules(root, "v0"), checks.run(corpus))
    assert after.claims["studyr2017.c1"].confidence == pytest.approx(before.claims["studyr2017.c1"].confidence)


def test_a_premise_on_a_whole_study_that_has_arrived_is_listed(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    path = root / "extracted" / "studyr2017.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("rests_on:\n", "rests_on:\n      - {paper: hart2007, role: supports, route: extra}\n", 1),
                    encoding="utf-8")
    corpus = load(root)
    assert corpus.problems == []
    judgement = confidence.judge(corpus, load_rules(root, "v0"), [])
    assert any("rests on hart2007 as a whole, which is in the corpus now" in p for p in judgement.pending)


def test_commands(tmp_path, capsys):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    assert cli.main(["--root", str(root), "links"]) == 0
    assert "count towards confidence now" in capsys.readouterr().out
    assert cli.main(["--root", str(root), "enters", "rep2016", "--write"]) == 0
    assert "studyq2015.c1: 0.60 → 0.12" in capsys.readouterr().out
    assert (root / "judged" / "v0" / "enters-rep2016.md").exists()
    assert cli.main(["--root", str(root), "enters", "nobody2020"]) == 1
