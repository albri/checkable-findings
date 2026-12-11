import shutil
from pathlib import Path

import pytest

from checkable_findings import checks, cli, confidence
from checkable_findings.corpus import load, load_rules

TOY = Path(__file__).parent / "fixtures" / "toy"
REPO = Path(__file__).resolve().parents[1]


def judge(root=TOY, **load_args):
    corpus = load(root, **load_args)
    assert corpus.problems == []
    rules = load_rules(root)
    return corpus, confidence.judge(corpus, rules, checks.run(corpus))


def conf(judgement, cid):
    return judgement.conclusions[cid].confidence


def test_field_guide_before_the_replication():
    _, j = judge(leave_out={"rep2016"})
    assert conf(j, "hart2007.c1") == pytest.approx(0.60)
    assert conf(j, "okafor2011.c1") == pytest.approx(0.60)
    assert conf(j, "studyp2014.c1") == pytest.approx(0.60)
    assert conf(j, "studyq2015.c1") == pytest.approx(0.60)
    # Two separate routes, 0.60 and 0.50, would add up to 0.80; together they rise at most one step (0.10)
    # above the stronger.
    assert conf(j, "studyr2017.c1") == pytest.approx(0.70)


def test_field_guide_after_the_replication():
    _, j = judge()
    assert j.findings["hart2007.f1"].base == pytest.approx(0.60)
    assert j.findings["hart2007.f1"].final == pytest.approx(0.12)
    assert conf(j, "studyq2015.c1") == pytest.approx(0.12)
    assert conf(j, "studyr2017.c1") == pytest.approx(0.56)


def test_as_of_leaves_out_later_papers():
    corpus = load(TOY, as_of=2015)
    assert "rep2016" in corpus.left_out and "studyr2017" in corpus.left_out
    assert "studyq2015" in corpus.extracted


def test_scope_mismatch_is_flagged_not_scored():
    corpus, j = judge()
    flags = [r for r in checks.run(corpus) if r.status == "flag"]
    assert [(r.item, r.check) for r in flags] == [("studyq2015.c1", "scope: population")]
    assert conf(j, "studyq2015.c1") == pytest.approx(0.12)


