"""How two concepts relate, following the mappings in vocab/."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from .corpus import Corpus


@dataclass(frozen=True)
class Relation:
    kind: str  # same, narrower, broader, unrelated
    confidence: float  # the weakest mapping on the path (1.0 for same concept)
    path: tuple[str, ...]


class Vocab:
    def __init__(self, corpus: Corpus):
        self.labels = {cid: c["label"] for cid, c in corpus.concepts.items()}
        self.same: dict[str, list[tuple[str, float]]] = {}
        self.up: dict[str, list[tuple[str, float]]] = {}  # concept -> broader concepts
        for m in corpus.mappings:
            s, o, c = m["subject"], m["object"], m["confidence"]
            # SKOS: "s broadMatch o" means o is the broader idea; "s narrowMatch o" means o is the narrower one.
            if m["relation"] in ("exactMatch", "closeMatch"):
                self.same.setdefault(s, []).append((o, c))
                self.same.setdefault(o, []).append((s, c))
            elif m["relation"] == "broadMatch":
                self.up.setdefault(s, []).append((o, c))
            else:
                self.up.setdefault(o, []).append((s, c))

    def label(self, concept: str) -> str:
        return self.labels.get(concept, concept)

    def _walk(self, start: str, goal: str, upward: bool) -> tuple[float, tuple[str, ...]] | None:
        """Breadth-first search through matches and (if upward) links to broader concepts."""
        queue = deque([(start, 1.0, (start,))])
        seen = {start}
        while queue:
            node, conf, path = queue.popleft()
            if node == goal:
                return conf, path
            steps = list(self.same.get(node, []))
            if upward:
                steps += self.up.get(node, [])
            for nxt, c in steps:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, min(conf, c), path + (nxt,)))
        return None

    def relate(self, a: str, b: str) -> Relation:
        """How concept a relates to concept b."""
        if a == b:
            return Relation("same", 1.0, (a,))
        found = self._walk(a, b, upward=False)
        if found:
            return Relation("same", *found)
        found = self._walk(a, b, upward=True)
        if found:
            return Relation("narrower", *found)
        found = self._walk(b, a, upward=True)
        if found:
            return Relation("broader", *found)
        return Relation("unrelated", 0.0, ())
