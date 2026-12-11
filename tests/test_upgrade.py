"""Moving records from the first shape (results, claims, figures, dependencies) to the four objects."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from checkable_findings import checks, cli, export, sources, upgrade
from checkable_findings.corpus import _validators, load

REPO = Path(__file__).resolve().parents[1]

OLD = """# A comment that must survive.
study: old2015
kind: paper
year: 2015
extracted: {by: test, date: 2026-12-09, checked_by_person: false}
samples:
  - {id: old2015.s1, n: 40, population: {as_written: students}, receipt: {quote: {exact: "forty students"}}}
results:
  # The main test
  - id: old2015.r1
    label: Remember vs ignore
    sample: old2015.s1
    estimand: {outcome: {as_written: effort}}
    groups:
      a: {n: 20, mean: "2.19", sd: "2.50"}
      b: {n: 20, mean: "4.69", sd: "2.67"}
    design: randomised_experiment
    preregistered: true
    where: {section: Results, table: 1}
    receipt: {quote: {exact: "the first result"}}
  - id: old2015.r2
    label: A second measure on the same chart
    sample: old2015.s1
    estimand: {outcome: {as_written: effort}}
    groups:
      a: {n: 20, mean: "7.26", sd: "2.48"}
    design: randomised_experiment
    preregistered: unclear
    receipt: {quote: {exact: "the second result"}}
figures:
  - id: old2015.f1
    figure: 2
    encoding: {y: effort, error_bars: standard_error}
    rows:
      - {x: a, mean: 2.20, compare_to: {result: old2015.r1, group: a}}
      - {x: b, mean: 4.70, compare_to: {result: old2015.r1, group: b}}
      - {x: c, mean: 7.30, compare_to: {result: old2015.r2, group: a}}
    measured: {image: f2.png, method: by eye, pixel_tolerance: 1.5}
    receipt: {quote: {exact: "the caption"}}
claims:
  - id: old2015.c1
    says: Effort differs.
    where: {section: Abstract}
    rests_on:
      - {result: old2015.r1, role: supports}
      - {claim: other2010.c1, role: assumes}
      - {paper: someone2009, role: supports, route: theirs, quote: "as someone found"}
    receipt: {quote: {exact: "effort differs"}}
dependencies:
  - id: old2015.d1
    from: old2015.r1
    to: someone2009
    role: contradicts
    receipt: {quote: {exact: "unlike someone"}}
