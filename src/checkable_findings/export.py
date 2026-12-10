"""Export findings and conclusions as nanopublications, in JSON-LD.

A nanopublication is the smallest publishable unit of a scientific statement:
one assertion, with its provenance (where it came from) and publication info
(who made the record, when, under what licence) in separate named graphs. Each
finding and each conclusion becomes one, so they can be cited, shared and
merged one at a time. docs/standards.md lists the terms used.

Addresses use the reserved .invalid domain until the project has a real one:
they are stable names, not links that resolve.
"""

from __future__ import annotations

import json
from pathlib import Path

from .corpus import PREMISE_ROLES, Corpus, source_of

BASE = "https://checkable-findings.invalid/"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
CONTEXT = {
    "np": "http://www.nanopub.org/nschema#",
    "prov": "http://www.w3.org/ns/prov#",
    "dct": "http://purl.org/dc/terms/",
    "oa": "http://www.w3.org/ns/oa#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "cfx": BASE + "terms#",
    "item": BASE + "item/",
    "concept": BASE + "concept/",
}


def _source_iri(corpus: Corpus, source_id: str) -> str:
    layer0 = corpus.sources.get(source_id, {})
    if layer0.get("doi"):
        return "https://doi.org/" + layer0["doi"]
    return BASE + "source/" + source_id


def _ref(iri: str) -> dict:
    return {"@id": iri}


def _concept(corpus: Corpus, concept_id: str) -> dict:
    node = {"@id": "concept:" + concept_id}
    concept = corpus.concepts.get(concept_id)
    if concept:
        node["rdfs:label"] = concept["label"]
        if concept.get("wikidata"):
            node["skos:exactMatch"] = _ref("http://www.wikidata.org/entity/" + concept["wikidata"])
    return node


def _finding(corpus: Corpus, finding: dict) -> list[dict]:
    node: dict = {"@id": "item:" + finding["id"], "@type": "cfx:Finding", "rdfs:label": finding["label"]}
    for part, words in finding["estimand"].items():  # PICO
        entry: dict = {"cfx:asWritten": words["as_written"]}
        if words.get("concept"):
            entry["cfx:concept"] = _concept(corpus, words["concept"])
        node["cfx:" + part] = entry
    sample = corpus.samples[finding["sample"]]
    node["cfx:sampleSize"] = {"@value": sample["n"], "@type": "xsd:integer"}
    node["cfx:design"] = finding["design"]["kind"]
    node["cfx:preregistered"] = str(finding["design"]["preregistered"]).lower()
    est = finding.get("estimate")
    if est:
        estimate = {"cfx:measure": est["measure"], "cfx:valueAsPrinted": est["value"]}
        if "interval" in est:
            estimate["cfx:intervalAsPrinted"] = " to ".join(est["interval"])
        if "direction" in est:
            estimate["cfx:direction"] = est["direction"]
        node["cfx:estimate"] = estimate
    test = finding.get("test")
    if test and test.get("kind") != "none":
        node["cfx:test"] = {"cfx:kind": test["kind"], "cfx:pAsPrinted": test["p"],
                           **({"cfx:statisticAsPrinted": test["statistic"]} if "statistic" in test else {})}
    return [node]


def _conclusion(corpus: Corpus, conclusion: dict) -> list[dict]:
    node: dict = {"@id": "item:" + conclusion["id"], "@type": "cfx:Conclusion", "rdfs:label": conclusion["says"]}
    if conclusion.get("hedged"):
        node["cfx:hedged"] = True
    for part, concept_id in (conclusion.get("scope") or {}).items():
        node["cfx:scope" + part.capitalize()] = _concept(corpus, concept_id)
    premises = [p for p in corpus.premises(conclusion["id"]) if p.role in PREMISE_ROLES]
    for p in premises:
        target = "item:" + p.id if "." in p.id else _source_iri(corpus, p.id)
        node.setdefault("cfx:" + ("supportedBy" if p.role == "supports" else p.role), []).append(_ref(target))
    return [node]


def _provenance(corpus: Corpus, item: dict) -> list[dict]:
    source_id = source_of(item["id"])
    data = corpus.extracted[source_id]
    node: dict = {"@id": "sub:assertion", "prov:wasDerivedFrom": _ref(_source_iri(corpus, source_id)),
                  "prov:wasAttributedTo": data["extracted"]["by"]}
    receipt = item.get("receipt") or {}
    if "quote" in receipt:
        node["oa:hasTarget"] = {"@type": "oa:SpecificResource", "oa:hasSource": _ref(_source_iri(corpus, source_id)),
                                "oa:hasSelector": {"@type": "oa:TextQuoteSelector", "oa:exact": receipt["quote"]["exact"]}}
    if "run" in receipt:
        run = receipt["run"]
        node["prov:wasGeneratedBy"] = {
            "@type": "prov:Activity", "rdfs:label": run["command"],
            "prov:used": [{"@id": BASE + "source/" + d["source"], **({"cfx:sha256": d["sha256"]} if d.get("sha256") else {})}
                          for d in run["data"]]}
    node["cfx:checkedByPerson"] = bool(receipt.get("checked_by_person", data["extracted"]["checked_by_person"]))
    return [node]


def nanopub(corpus: Corpus, item: dict, kind: str) -> dict:
    """One finding or conclusion as a nanopublication: head, assertion, provenance and publication info."""
    this = BASE + "np/" + item["id"]
    data = corpus.extracted[source_of(item["id"])]
    assertion = _finding(corpus, item) if kind == "finding" else _conclusion(corpus, item)
    return {
        "@context": {**CONTEXT, "this": this, "sub": this + "#"},
        "@graph": [
            {"@id": "sub:Head", "@graph": [{
                "@id": "this:", "@type": "np:Nanopublication",
                "np:hasAssertion": _ref("sub:assertion"), "np:hasProvenance": _ref("sub:provenance"),
                "np:hasPublicationInfo": _ref("sub:pubinfo")}]},
            {"@id": "sub:assertion", "@graph": assertion},
            {"@id": "sub:provenance", "@graph": _provenance(corpus, item)},
            {"@id": "sub:pubinfo", "@graph": [{
                "@id": "this:", "dct:created": {"@value": data["extracted"]["date"], "@type": "xsd:date"},
                "prov:wasAttributedTo": data["extracted"]["by"], "dct:license": _ref(CC_BY)}]},
        ],
    }


def write_nanopubs(corpus: Corpus, folder: Path | str) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for kind, store in (("finding", corpus.findings), ("conclusion", corpus.conclusions)):
        for item in store.values():
            path = folder / f"{item['id']}.jsonld"
            path.write_text(json.dumps(nanopub(corpus, item, kind), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            written.append(path)
    return written
