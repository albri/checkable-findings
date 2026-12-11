"""Links between sources: who builds on whom, and what changes when a source enters.

Every link reads as a sentence, <from> <role> <to>. Links that cross from one
source to another fall into three kinds:
- a premise: X supports C, or C assumes, extends or applies X, recorded in C's
  own source. It moves C's confidence once X is read.
- a contradiction: a finding that contradicts another finding or conclusion, or
  a replication whose verdict is that the original didn't hold. It lowers that
  one's confidence.
- the rest (retracts, corrects, raises_concern, mentions, replicates that held,
  and leaning links from things that aren't conclusions): shown, and a
  retraction sets the retracted findings near zero; the others never move a
  number.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import checks, confidence, lineup
from .corpus import PREMISE_ROLES, Corpus, load, load_rules, source_of


@dataclass
class Link:
    id: str
    source: str  # from
    target: str  # to
    role: str
    kind: str  # premise, contradiction, notice or other
    read: bool  # the item that has to be read is in the corpus

    @property
    def moves(self) -> bool:
        return self.read and self.kind in ("premise", "contradiction", "notice")


def _kind(link: dict, premises: set[str]) -> str:
    if link["role"] in PREMISE_ROLES:
        return "premise" if link["id"] in premises else "other"
    if link["role"] == "contradicts" or (link["role"] == "replicates" and link.get("verdict") == "did_not_hold"):
        return "contradiction"
    if link["role"] == "retracts":
        return "notice"
    return "other"


def gather(corpus: Corpus) -> list[Link]:
    def readable(item: str) -> bool:
        if "." not in item:
            return False  # a whole source can't be counted; it needs a conclusion or finding id
        return item in corpus.findings or item in corpus.conclusions

    premises = {p.link for cid in corpus.conclusions for p in corpus.premises(cid)}
    out = []
    for link in corpus.links:
        if source_of(link["to"]) == source_of(link["from"]):
            continue
        kind = _kind(link, premises)
        # A premise is read through the item it leans on; a contradiction and a notice act on their target.
        leaning = link["role"] in ("assumes", "extends", "applies")
        far = link["to"] if (kind == "premise" and leaning) or kind != "premise" else link["from"]
        read = readable(far) if kind != "notice" else (far in corpus.findings or corpus.known_source(far))
        out.append(Link(link["id"], link["from"], link["to"], link["role"], kind, read))
    return out


def describe_links(corpus: Corpus, links: list[Link], source: str | None = None) -> list[str]:
    def status(link: Link) -> str:
        if link.moves:
            return "counts"
        far = link.target if link.kind != "premise" or link.role != "supports" else link.source
        if not link.read and not corpus.known_source(source_of(far)):
            return "not in the corpus yet"
        if not link.read and link.kind in ("premise", "contradiction"):
            return "points at a whole source; needs a conclusion or finding"
        return "shown only"

    lines = []
    owner = {link["id"]: source_of(link["id"]) for link in corpus.links}
    names = [source] if source else sorted({owner[link.id] for link in links})
    for name in names:
        out = [link for link in links if owner[link.id] == name]
        into = [link for link in links if owner[link.id] != name and name in (source_of(link.source), source_of(link.target))]
        if not out and not into:
            continue
        lines.append(name)
        for link in out:
            lines.append(f"  {link.source:<20} {link.role:<11} {corpus.label(link.target)} [{link.target}]: {status(link)}")
        if source:
            for link in into:
                lines.append(f"  ← {link.source:<18} {link.role:<11} {link.target}: {status(link)}")
        lines.append("")
    if not source:
        counted = sum(1 for link in links if link.moves)
        lines.append(f"{len(links)} links between sources; {counted} count towards confidence now.")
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


def _counts_at(judgement, other: str, value: float) -> str:
    if other in judgement.contradictors_started_at:
        return f"confidence {value:.2f} after its own contradiction"
    return f"starting confidence {value:.2f}"


def _contradictors_moved(was, now, source: str) -> list[str]:
    """Contradictors from other sources that count for a different amount now: a rebuttal of a contradicting
    finding reaches what that finding contradicts."""
    old = dict(was.contradicted_by)
    return [f"{other}, which contradicts it, went from {old[other]:.2f} to {value:.2f}"
            for other, value in now.contradicted_by
            if source_of(other) != source and other in old and abs(old[other] - value) > 1e-9]


def enters(root: Path | str, source: str, rules: Path | str | None = None) -> tuple[list[Change], list[Change], list[str]]:
    """Confidence with and without one source: (findings that moved, conclusions that moved, line-up lines)."""
    after_corpus = load(root)
    if source not in after_corpus.extracted:
        raise ValueError(f"{source} isn't in the corpus")
    before_corpus = load(root, leave_out={source})
    rules = load_rules(root, rules)
    before, after = _judge(before_corpus, rules), _judge(after_corpus, rules)

    findings = []
    for fid, now in after.findings.items():
        if source_of(fid) == source or fid not in before.findings:
            continue
        was = before.findings[fid]
        if abs(was.final - now.final) > 1e-9:
            why = [f"contradicted by {other} ({_counts_at(now, other, base)}): × (1 − {base:.2f})"
                   for other, base in now.contradicted_by if source_of(other) == source]
            why += _contradictors_moved(was, now, source)
            # A notice in the entering source can retract the finding or its whole source.
            why += [step.reason for step in now.steps
                    if step.grade == "retraction" and step.reason not in {s.reason for s in was.steps}]
            findings.append(Change(fid, after_corpus.findings[fid]["label"], was.final, now.final, why))

    conclusions = []
    for cid, now in after.conclusions.items():
        if source_of(cid) == source:
            continue
        was = before.conclusions[cid]
        if was.confidence == now.confidence or (
                was.confidence is not None and now.confidence is not None and abs(was.confidence - now.confidence) < 1e-9):
            continue
        why = []
        old = {p.id: p.value for r in was.routes for p in r.premises}
        for route in now.routes:
            for p in route.premises:
                if source_of(p.id) == source and p.value is not None:
                    why.append(f"now reads {p.id} ({p.value:.2f}) through route '{route.name}'")
                elif p.id in old and old[p.id] is not None and p.value is not None and abs(old[p.id] - p.value) > 1e-9:
                    why.append(f"its premise {p.id} went from {old[p.id]:.2f} to {p.value:.2f}")
        for other, base in now.contradicted_by:
            if source_of(other) == source:
                why.append(f"contradicted by {other} ({_counts_at(now, other, base)})")
        why += _contradictors_moved(was, now, source)
        q, old_q = now.question, was.question
        if q is not None and q.certainty is not None and (
                old_q is None or old_q.certainty is None or (q.k, q.shows, q.certainty) != (old_q.k, old_q.shows, old_q.certainty)):
            earlier = "nothing lined up" if old_q is None or old_q.certainty is None else (
                f"{old_q.k} findings, {old_q.shows.replace('_', ' ')}, certainty {old_q.certainty:.2f}")
            way = "for" if q.shows == now.stance else "against"
            why.append(f"the findings that answer {q.id} ({way} it): {earlier} → {q.k} findings, "
                       f"{q.shows.replace('_', ' ')}, certainty {q.certainty:.2f}")
        conclusions.append(Change(cid, after_corpus.conclusions[cid]["says"], was.confidence, now.confidence, why))

    def text(found):
        if not found.pool:
            return "nothing lined up"
        lo, hi = found.pool.interval
        return f"d = {found.pool.estimate:+.2f} [{lo:+.2f}, {hi:+.2f}] from {found.pool.k}"

    pooled = []
    for path in sorted((Path(root) / "questions").glob("*.yaml")) if (Path(root) / "questions").exists() else []:
        question = lineup.load_question(root, path.stem)
        for only, label in ((False, ""), (True, " (preregistered only)")):
            b = lineup.line_up(before_corpus, question, preregistered_only=only)
            a = lineup.line_up(after_corpus, question, preregistered_only=only)
            if a.pool and (not b.pool or a.pool.k != b.pool.k):
                pooled.append(f"{question['id']}{label}: {text(b)} → {text(a)}")
    return findings, conclusions, pooled


def readers(corpus: Corpus, source: str) -> list[str]:
    """Items in other sources whose numbers read this one: conclusions resting on it, and findings or
    conclusions it contradicts. Some of them may not move when it enters (see describe_enters)."""
    out = set()
    for link in gather(corpus):
        if not link.moves:
            continue
        if link.kind == "premise":
            leaning = link.role in ("assumes", "extends", "applies")
            far, near = (link.target, link.source) if leaning else (link.source, link.target)
        else:
            far, near = link.source, link.target
        if source_of(far) == source and source_of(near) != source:
            out.add(near)
    return sorted(out)


def _n(value: float | None) -> str:
    return "unknown" if value is None else f"{value:.2f}"


def describe_enters(source: str, rules_label: str, findings: list[Change], conclusions: list[Change],
                    pooled: list[str], read_by: list[str] = ()) -> list[str]:
    lines = [f"What changes when {source} enters the corpus, under {rules_label}", ""]
    moved = {c.id for c in findings + conclusions}
    # A reader can be a whole source (a notice retracts a paper): it moved if anything in it did.
    moved |= {source_of(item) for item in moved}
    unmoved = [item for item in read_by if item not in moved]
    if not findings and not conclusions and not pooled:
        if not unmoved:
            lines.append("Nothing else changes: no other source's numbers depend on it yet.")
            return lines
        lines.append("Nothing else changes.")
    if unmoved:
        lines.append(f"Read by {', '.join(unmoved)}, but {'that number doesn' if len(unmoved) == 1 else 'those numbers don'}'t "
                     "move: something at least as strong already holds it up (`checkable why` shows the chain).")
        lines.append("")
    for title, changes in (("Findings", findings), ("Conclusions", conclusions)):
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
    while lines[-1] == "":
        lines.pop()
    return lines