def test_routes_through_the_same_sample_count_once(tmp_path):
    copy_toy(tmp_path)
    (tmp_path / "extracted" / "both2018.yaml").write_text(
        """source: both2018
kind: paper
year: 2018
extracted: {by: test, date: 2026-12-09, checked_by_person: false}
conclusions:
  - id: both2018.c1
    says: Two routes that both lead back to Hart and Moreno's sample.
    receipt: {quote: {exact: "abc"}}
links:
  - {id: both2018.l1, from: okafor2011.c1, to: both2018.c1, role: supports, route: a}
  - {id: both2018.l2, from: studyp2014.c1, to: both2018.c1, role: supports, route: b}
""",
        encoding="utf-8",
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    both = j.conclusions["both2018.c1"]
    assert both.clusters == [["b", "a"]] or both.clusters == [["a", "b"]]
    assert both.confidence == pytest.approx(0.60)  # not 1 - 0.4 * 0.4 = 0.84


def test_links_from_other_sources_are_not_premises(tmp_path):
    """Only a conclusion's own source says what it rests on; a later source saying "X supports C" is shown only."""
    copy_toy(tmp_path)
    (tmp_path / "extracted" / "later2019.yaml").write_text(
        """source: later2019
kind: paper
year: 2019
extracted: {by: test, date: 2026-12-09, checked_by_person: false}
links:
  - {id: later2019.l1, from: rep2016.f1, to: hart2007.c1, role: supports, receipt: {quote: {exact: "abc"}}}
""",
        encoding="utf-8",
    )
    corpus, j = judge(tmp_path)
    assert [p.id for p in corpus.premises("hart2007.c1")] == ["hart2007.f1"]
    assert conf(j, "hart2007.c1") == pytest.approx(0.12)


def test_retraction_sets_the_base_near_zero(tmp_path):
    """A retraction is a source of its own (a notice) with a link: notice retracts hart2007."""
    copy_toy(tmp_path)
    (tmp_path / "extracted" / "hart2007n.yaml").write_text(
        """source: hart2007n
kind: notice
year: 2016
extracted: {by: test, date: 2026-12-09, checked_by_person: false}
links:
  - {id: hart2007n.l1, from: hart2007n, to: hart2007, role: retracts, receipt: {quote: {exact: "is retracted"}}}
""",
        encoding="utf-8",
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    assert j.findings["hart2007.f1"].base == pytest.approx(0.02)
    assert j.findings["hart2007.f1"].steps[-1].grade == "retraction"
    assert conf(j, "studyq2015.c1") == pytest.approx(0.02)
    assert conf(j, "studyr2017.c1") == pytest.approx(1 - 0.98 * 0.5)


def test_unread_premises_are_skipped_and_reported(tmp_path):
    copy_toy(tmp_path)
    claim_file = tmp_path / "extracted" / "studyq2015.yaml"
    claim_file.write_text(
        claim_file.read_text(encoding="utf-8").replace(
            "  - {id: studyq2015.l1, from: studyq2015.c1, to: okafor2011.c1, role: applies}\n",
            "  - {id: studyq2015.l1, from: studyq2015.c1, to: okafor2011.c1, role: applies}\n"
            "  - {id: studyq2015.l2, from: nobody1999, to: studyq2015.c1, role: supports, route: x}\n",
        ),
        encoding="utf-8",
    )
    _, j = judge(tmp_path, leave_out={"rep2016"})
    q = j.conclusions["studyq2015.c1"]
    assert (q.read, q.total) == (1, 2)
    assert q.confidence == pytest.approx(0.60)
    assert any("can't be read" in f for f in q.flags)
    assert q.coverage == ["not read yet: nobody1999"]


def test_loops_are_refused(tmp_path):
    copy_toy(tmp_path)
    hart = tmp_path / "extracted" / "hart2007.yaml"
    hart.write_text(
        hart.read_text(encoding="utf-8").replace(
            "  - {id: hart2007.l1, from: hart2007.f1, to: hart2007.c1, role: supports}\n",
            "  - {id: hart2007.l1, from: hart2007.f1, to: hart2007.c1, role: supports}\n"
            "  - {id: hart2007.l2, from: hart2007.c1, to: okafor2011.c1, role: assumes}\n",
        ),
        encoding="utf-8",
    )
    corpus = load(tmp_path)
    with pytest.raises(ValueError, match="loop"):
        confidence.judge(corpus, load_rules(tmp_path), [])


def test_why_explains_the_numbers():
    corpus, j = judge()
    text = "\n".join(confidence.explain(corpus, j, "studyr2017.c1"))
    assert "0.60 × (1 − 0.80) = 0.12" in text
    assert "1 − (1 − 0.12) × (1 − 0.50) = 0.56" in text


def copy_toy(target: Path) -> None:
    import shutil

    shutil.copytree(TOY, target, dirs_exist_ok=True)


def test_steps_are_filed_under_grade_and_coverage_says_what_is_not_known():
    _, j = judge()
    hart = j.findings["hart2007.f1"]
    assert [s.grade for s in hart.steps] == ["start", "imprecision", "risk_of_bias"]
    lines = confidence.describe_by_grade(hart)
    assert lines[0] == "starting point: randomised experiment 0.80"
    assert "imprecision: imprecise (72 people) -0.10" in lines
    assert any(line.startswith("inconsistency: contradicted by rep2016.f1") for line in lines)
    assert "risk of bias: not assessed" in hart.coverage and "funding: not recorded" in hart.coverage


def test_risk_of_bias_and_declared_facts_follow_the_rules(tmp_path):
    copy_toy(tmp_path)
    hart = tmp_path / "extracted" / "hart2007.yaml"
    hart.write_text(hart.read_text(encoding="utf-8").replace(
        "    design: {kind: randomised_experiment, preregistered: false}\n",
        "    design:\n      kind: randomised_experiment\n      preregistered: false\n"
        "      risk_of_bias:\n        tool: rob2\n        by: test\n        domains:\n"
        "          randomisation: {judgement: high, why: allocation by day of the week}\n"
        "          reported_result: {judgement: high, why: no plan}\n",
    ).replace("extracted: {by: test fixture, date: 2026-12-09, checked_by_person: false}\n",
              "extracted: {by: test fixture, date: 2026-12-09, checked_by_person: false}\n"
              "declared:\n  funding: {status: funded, funders: [{name: A company}]}\n"
              "  conflicts: {status: declared, detail: the first author consults for A company}\n"), encoding="utf-8")
    rules = tmp_path / "rules" / "rules.yaml"
    rules.write_text(rules.read_text(encoding="utf-8").replace("declared: {}\n", "declared: {conflicts: {declared: 0.05}}\n"),
                     encoding="utf-8")
    _, j = judge(tmp_path, leave_out={"rep2016"})
    steps = [(s.reason, s.change) for s in j.findings["hart2007.f1"].steps]
    assert ("high risk of bias (randomisation)", -0.10) in steps  # reported_result is left to the preregistration step
    assert ("conflicts: declared", -0.05) in steps
    assert j.findings["hart2007.f1"].base == pytest.approx(0.80 - 0.10 - 0.10 - 0.10 - 0.05)


@pytest.mark.parametrize("corpus", [".", "examples/county-floods"])
def test_the_published_judgements_are_what_the_code_gives_now(tmp_path, corpus):
    """judged/confidence.yaml and REPORT.md regenerate byte for byte from the records, so the numbers the essay
    and the docs quote can't drift from the code. Neither needs the fetched texts (checks.yaml does, so it isn't
    compared): this holds in a fresh clone."""
    published = REPO / corpus / "judged"
    root = tmp_path / "corpus"
    shutil.copytree(REPO / corpus, root, ignore=shutil.ignore_patterns(".*", "__pycache__", "judged"))
    assert cli.main(["--root", str(root), "confidence", "--write"]) == 0
    for name in ("confidence.yaml", "REPORT.md"):
        assert (root / "judged" / name).read_bytes() == (published / name).read_bytes(), (
            f"{corpus}/judged/{name} is out of date: run `checkable confidence --write`")


@pytest.mark.parametrize("command", [["confidence"], ["why", "hart2007.c1"]])
def test_a_missing_or_broken_rule_file_is_reported_not_raised(tmp_path, capsys, command):
    assert cli.main(["--root", str(TOY), *command, "--rules", str(tmp_path / "nope.yaml")]) == 1
    assert "no rule file at" in capsys.readouterr().err
    broken = tmp_path / "broken.yaml"
    for text, said in (("name: broken\n", "broken.yaml"), ("name: [unclosed\n", "isn't readable YAML")):
        broken.write_text(text, encoding="utf-8")
        assert cli.main(["--root", str(TOY), *command, "--rules", str(broken)]) == 1
        assert said in capsys.readouterr().err
