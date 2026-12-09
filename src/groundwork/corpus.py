"""Load the four layers from plain files and check that they hang together."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schema"
RULES_DIR = SCHEMA_DIR.parent / "rules"


# Place schemes everyone can recognise (docs/datasets.md). Anything else needs a place_scheme_detail.
PLACE_SCHEMES = {
    "iso3", "us-state", "us-county-fips", "us-cbsa", "us-zip", "chicago-community-area", "uk-lad", "uk-region",
    "uk-police-force", "nhs-ods", "nhs-icb", "es-ine-province", "fr-department", "nl-municipality",
    "dk-municipality", "se-municipality", "fi-municipality", "station",
}
PLACE_SCHEME_YEARS = re.compile(r"^(uk-lad|nuts)-[0-9]{4}$")


def study_of(item_id: str) -> str:
    return item_id.split(".")[0]


@dataclass
class Corpus:
    root: Path
    sources: dict[str, dict] = field(default_factory=dict)
    studies: dict[str, dict] = field(default_factory=dict)
    samples: dict[str, dict] = field(default_factory=dict)
    results: dict[str, dict] = field(default_factory=dict)
    figures: dict[str, dict] = field(default_factory=dict)
    claims: dict[str, dict] = field(default_factory=dict)
    dependencies: list[dict] = field(default_factory=list)
    concepts: dict[str, dict] = field(default_factory=dict)
    mappings: list[dict] = field(default_factory=list)
    outcomes: list[dict] = field(default_factory=list)
    left_out: set[str] = field(default_factory=set)
    problems: list[str] = field(default_factory=list)

    def label(self, item_id: str) -> str:
        """A short human name for any id."""
        if item_id in self.results:
            return self.results[item_id]["label"]
        if item_id in self.claims:
            return self.claims[item_id]["says"]
        for paper in self.studies.values():
            ref = paper.get("references", {}).get(item_id)
            if ref:
                return short_cite(item_id, ref["cite"])
        return item_id

    def known_study(self, paper_id: str) -> bool:
        return paper_id in self.studies

    def kind(self, item_id: str) -> str:
        """paper or analysis, for the study an item belongs to."""
        return self.studies.get(study_of(item_id), {}).get("kind", "paper")

    def items(self):
        """Every extracted item: samples, results, figures, claims and dependencies."""
        for data in self.studies.values():
            for kind in ("samples", "results", "figures", "claims", "dependencies"):
                yield from data.get(kind, [])


def short_cite(paper_id: str, cite: str) -> str:
    """'Carter EC, McCullough ME. Publication bias...' -> 'Carter and McCullough (2014)'."""
    authors = cite.split(". ", 1)[0]
    names = [a.strip().split(" ")[0] for a in authors.split(",") if a.strip() and a.strip() != "et al"]
    if "et al" in authors or len(names) > 2:
        who = f"{names[0]} et al."
    elif len(names) == 2:
        who = f"{names[0]} and {names[1]}"
    else:
        who = names[0] if names else paper_id
    year = re.search(r"[0-9]{4}", paper_id)
    return f"{who} ({year.group()})" if year else who


class _Loader(yaml.SafeLoader):
    """Safe YAML, but dates stay as text so they validate as ISO strings."""


_Loader.yaml_implicit_resolvers = {
    key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
# YAML 1.2 reads 4e-08 as a number; PyYAML (YAML 1.1) needs a decimal point. Accept both.
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(r"^[-+]?[0-9]+[eE][-+]?[0-9]+$"),
    list("-+0123456789"),
)


def _read_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        data = yaml.load(handle, Loader=_Loader)  # a SafeLoader subclass, so safe
    return data or {}


def _validators() -> dict[str, Draft202012Validator]:
    resources = []
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((schema["$id"], Resource.from_contents(schema)))
    registry = Registry().with_resources(resources)
    out = {}
    for uri, resource in resources:
        name = uri.rsplit("/", 1)[-1].removesuffix(".schema.json")
        out[name] = Draft202012Validator(resource.contents, registry=registry)
    return out


def _validate(validator: Draft202012Validator, data: dict, where: str, problems: list[str]) -> bool:
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    for error in errors[:20]:
        path = "/".join(str(p) for p in error.absolute_path) or "(top)"
        problems.append(f"{where}: {path}: {error.message}")
    return not errors


def load(root: Path | str, as_of: int | None = None, leave_out: set[str] | frozenset = frozenset()) -> Corpus:
    """Read every layer under root. Studies after `as_of`, or named in `leave_out`, are skipped."""
    root = Path(root)
    corpus = Corpus(root=root)
    validators = _validators()

    for path in sorted((root / "sources").glob("*/source.yaml")):
        data = _read_yaml(path)
        where = str(path.relative_to(root))
        if _validate(validators["source"], data, where, corpus.problems):
            if path.parent.name != data["id"]:
                corpus.problems.append(f"{where}: folder name should be {data['id']}")
            scheme = data.get("place_scheme")
            if scheme and scheme not in PLACE_SCHEMES and not PLACE_SCHEME_YEARS.match(scheme) \
                    and not data.get("place_scheme_detail"):
                corpus.problems.append(f"{where}: place scheme {scheme} isn't in the registry "
                                       "(docs/datasets.md), so it needs a place_scheme_detail")
            corpus.sources[data["id"]] = data

    for path in sorted((root / "extracted").glob("*.yaml")):
        data = _read_yaml(path)
        where = str(path.relative_to(root))
        if not _validate(validators["study"], data, where, corpus.problems):
            continue
        study = data["study"]
        if path.stem != study:
            corpus.problems.append(f"{where}: file name should be {study}.yaml")
        if (as_of is not None and data["year"] > as_of) or study in leave_out:
            corpus.left_out.add(study)
            continue
        corpus.studies[study] = data
        for kind, store in (
            ("samples", corpus.samples),
            ("results", corpus.results),
            ("figures", corpus.figures),
            ("claims", corpus.claims),
        ):
            for item in data.get(kind, []):
                if study_of(item["id"]) != study:
                    corpus.problems.append(f"{where}: {item['id']} should start with {study}.")
                if item["id"] in store:
                    corpus.problems.append(f"{where}: {item['id']} appears twice")
                store[item["id"]] = item
        for dep in data.get("dependencies", []):
            corpus.dependencies.append(dep)

    vocab_dir = root / "vocab"
    for path in sorted(vocab_dir.glob("*.yaml")) if vocab_dir.exists() else []:
        data = _read_yaml(path)
        where = str(path.relative_to(root))
        if _validate(validators["vocab"], data, where, corpus.problems):
            for concept in data.get("concepts", []):
                if concept["id"] in corpus.concepts:
                    corpus.problems.append(
                        f"{where}: concept {concept['id']} is defined twice. Concepts from another tool's vocabulary "
                        "should carry its prefix (lf- for linkfinder) and be linked to ours in a mapping.")
                    continue
                corpus.concepts[concept["id"]] = concept
            corpus.mappings.extend(data.get("mappings", []))

    outcomes_dir = root / "outcomes"
    for path in sorted(outcomes_dir.glob("*.yaml")) if outcomes_dir.exists() else []:
        corpus.outcomes.extend(_read_yaml(path).get("outcomes", []))

    _check_links(corpus)
    return corpus


def rules_path(root: Path | str, name: str) -> Path:
    """A corpus can carry its own rules/; if it doesn't, the repository's are used."""
    path = Path(root) / "rules" / f"{name}.yaml"
    return path if path.exists() else RULES_DIR / f"{name}.yaml"


def load_rules(root: Path | str, name: str) -> dict:
    path = rules_path(root, name)
    data = _read_yaml(path)
    problems: list[str] = []
    if not _validate(_validators()["rules"], data, str(path), problems):
        raise ValueError("\n".join(problems))
    return data


def _check_links(corpus: Corpus) -> None:
    """Every id an item points at must exist, unless its paper is not in the corpus."""

    def exists(item_id: str, where: str) -> None:
        paper = study_of(item_id)
        if "." not in item_id:
            return
        if paper in corpus.left_out or paper not in corpus.studies:
            return
        if item_id not in {**corpus.results, **corpus.claims, **corpus.samples, **corpus.figures}:
            corpus.problems.append(f"{where}: points at {item_id}, which doesn't exist")

    for result in corpus.results.values():
        if result["sample"] not in corpus.samples:
            corpus.problems.append(f"{result['id']}: sample {result['sample']} doesn't exist")
        for part in result["estimand"].values():
            _concept_known(corpus, part.get("concept"), result["id"])
    for sample in corpus.samples.values():
        _concept_known(corpus, sample["population"].get("concept"), sample["id"])
    for claim in corpus.claims.values():
        for entry in claim["rests_on"]:
            target = entry.get("result") or entry.get("claim")
            if target:
                exists(target, claim["id"])
        for concept in claim.get("scope", {}).values():
            _concept_known(corpus, concept, claim["id"])
    for figure in corpus.figures.values():
        for row in figure["rows"]:
            if "compare_to" in row:
                exists(row["compare_to"]["result"], figure["id"])
    for dep in corpus.dependencies:
        exists(dep["from"], dep["id"])
        exists(dep["to"], dep["id"])
    for mapping in corpus.mappings:
        for concept in (mapping["subject"], mapping["object"]):
            _concept_known(corpus, concept, f"mapping {mapping['subject']} -> {mapping['object']}")
    for result in corpus.results.values():
        panel = result.get("panel")
        if not panel:
            continue
        control = panel.get("checks", {}).get("control", {}).get("series", [])
        for side in [panel["x"], panel["y"], *control]:
            _series_known(corpus, side["source"], side["series"], result["id"])
            _concept_known(corpus, side.get("concept"), result["id"])
    for item in corpus.items():
        for entry in item["receipt"].get("run", {}).get("data", []):
            _series_known(corpus, entry["source"], entry.get("series"), item["id"])


def _series_known(corpus: Corpus, source: str, series: str | None, where: str) -> None:
    data = corpus.sources.get(source)
    if not data or data["kind"] != "dataset":
        corpus.problems.append(f"{where}: dataset {source} isn't in sources/")
        return
    if series and series not in {s["name"] for s in data["series"]}:
        corpus.problems.append(f"{where}: {source} has no series called {series!r}")


def _concept_known(corpus: Corpus, concept: str | None, where: str) -> None:
    if concept and corpus.concepts and concept not in corpus.concepts:
        corpus.problems.append(f"{where}: concept {concept} isn't in vocab/")
