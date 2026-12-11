"""The sensitivity sweep behind the essay's stability numbers."""

from __future__ import annotations

import importlib.util
import random
from pathlib import Path

from checkable_findings.corpus import load_rules

REPO = Path(__file__).resolve().parents[1]


def _script(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
