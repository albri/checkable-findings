"""Load the four layers from plain files and check that they hang together.

Four objects: sources (layer 0), and from each source its findings,
conclusions and links (layer 1). Shared words are in vocab/ (layer 2) and
trust rules in rules/ (layer 3).
"""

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

# Sources that are quoted. An analysis has run receipts instead, and a dataset is only read.
TEXT_KINDS = {"paper", "preprint", "registration", "replication_report", "systematic_review", "notice",
              "regulator_review", "comment", "reference_work", "news", "policy_document"}

# A conclusion rests on what supports it (X supports C) and on what it assumes, extends or applies (C assumes X).
SUPPORT_ROLES = {"supports"}
LEANING_ROLES = {"assumes", "extends", "applies"}
PREMISE_ROLES = SUPPORT_ROLES | LEANING_ROLES

# Place schemes everyone can recognise (docs/datasets.md). Anything else needs a place_scheme_detail.
PLACE_SCHEMES = {
    "iso3", "us-state", "us-county-fips", "us-cbsa", "us-zip", "chicago-community-area", "uk-lad", "uk-region",
    "uk-police-force", "nhs-ods", "nhs-icb", "es-ine-province", "fr-department", "nl-municipality",
    "dk-municipality", "se-municipality", "fi-municipality", "station",
}
PLACE_SCHEME_YEARS = re.compile(r"^(uk-lad|nuts)-[0-9]{4}$")


def source_of(item_id: str) -> str:
    return item_id.split(".")[0]


@dataclass
class Premise:
    """One thing a conclusion rests on, read from a link."""

    kind: str  # finding, conclusion, source (a whole source not yet split into items), or unread
    id: str
    role: str
    route: str
    link: str


@dataclass
class Chart:
    """One figure in one source: how it was drawn and read, and every finding's bars on it."""

    source: str
    figure: int
    chart: dict
    rows: list[tuple[str, dict]]  # (finding id, row)


@dataclass
class Corpus:
    root: Path
    sources: dict[str, dict] = field(default_factory=dict)  # layer 0: sources/<id>/source.yaml
    extracted: dict[str, dict] = field(default_factory=dict)  # layer 1: extracted/<id>.yaml, by source id
    samples: dict[str, dict] = field(default_factory=dict)
    findings: dict[str, dict] = field(default_factory=dict)
    conclusions: dict[str, dict] = field(default_factory=dict)
    links: list[dict] = field(default_factory=list)
    concepts: dict[str, dict] = field(default_factory=dict)
    mappings: list[dict] = field(default_factory=list)
    left_out: set[str] = field(default_factory=set)
    problems: list[str] = field(default_factory=list)

    def label(self, item_id: str) -> str:
        """A short human name for any id."""
        if item_id in self.findings:
            return self.findings[item_id]["label"]
        if item_id in self.conclusions:
            return self.conclusions[item_id]["says"]
        for data in self.extracted.values():
            ref = data.get("references", {}).get(item_id)
            if ref:
                return short_cite(item_id, ref["cite"])
        return item_id

    def known_source(self, source_id: str) -> bool:
        return source_id in self.extracted

    def kind(self, item_id: str) -> str:
        """The kind of source an item belongs to (paper, analysis, systematic_review...)."""
        return self.extracted.get(source_of(item_id), {}).get("kind", "paper")

    def quoted(self, source_id: str) -> bool:
        """Whether a source's items quote its text (rather than cite a run)."""
        return self.extracted.get(source_id, {}).get("kind") in TEXT_KINDS

    def items(self):
        """Every extracted item: samples, findings, conclusions and links."""
        for data in self.extracted.values():
            for kind in ("samples", "findings", "conclusions", "links"):
                yield from data.get(kind) or []

    def premises(self, conclusion_id: str) -> list[Premise]:
        """What a conclusion rests on, in the order its source lists the links. Only links recorded in the
        conclusion's own source count: its authors chose what it rests on."""
        own = self.extracted.get(source_of(conclusion_id), {}).get("links") or []
        out = []
        for link in own:
            if link["role"] in SUPPORT_ROLES and link["to"] == conclusion_id:
                other = link["from"]
            elif link["role"] in LEANING_ROLES and link["from"] == conclusion_id:
                other = link["to"]
            else:
                continue
            if other in self.findings:
                kind = "finding"
            elif other in self.conclusions:
                kind = "conclusion"
            elif "." not in other:
                kind = "source"
            else:
                kind = "unread"
            out.append(Premise(kind, other, link["role"], link.get("route", "main"), link["id"]))
        return out

    def people(self, sample_id: str) -> frozenset[str]:
        """The samples whose people this one is made of: what it combines, or what it is part of, else itself.
        Two samples overlap when these share anything."""
        seen: set[str] = set()

        def walk(sid: str) -> set[str]:
            if sid in seen or sid not in self.samples:
                return {sid}
            seen.add(sid)
            sample = self.samples[sid]
            if sample.get("part_of"):
                return walk(sample["part_of"])
            if sample.get("combines"):
                return set().union(*(walk(other) for other in sample["combines"]))
            return {sid}

        return frozenset(walk(sample_id))

    def charts(self) -> list[Chart]:
        """Figures, gathered from the findings that carry their bars."""
        out: dict[tuple[str, int], Chart] = {}
        for fid, finding in self.findings.items():
            for entry in finding["where"]:
                if entry["form"] != "figure" or "chart" not in entry:
                    continue
                key = (source_of(fid), entry["figure"])
                chart = out.setdefault(key, Chart(key[0], key[1], entry["chart"], []))
                chart.rows += [(fid, row) for row in entry.get("rows", [])]
        return list(out.values())


