"""The scripts behind the essay's numbers judge by cfx's own rules, not copies of them."""

from __future__ import annotations

import importlib.util
import random
import shutil
import sys
from pathlib import Path

import pytest
import yaml

from checkable_findings import checks, confidence
from checkable_findings.corpus import load, load_rules

REPO = Path(__file__).resolve().parents[1]
TOY = Path(__file__).parent / "fixtures" / "toy"
COD = "Gadus morhua"


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("sample", [
    {"n": 900},
    {"n": 40, "unit": "people"},
    {"n": 120, "unit": "fish", "species": COD},                                          # housing not reported
    {"n": 120, "unit": "fish", "species": COD, "experimental_unit": {"unit": "tanks", "n": 4}},
    {"n": 12, "unit": "studies", "species": COD},                                        # research: by interval
])
def test_the_essay_audit_scores_a_source_as_cfx_scores_the_same_sample(tmp_path, sample):
    """The register has no records, only what each source is, but its start and imprecision step are cfx's.
    The toy's studyr2017.f1 is observational and not preregistered, with no other step."""
    shutil.copytree(TOY, tmp_path, dirs_exist_ok=True)
    path = tmp_path / "extracted" / "studyr2017.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["samples"][0].update(sample)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    corpus = load(tmp_path)
    rules = load_rules(tmp_path)
    base = confidence.judge(corpus, rules, checks.run(corpus)).findings["studyr2017.f1"].base
    audit = _script("essay_audit")
    score, _ = audit.own_score({"read": "original", "design": "observational", "preregistered": False, **sample},
                               rules)
    assert score == pytest.approx(base)


def test_the_essay_audit_tells_two_rule_files_of_the_same_name_apart(tmp_path, monkeypatch, capsys):
    audit = _script("essay_audit")
    copy = tmp_path / "rules.yaml"
    shutil.copy(REPO / "rules" / "rules.yaml", copy)
    monkeypatch.setattr(sys, "argv", ["essay_audit.py", "--root", str(REPO), "--rules", "rules/rules.yaml", str(copy)])
    assert audit.main() == 0
    out = capsys.readouterr().out
    assert "Each line, rules/rules.yaml" in out
    assert f"Each line, {copy}" in out
    monkeypatch.setattr(sys, "argv", ["essay_audit.py", "--root", str(REPO), "--rules", "rules/rules.yaml",
                                      "rules/rules.yaml"])
    assert audit.main() == 1


def test_the_sweep_varies_the_starting_values_by_question_on_a_stream_of_their_own():
    sweep = _script("sensitivity_sweep")
    base = load_rules(REPO)
    start = base["start_by_question"]["descriptive"]["observational"]
    rng, question_rng = random.Random(1), random.Random("1:start_by_question")
    drawn = [sweep.perturb(base, rng, question_rng) for _ in range(50)]
    values = [r["start_by_question"]["descriptive"]["observational"] for r in drawn]
    assert len(set(values)) > 10
    assert all(start - 0.10 - 1e-9 <= v <= start + 0.10 + 1e-9 for v in values)
    # The other draws don't depend on the question stream, so adding it changed no published number.
    again = sweep.perturb(base, random.Random(1), random.Random("another"))
    first = {k: v for k, v in drawn[0].items() if k != "start_by_question"}
    assert {k: v for k, v in again.items() if k != "start_by_question"} == first
