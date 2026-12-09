"""Links between studies: who builds on whom, and what changes when a study enters.

Two kinds of link cross from one study to another:
- a premise: a claim's rests_on entry (supports, assumes, extends, applies) that
  points into another study. It moves confidence once that study is read.
- a dependency: contradicts (moves confidence), or a citation that builds on or
  mentions another study without being a premise (shown, never moves a number).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import checks, confidence, lineup
from .corpus import Corpus, load, load_rules, study_of

MOVES = {"supports", "assumes", "extends", "applies", "contradicts"}


@dataclass
class Link:
    source: str
    target: str
    role: str
    kind: str  # premise or dependency
    read: bool  # the target is in the corpus and can be counted

    @property
    def moves(self) -> bool:
        return self.read and self.role in MOVES and (self.kind == "premise" or self.role == "contradicts")


def gather(corpus: Corpus) -> list[Link]:
    def readable(target: str) -> bool:
        if "." not in target:
            return False  # a whole study can't be counted; it needs a claim or result id
        return target in corpus.results or target in corpus.claims

    links = []
    for cid, claim in corpus.claims.items():
        for entry in claim["rests_on"]:
            target = entry.get("result") or entry.get("claim") or entry.get("paper")
            if study_of(target) != study_of(cid):
                links.append(Link(cid, target, entry["role"], "premise", readable(target)))
    for dep in corpus.dependencies:
        if study_of(dep["to"]) != study_of(dep["from"]):
            links.append(Link(dep["from"], dep["to"], dep["role"], "dependency", readable(dep["to"])))
    return links


def describe_links(corpus: Corpus, links: list[Link], study: str | None = None) -> list[str]:
    def status(link: Link) -> str:
        if link.moves:
            return "counts"
        if not link.read and not corpus.known_study(study_of(link.target)):
            return "not in the corpus yet"
        if not link.read:
            return "points at a whole study; needs a claim or result"
        return "shown only"

    lines = []
    studies = [study] if study else sorted({study_of(link.source) for link in links})
    for name in studies:
        out = [link for link in links if study_of(link.source) == name]
        into = [link for link in links if study_of(link.target) == name]
        if not out and not into:
            continue
        lines.append(name)
        for link in out:
            lines.append(f"  {link.source:<20} {link.role:<11} {corpus.label(link.target)} [{link.target}]: {status(link)}")
        if study:
            for link in into:
                lines.append(f"  ← {link.source:<18} {link.role:<11} {link.target}: {status(link)}")
        lines.append("")
    if not study:
        counted = sum(1 for link in links if link.moves)
        lines.append(f"{len(links)} links between studies; {counted} count towards confidence now.")
    return lines


# --- before and after -------------------------------------------------------------------


@dataclass
class Change:
    id: str
    says: str
    before: float | None
    after: float | None
    why: list[str]


def _judge(corpus: Corpus, rules: dict) -> confidence.Judgement:
    return confidence.judge(corpus, rules, checks.run(corpus))


def enters(root: Path | str, study: str, rules_name: str = "v0") -> tuple[list[Change], list[Change], list[str]]:
    """Confidence with and without one study: (results that moved, claims that moved, line-up lines)."""
    after_corpus = load(root)
    if study not in after_corpus.studies:
        raise ValueError(f"{study} isn't in the corpus")
    before_corpus = load(root, leave_out={study})
    rules = load_rules(root, rules_name)
    before, after = _judge(before_corpus, rules), _judge(after_corpus, rules)

    results = []
    for rid, now in after.results.items():
        if study_of(rid) == study or rid not in before.results:
            continue
        was = before.results[rid]
        if abs(was.final - now.final) > 1e-9:
            why = [f"contradicted by {source} (starting confidence {base:.2f}): × (1 − {base:.2f})"
                   for source, base in now.contradicted_by if study_of(source) == study]
            results.append(Change(rid, after_corpus.results[rid]["label"], was.final, now.final, why))

    claims = []
    for cid, now in after.claims.items():
        if study_of(cid) == study:
            continue
        was = before.claims[cid]
        if was.confidence == now.confidence or (
                was.confidence is not None and now.confidence is not None and abs(was.confidence - now.confidence) < 1e-9):
            continue
        why = []
        old = {p.id: p.value for r in was.routes for p in r.premises}
        for route in now.routes:
            for p in route.premises:
                if study_of(p.id) == study and p.value is not None:
                    why.append(f"now reads {p.id} ({p.value:.2f}) through route '{route.name}'")
                elif p.id in old and old[p.id] is not None and p.value is not None and abs(old[p.id] - p.value) > 1e-9:
                    why.append(f"its premise {p.id} went from {old[p.id]:.2f} to {p.value:.2f}")
        for source, base in now.contradicted_by:
            if study_of(source) == study:
                why.append(f"contradicted by {source} (starting confidence {base:.2f})")
        claims.append(Change(cid, after_corpus.claims[cid]["says"], was.confidence, now.confidence, why))

    pooled = []
    for path in sorted((Path(root) / "questions").glob("*.yaml")) if (Path(root) / "questions").exists() else []:
        question = lineup.load_question(root, path.stem)
        b = lineup.line_up(before_corpus, question)
        a = lineup.line_up(after_corpus, question)
        if a.pool and (not b.pool or a.pool.k != b.pool.k):
            def text(found):
                if not found.pool:
                    return "nothing lined up"
                lo, hi = found.pool.interval
                return f"d = {found.pool.estimate:+.2f} [{lo:+.2f}, {hi:+.2f}] from {found.pool.k}"
            pooled.append(f"{question['id']}: {text(b)} → {text(a)}")
    return results, claims, pooled


def _n(value: float | None) -> str:
    return "unknown" if value is None else f"{value:.2f}"


def describe_enters(study: str, rules_name: str, results: list[Change], claims: list[Change], pooled: list[str]) -> list[str]:
    lines = [f"What changes when {study} enters the corpus (rules {rules_name})", ""]
    if not results and not claims and not pooled:
        lines.append("Nothing else changes: no other study's numbers depend on it yet.")
        return lines
    for title, changes in (("Results", results), ("Claims", claims)):
        if not changes:
            continue
        lines.append(title)
        for c in changes:
            delta = "" if c.before is None or c.after is None else f" ({c.after - c.before:+.2f})"
            lines.append(f"  {c.id}: {_n(c.before)} → {_n(c.after)}{delta}  {c.says}")
            for why in c.why:
                lines.append(f"      {why}")
        lines.append("")
    if pooled:
        lines.append("Line-ups")
        lines += [f"  {line}" for line in pooled]
    return lines
