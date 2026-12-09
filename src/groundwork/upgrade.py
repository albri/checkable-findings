"""Upgrade records from the first shape to the four-object shape, in place.

The first shape had results, figures, claims (each with a rests_on list) and
dependencies. The four-object shape has findings, conclusions and links:

- `study:` becomes `source:`; `results` become `findings`, with ids r1 -> f1.
- A finding's `design` and `preregistered` become one `design` block (with
  `analyses_tried` from a link's pairs_tried, when there is one).
- `where` becomes a list of places, each with the form the evidence came in
  (text, table, figure, data or supplement).
- Figures stop being items. Each bar's row moves onto the finding it shows,
  under a `where` entry of form figure, with the chart's encoding, how it was
  measured and its caption receipt (shared, through a YAML anchor, when one
  figure shows several findings).
- `claims` become `conclusions`. Each rests_on entry, and each dependency,
  becomes a link (ids l1, l2, ...): `X supports C`, or `C assumes X`.
- In vocabularies, same_as, narrower_than and broader_than become SKOS's
  exactMatch, broadMatch and narrowMatch.

Comments and layout survive (round-trip YAML). Files already in the new shape
are left alone, so it can be run more than once.
"""

from __future__ import annotations

import io
import re
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq

OLD_RESULT = re.compile(r"^([a-z][a-z0-9]*(?:-[a-z0-9]+)*)\.r([0-9]+)$")
RELATIONS = {"same_as": "exactMatch", "narrower_than": "broadMatch", "broader_than": "narrowMatch"}


def new_id(value):
    """lurquin2016.r1 -> lurquin2016.f1; anything else unchanged."""
    if isinstance(value, str):
        match = OLD_RESULT.match(value)
        if match:
            return f"{match.group(1)}.f{match.group(2)}"
    return value


def round_trip_yaml(text: str) -> YAML:
    y = YAML()
    y.preserve_quotes = True
    y.width = 4096
    # Keep the file's own list style: "key:\n- item" (written by tools) or "key:\n  - item" (written by hand).
    if re.search(r"^- ", text, re.MULTILINE):
        y.indent(mapping=2, sequence=2, offset=0)
    else:
        y.indent(mapping=2, sequence=4, offset=2)
    return y


def _flow(**items) -> CommentedMap:
    out = CommentedMap(items)
    out.fa.set_flow_style()
    return out


def _rename(cm: CommentedMap, old: str, new: str) -> None:
    """Rename a key in place, keeping its position and comments."""
    if old not in cm:
        return
    pos = list(cm.keys()).index(old)
    value = cm.pop(old)
    cm.insert(pos, new, value)
    if old in cm.ca.items:
        cm.ca.items[new] = cm.ca.items.pop(old)


def _replace(cm: CommentedMap, key: str, value, after: str | None = None) -> None:
    """Set key at its current position, or after another key, or at the end."""
    if key in cm:
        cm[key] = value
        return
    keys = list(cm.keys())
    pos = keys.index(after) + 1 if after in keys else len(keys)
    cm.insert(pos, key, value)


def _drop(cm: CommentedMap, key: str, comments_to: str | None = None) -> None:
    if key not in cm:
        return
    del cm[key]
    comment = cm.ca.items.pop(key, None)
    if comment and comments_to and comments_to not in cm.ca.items:
        cm.ca.items[comments_to] = comment


def _rename_ids(node):
    """Apply new_id to every string in a tree (references to results from anywhere)."""
    if isinstance(node, dict):
        for key in list(node.keys()):
            value = node[key]
            if isinstance(value, str):
                node[key] = type(value)(new_id(value)) if new_id(value) != value else value
            else:
                _rename_ids(value)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            if isinstance(value, str):
                if new_id(value) != value:
                    node[i] = new_id(value)
            else:
                _rename_ids(value)


def _where(old, form_default: str) -> CommentedSeq:
    old = old or {}
    entries = []
    section, table, figure = old.get("section"), old.get("table"), old.get("figure")
    extra = {"section": section} if section is not None else {}
    if table is not None:
        entries.append(_flow(form="table", table=table, **extra))
    elif section is not None or figure is None:
        entries.append(_flow(form=form_default, **extra))
    if figure is not None:
        entries.append(_flow(form="figure", figure=figure))
    seq = CommentedSeq(entries)
    seq.fa.set_flow_style()
    return seq