"""


@pytest.fixture
def old_root(tmp_path):
    root = tmp_path / "corpus"
    (root / "extracted").mkdir(parents=True)
    (root / "vocab").mkdir()
    (root / "extracted" / "old2015.yaml").write_text(OLD, encoding="utf-8")
    (root / "vocab" / "vocab.yaml").write_text(
        "concepts:\n  - {id: a, label: a}\n  - {id: b, label: b}\n"
        "mappings:\n  - {subject: a, relation: narrower_than, object: b, confidence: 0.8, receipt: {by: t, reason: r}}\n",
        encoding="utf-8")
    return root


def test_the_old_shape_is_refused_with_a_pointer(old_root):
    problems = load(old_root).problems
    assert any("run `checkable upgrade`" in p for p in problems)


def test_upgrade_moves_everything_to_four_objects(old_root):
    assert upgrade.upgrade(old_root) == ["extracted/old2015.yaml", "vocab/vocab.yaml"]
    text = (old_root / "extracted" / "old2015.yaml").read_text()
    assert text.startswith("# A comment that must survive.\nsource: old2015")
    assert "# The main test" in text
    corpus = load(old_root)
    assert corpus.problems == []
    f1, f2 = corpus.findings["old2015.f1"], corpus.findings["old2015.f2"]
    assert f1["design"] == {"kind": "randomised_experiment", "preregistered": True}
    assert f1["where"][0] == {"form": "table", "table": 1, "section": "Results"}
    assert [e["form"] for e in f1["where"]] == ["table", "figure"]
    assert [r["group"] for r in f1["where"][1]["rows"]] == ["a", "b"]
    assert f2["where"][0] == {"form": "text"} and [r["x"] for r in f2["where"][1]["rows"]] == ["c"]
    assert f1["where"][1]["chart"] == f2["where"][1]["chart"]  # one chart, shared through an anchor
    assert "&old2015-figure-2" in text and "*old2015-figure-2" in text
    links = {link["id"]: link for link in corpus.links}
    assert links["old2015.l1"] | {} == {"id": "old2015.l1", "from": "old2015.f1", "to": "old2015.c1", "role": "supports"}
    assert (links["old2015.l2"]["from"], links["old2015.l2"]["to"]) == ("old2015.c1", "other2010.c1")
    assert links["old2015.l3"]["receipt"] == {"quote": {"exact": "as someone found"}}
    assert (links["old2015.l4"]["from"], links["old2015.l4"]["role"]) == ("old2015.f1", "contradicts")
    assert [p.id for p in corpus.premises("old2015.c1")] == ["old2015.f1", "other2010.c1", "someone2009"]
    assert corpus.mappings[0]["relation"] == "broadMatch"
    assert upgrade.upgrade(old_root) == []  # running it again changes nothing


def test_the_caption_is_counted_once(old_root, tmp_path):
    upgrade.upgrade(old_root)
    cache = old_root / ".cache" / "sources" / "old2015"
    cache.mkdir(parents=True)
    cache.joinpath("text.txt").write_text("forty students; the first result; the second result; the caption; "
                                          "effort differs; as someone found; unlike someone", encoding="utf-8")
    corpus = load(old_root)
    assert checks.check_quotes(corpus, "old2015") == (7, 7, True)


def test_the_repository_is_in_the_new_shape():
    for root in (REPO, REPO / "examples" / "county-floods", REPO / "tests" / "fixtures" / "toy",
                 REPO / "tests" / "fixtures" / "lineup"):
        assert upgrade.upgrade(root, write=False) == [], root


def test_command(old_root, capsys):
    assert cli.main(["--root", str(old_root), "upgrade", "--dry-run"]) == 0
    assert "Would upgrade 2 files" in capsys.readouterr().out
    assert "study: old2015" in (old_root / "extracted" / "old2015.yaml").read_text()
    assert cli.main(["--root", str(old_root), "upgrade"]) == 0
    assert cli.main(["--root", str(old_root), "upgrade"]) == 0
    assert "Nothing to upgrade" in capsys.readouterr().out


# --- the other standards -------------------------------------------------------------


def test_nanopublications(tmp_path):
    corpus = load(REPO / "tests" / "fixtures" / "toy")
    written = export.write_nanopubs(corpus, tmp_path)
    assert len(written) == len(corpus.findings) + len(corpus.conclusions)
    np = json.loads((tmp_path / "hart2007.f1.jsonld").read_text())
    graphs = {g["@id"]: g["@graph"] for g in np["@graph"]}
    assert set(graphs) == {"sub:Head", "sub:assertion", "sub:provenance", "sub:pubinfo"}
    [head] = graphs["sub:Head"]
    assert head["@type"] == "np:Nanopublication" and head["np:hasAssertion"] == {"@id": "sub:assertion"}
    [finding] = graphs["sub:assertion"]
    assert finding["@type"] == "cf:Finding" and finding["cf:estimate"]["cf:valueAsPrinted"] == "0.78"
    [prov] = graphs["sub:provenance"]
    assert prov["oa:hasTarget"]["oa:hasSelector"] == {"@type": "oa:TextQuoteSelector", "oa:exact": "gave up sooner"}
    conclusion = json.loads((tmp_path / "studyr2017.c1.jsonld").read_text())
    [node] = next(g["@graph"] for g in conclusion["@graph"] if g["@id"] == "sub:assertion")
    assert node["cf:supportedBy"] == [{"@id": "item:studyr2017.f1"}]
    assert node["cf:assumes"] == [{"@id": "item:studyp2014.c1"}]


def test_a_page_that_changes_on_every_download_is_fingerprinted_by_its_text(tmp_path):
    page = tmp_path / "article.html"
    page.write_text('<html><head><meta name="ncbi_phid" content="ABC123"></head><body><p>The effect was small.</p>'
                    '<input type="hidden" name="csrfmiddlewaretoken" value="xyz"></body></html>', encoding="utf-8")
    text_sha = hashlib.sha256(sources.to_text(page).encode()).hexdigest()
    assert sources.fingerprint(page, {"fingerprint": "text"}) == text_sha
    page.write_text(page.read_text().replace("ABC123", "DEF456").replace("xyz", "uvw"), encoding="utf-8")
    assert sources.fingerprint(page, {"fingerprint": "text"}) == text_sha  # tokens changed, text didn't
    assert sources.fingerprint(page, {}) != text_sha


def test_source_kinds():
    validator = _validators()["source"]
    lurquin = load(REPO).sources["lurquin2016"]
    notice = {**lurquin, "id": "lurquin2016n", "kind": "notice"}
    assert list(validator.iter_errors(notice))  # a notice must say what it is about
    notice["notice"] = {"type": "retraction", "about": "lurquin2016"}
    assert list(validator.iter_errors(notice)) == []
    news = {k: v for k, v in lurquin.items() if k != "doi"} | {"kind": "news"}
    assert list(validator.iter_errors(news)) == []  # news needs no DOI; a paper does
    assert list(validator.iter_errors({**news, "kind": "paper"}))
    with_ids = {**lurquin, "authors": [{"name": "Lurquin JH", "orcid": "0000-0002-1825-0097"}, "Michaelson LE"],
                "ids": {"pmcid": "PMC4974013"}, "institutions": [{"name": "University of Colorado Boulder",
                                                                   "ror": "02ttsq026"}]}
    assert list(validator.iter_errors(with_ids)) == []