_INITIALS = re.compile(r"^(?:[A-Z]\.?-?){1,4}$")


def _surnames(authors: str) -> list[str]:
    """Surnames from an author list in any of the usual styles: 'Carter EC, McCullough ME',
    'Boat R., Taylor I. M.' or 'Stanley, T. D., and Doucouliagos, H.'."""
    names = []
    for piece in authors.split(","):
        piece = re.sub(r"^(?:and|&)\s+", "", piece.strip())
        words = piece.split()
        while len(words) > 1 and _INITIALS.match(words[-1]):
            words.pop()  # trailing initials: 'Taylor I. M.' -> 'Taylor'
        if not words or piece.rstrip(".") == "et al" or _INITIALS.match(words[0]):
            continue  # empty, 'et al', or the initials half of 'Stanley, T. D.'
        names.append(" ".join(words))
    return names


def short_cite(source_id: str, cite: str) -> str:
    """'Carter EC, McCullough ME. Publication bias...' -> 'Carter and McCullough (2014)'."""
    year_in_brackets = re.search(r"\((?:19|20)[0-9]{2}[a-z]?\)", cite)
    authors = cite[:year_in_brackets.start()] if year_in_brackets else cite.split(". ", 1)[0]
    names = _surnames(authors)
    if "et al" in authors or len(names) > 2:
        who = f"{names[0]} et al."
    elif len(names) == 2:
        who = f"{names[0]} and {names[1]}"
    else:
        who = names[0] if names else source_id
    year = re.search(r"[0-9]{4}", source_id)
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


def _old_shape(data: dict) -> bool:
    return "study" in data and "source" not in data


def load(root: Path | str, as_of: int | None = None, leave_out: set[str] | frozenset = frozenset()) -> Corpus:
    """Read every layer under root. Sources after `as_of`, or named in `leave_out`, are skipped."""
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
        if _old_shape(data):
            corpus.problems.append(f"{where}: written in the first shape (results and claims); "
                                   "run `checkable upgrade` to move it to findings, conclusions and links")
            continue
        if not _validate(validators["extraction"], data, where, corpus.problems):
            continue
        sid = data["source"]
        if path.stem != sid:
            corpus.problems.append(f"{where}: file name should be {sid}.yaml")
        layer0 = corpus.sources.get(sid)
        if layer0 and layer0["kind"] != data["kind"]:
            corpus.problems.append(f"{where}: kind is {data['kind']}, but sources/{sid}/source.yaml says {layer0['kind']}")
        if (as_of is not None and data["year"] > as_of) or sid in leave_out:
            corpus.left_out.add(sid)
            continue
        corpus.extracted[sid] = data
        for kind, store in (("samples", corpus.samples), ("findings", corpus.findings),
                            ("conclusions", corpus.conclusions)):
            for item in data.get(kind) or []:
                if source_of(item["id"]) != sid:
                    corpus.problems.append(f"{where}: {item['id']} should start with {sid}.")
                if item["id"] in store:
                    corpus.problems.append(f"{where}: {item['id']} appears twice")
                store[item["id"]] = item
        for link in data.get("links") or []:
            if source_of(link["id"]) != sid:
                corpus.problems.append(f"{where}: {link['id']} should start with {sid}.")
            corpus.links.append(link)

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

    _check_links(corpus)
    return corpus


RULEBOOK = "rules.yaml"


def rules_path(root: Path | str, rules: Path | str | None = None) -> Path:
    """The rulebook: the corpus's own rules/rules.yaml if it carries one, otherwise the repository's.
    `rules` names another rule file instead, for someone trying rules of their own."""
    if rules is not None:
        path = Path(rules)
        if not path.is_file():
            raise FileNotFoundError(f"no rule file at {path}")
        return path
    path = Path(root) / "rules" / RULEBOOK
    return path if path.exists() else RULES_DIR / RULEBOOK