def upgrade_extraction(data: CommentedMap) -> bool:
    """Upgrade one extraction file's data in place. False when it is already in the new shape."""
    if "source" in data or "study" not in data:
        return False
    _rename(data, "study", "source")
    sid = data["source"]
    text_form = "data" if data.get("kind") == "analysis" else "text"

    # Figures: one shared chart per figure, and each finding's own rows.
    charts: dict[int, tuple[CommentedMap, dict[str, list]]] = {}
    for fig in data.get("figures") or []:
        chart = CommentedMap()
        chart["encoding"] = fig["encoding"]
        chart["measured"] = fig["measured"]
        chart["receipt"] = fig["receipt"]
        chart.yaml_set_anchor(f"{sid}-figure-{fig['figure']}", always_dump=True)
        rows: dict[str, list] = {}
        for row in fig["rows"]:
            ref = row.get("compare_to")
            if not ref:
                raise ValueError(f"{fig['id']}: a bar not tied to a result can't be placed on a finding; "
                                 "add compare_to first")
            new_row = _flow(x=row["x"])
            if "series" in row:
                new_row["series"] = row["series"]
            new_row["group"] = ref["group"]
            new_row["mean"] = row["mean"]
            if "error_half" in row:
                new_row["error_half"] = row["error_half"]
            rows.setdefault(new_id(ref["result"]), []).append(new_row)
        charts[fig["figure"]] = (chart, rows)

    for result in data.get("results") or []:
        result["id"] = new_id(result["id"])
        design = _flow(kind=result["design"], preregistered=result["preregistered"])
        tried = (((result.get("panel") or {}).get("checks") or {}).get("fdr") or {}).get("pairs_tried")
        if tried:
            design["analyses_tried"] = tried
        result["design"] = design
        _drop(result, "preregistered", comments_to="design")
        where = _where(result.get("where"), text_form)
        for number, (chart, rows) in charts.items():
            if result["id"] not in rows:
                continue
            entry = next((e for e in where if e.get("form") == "figure" and e.get("figure") == number), None)
            if entry is None:
                entry = _flow(form="figure", figure=number)
                where.append(entry)
            block = CommentedMap(entry)
            block["chart"] = chart
            seq = CommentedSeq(rows[result["id"]])
            block["rows"] = seq
            where[where.index(entry)] = block
            where.fa.set_block_style()
        _replace(result, "where", where, after="design")
    _rename(data, "results", "findings")

    links = CommentedSeq()
    number = 0
    for claim in data.get("claims") or []:
        for entry in claim.get("rests_on") or []:
            number += 1
            target = new_id(entry.get("result") or entry.get("claim") or entry.get("paper"))
            link = CommentedMap()
            link["id"] = f"{sid}.l{number}"
            if entry["role"] == "supports":
                link["from"], link["to"] = target, claim["id"]
            else:
                link["from"], link["to"] = claim["id"], target
            link["role"] = entry["role"]
            if entry.get("route"):
                link["route"] = entry["route"]
            if entry.get("quote"):
                link["receipt"] = _flow(quote=_flow(exact=entry["quote"]))
            link.fa.set_flow_style()
            links.append(link)
        _drop(claim, "rests_on")
        if "where" in claim:
            claim["where"] = _where(claim["where"], "text")
    _rename(data, "claims", "conclusions")
    for dep in data.get("dependencies") or []:
        number += 1
        dep["id"] = f"{sid}.l{number}"
        dep["from"], dep["to"] = new_id(dep["from"]), new_id(dep["to"])
        links.append(dep)
    if links:
        after = "conclusions" if "conclusions" in data else "findings"
        if "dependencies" in data:
            _rename(data, "dependencies", "links")
            data["links"] = links
        else:
            _replace(data, "links", links, after=after)
    _drop(data, "figures")
    _drop(data, "dependencies")
    _rename_ids(data)
    return True


def upgrade_vocab(data: CommentedMap) -> bool:
    changed = False
    for mapping in data.get("mappings") or []:
        if mapping["relation"] in RELATIONS:
            mapping["relation"] = RELATIONS[mapping["relation"]]
            changed = True
        receipt = mapping.get("receipt") or {}
        if new_id(receipt.get("source")) != receipt.get("source"):
            receipt["source"] = new_id(receipt["source"])
            changed = True
    return changed


def upgrade_file(path: Path, kind: str, write: bool = True) -> bool:
    text = path.read_text(encoding="utf-8")
    y = round_trip_yaml(text)
    data = y.load(text)
    if data is None:
        return False
    changed = upgrade_extraction(data) if kind == "extraction" else upgrade_vocab(data)
    if changed and write:
        buffer = io.StringIO()
        y.dump(data, buffer)
        # A one-key map in a flow list is written "[form: text]"; braces read more plainly.
        text = re.sub(r"\[form: ([a-z]+)\]", r"[{form: \1}]", buffer.getvalue())
        path.write_text(text, encoding="utf-8")
    return changed


def upgrade(root: Path | str, write: bool = True) -> list[str]:
    """Upgrade every extraction and vocabulary file under root. Returns the files changed."""
    root = Path(root)
    changed = []
    for folder, kind in (("extracted", "extraction"), ("vocab", "vocab")):
        for path in sorted((root / folder).glob("*.yaml")) if (root / folder).exists() else []:
            if upgrade_file(path, kind, write):
                changed.append(str(path.relative_to(root)))
    return changed
