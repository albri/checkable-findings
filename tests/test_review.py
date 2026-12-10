"""review: a person confirms or corrects each card."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from checkable_findings import cli, review
from checkable_findings.corpus import load

TOY = Path(__file__).parent / "fixtures" / "toy"
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def toy(tmp_path):
    root = tmp_path / "toy"
    shutil.copytree(TOY, root)
    return root


def answers(*items):
    queue = list(items)
    return lambda prompt: queue.pop(0)


def quiet(_line):
    pass


def test_confirming_every_card_marks_the_source(toy):
    counts = review.run(toy, "rep2016", "AB", ask=answers("y", "y", "y"), say=quiet)
    assert counts == {"confirmed": 3, "corrected": 0, "skipped": 0}
    corpus = load(toy)
    assert corpus.problems == []
    data = corpus.extracted["rep2016"]
    assert data["extracted"]["checked_by_person"] is True
    assert all(item["receipt"]["checked_by_person"] for kind in ("samples", "findings", "links") for item in data[kind])
    log = yaml.safe_load((toy / "reviews" / "rep2016.yaml").read_text())
    assert [(e["item"], e["verdict"], e["by"]) for e in log] == [
        ("rep2016.s1", "confirmed", "AB"), ("rep2016.f1", "confirmed", "AB"), ("rep2016.l1", "confirmed", "AB")]


def test_a_conclusion_card_lists_what_it_rests_on(toy):
    lines = []
    review.run(toy, "studyr2017", "AB", ask=answers("s", "s", "q"), say=lines.append)
    card = next(line for line in lines if "conclusion studyr2017.c1" in line)
    assert 'rests on: assumes studyp2014.c1 "' in card and "(route theory)" in card
    assert 'rests on: supports studyr2017.f1 "' in card


def test_a_correction_keeps_printed_numbers_as_text(toy):
    counts = review.run(toy, "rep2016", "AB", ask=answers("s", "c", "estimate.value = 0.05", "", "misread the table", "q"),
                        say=quiet)
    assert counts == {"confirmed": 0, "corrected": 1, "skipped": 1}
    corpus = load(toy)
    assert corpus.problems == []
    finding = corpus.findings["rep2016.f1"]
    assert finding["estimate"]["value"] == "0.05"
    assert finding["receipt"]["checked_by_person"] is True
    assert not corpus.samples["rep2016.s1"]["receipt"].get("checked_by_person")
    assert corpus.extracted["rep2016"]["extracted"]["checked_by_person"] is False
    log = yaml.safe_load((toy / "reviews" / "rep2016.yaml").read_text())
    assert log == [{"item": "rep2016.f1", "verdict": "corrected", "by": "AB", "date": log[0]["date"],
                    "changes": [{"field": "estimate.value", "was": "0.04", "now": "0.05"}], "why": "misread the table"}]


def test_a_correction_that_breaks_the_format_is_refused(toy):
    lines = []
    counts = review.run(toy, "rep2016", "AB", ask=answers("s", "c", "design.preregistered = maybe", "", "", "q"),
                        say=lines.append)
    assert counts["corrected"] == 0
    assert any("doesn't fit the format" in line for line in lines)
    assert load(toy).findings["rep2016.f1"]["design"]["preregistered"] is True


def test_cards_already_checked_are_skipped_unless_asked(toy):
    review.run(toy, "rep2016", "AB", ask=answers("y", "y", "y"), say=quiet)
    lines = []
    review.run(toy, "rep2016", "AB", ask=answers(), say=lines.append)
    assert "Every card in rep2016 has been checked by a person." in lines
    counts = review.run(toy, "rep2016", "CD", ask=answers("q"), say=quiet, include_checked=True)
    assert counts == {"confirmed": 0, "corrected": 0, "skipped": 0}


def test_the_card_shows_the_words_and_the_checks(tmp_path):
    root = tmp_path / "repo"
    for part in ("extracted", "sources", "vocab", "rules"):
        shutil.copytree(REPO / part, root / part)
    lines = []
    review.run(root, "lurquin2016", "AB", ask=answers("y", "q"), say=lines.append)
    first, second = lines[0], lines[1]
    assert first.startswith("Card 1 of ") and "sample lurquin2016.s1" in first
    assert "from the words:" in first
    assert "finding lurquin2016.f1" in second
    assert "check [doesn't add up] d from t" in second
    text = (root / "extracted" / "lurquin2016.yaml").read_text()
    assert text.startswith("# Layer 1: what was pulled out of Lurquin et al. (2016)")  # comments survive
    assert load(root).samples["lurquin2016.s1"]["receipt"]["checked_by_person"] is True


def test_command(toy, monkeypatch, capsys):
    replies = iter(["y", "y", "y"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(replies))
    assert cli.main(["--root", str(toy), "review", "rep2016", "--by", "AB"]) == 0
    assert "3 confirmed" in capsys.readouterr().out
    assert cli.main(["--root", str(toy), "review", "nobody2020", "--by", "AB"]) == 1