def is_rulebook(root: Path | str, rules: Path | str | None) -> bool:
    """Whether `rules` is the rulebook this corpus uses by default."""
    return rules is None or Path(rules).resolve() == rules_path(root).resolve()


def load_rules(root: Path | str, rules: Path | str | None = None) -> dict:
    path = rules_path(root, rules)
    try:
        data = _read_yaml(path)
    except yaml.YAMLError as error:
        raise ValueError(f"{path} isn't readable YAML: {error}") from error
    problems: list[str] = []
    if not _validate(_validators()["rules"], data, str(path), problems):
        raise ValueError("\n".join(problems))
    return data


# Test designs where each group is different people, so the groups can't add up to more than the sample.
_BETWEEN = {"independent", "mixed_interaction", "mixed_interaction_contrast"}


def _check_group_sizes(corpus: Corpus, finding: dict) -> None:
    sample = corpus.samples.get(finding["sample"])
    groups = finding.get("groups") or {}
    if not sample or not groups:
        return
    sizes = [g["n"] for g in groups.values()]
    between = ((finding.get("test") or {}).get("design") or {}).get("kind") in _BETWEEN
    if max(sizes) > sample["n"] or (between and sum(sizes) > sample["n"]):
        corpus.problems.append(
            f"{finding['id']}: its groups have {sum(sizes) if between else max(sizes)} people, more than its sample "
            f"{finding['sample']} ({sample['n']}). If it pools samples, give it a sample that `combines` them.")


def _check_links(corpus: Corpus) -> None:
    """Every id an item points at must exist, unless its source is not in the corpus."""

    def exists(item_id: str, where: str) -> None:
        if "." not in item_id:
            return
        source = source_of(item_id)
        if source in corpus.left_out or source not in corpus.extracted:
            return
        if item_id not in {**corpus.findings, **corpus.conclusions, **corpus.samples}:
            corpus.problems.append(f"{where}: points at {item_id}, which doesn't exist")

    for finding in corpus.findings.values():
        fid = finding["id"]
        if finding["sample"] not in corpus.samples:
            corpus.problems.append(f"{fid}: sample {finding['sample']} doesn't exist")
        for part in finding["estimand"].values():
            _concept_known(corpus, part.get("concept"), fid)
        groups = finding.get("groups") or {}
        for entry in finding["where"]:
            for row in entry.get("rows", []):
                if "group" in row and row["group"] not in groups:
                    corpus.problems.append(f"{fid}: a bar in figure {entry['figure']} shows group {row['group']}, "
                                           "which the finding doesn't have")
        _check_group_sizes(corpus, finding)
    for sample in corpus.samples.values():
        _concept_known(corpus, sample["population"].get("concept"), sample["id"])
        for other in sample.get("combines", []) + ([sample["part_of"]] if sample.get("part_of") else []):
            if other not in corpus.samples or source_of(other) != source_of(sample["id"]):
                corpus.problems.append(f"{sample['id']}: {other} isn't a sample of the same source")
        parts = sample.get("combines", [])
        if parts and all(p in corpus.samples for p in parts):
            total = sum(corpus.samples[p]["n"] for p in parts)
            if total < sample["n"]:
                corpus.problems.append(f"{sample['id']}: it combines {', '.join(parts)}, {total} people in all, "
                                       f"but has n = {sample['n']}")
    for conclusion in corpus.conclusions.values():
        for concept in conclusion.get("scope", {}).values():
            _concept_known(corpus, concept, conclusion["id"])
        answers = conclusion.get("answers")
        if answers and not (corpus.root / "questions" / f"{answers['question']}.yaml").exists():
            corpus.problems.append(f"{conclusion['id']}: answers question {answers['question']}, "
                                   "which isn't in questions/")
    for link in corpus.links:
        exists(link["from"], link["id"])
        exists(link["to"], link["id"])
        if link["role"] in SUPPORT_ROLES and link["to"] not in corpus.conclusions and "." in link["to"] \
                and source_of(link["to"]) in corpus.extracted:
            corpus.problems.append(f"{link['id']}: only a conclusion can be supported; {link['to']} isn't one")
    for mapping in corpus.mappings:
        for concept in (mapping["subject"], mapping["object"]):
            _concept_known(corpus, concept, f"mapping {mapping['subject']} -> {mapping['object']}")
    for finding in corpus.findings.values():
        panel = finding.get("panel")
        if not panel:
            continue
        control = panel.get("checks", {}).get("control", {}).get("series", [])
        for side in [panel["x"], panel["y"], *control]:
            _series_known(corpus, side["source"], side["series"], finding["id"])
            _concept_known(corpus, side.get("concept"), finding["id"])
    for item in corpus.items():
        for entry in (item.get("receipt") or {}).get("run", {}).get("data", []):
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
