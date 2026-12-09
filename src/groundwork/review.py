"""A person checks what was extracted, one card at a time.

Each card is one item (a sample, finding, conclusion, or a link with its own
quote) with the words it was taken from and what the checker found. A
conclusion's card also lists what it rests on, so the links without a quote of
their own are confirmed with it. The person confirms the card, corrects it, or
skips it. Confirming or correcting sets the item's `receipt.checked_by_person`;
once every card in a source is checked, so is the source. Every decision is
also logged in reviews/<source>.yaml, with who made it, when, and what changed,
so a later extraction can be compared with it.

The extraction file is edited in place with a round-trip YAML writer, so its
comments and layout survive.
"""

from __future__ import annotations

import copy
import io
from collections.abc import Callable
from datetime import date
from pathlib import Path

import yaml
from ruamel.yaml import YAML

from . import checks
from .corpus import _validators, load
from .upgrade import round_trip_yaml

KINDS = {"samples": "sample", "findings": "finding", "conclusions": "conclusion", "links": "link"}


def _short(item: dict) -> str:
    """The item without its id and receipt, as compact YAML."""
    body = {k: v for k, v in item.items() if k not in ("id", "receipt")}
    text = yaml.safe_dump(copy.deepcopy(body), sort_keys=False, allow_unicode=True, width=100, default_flow_style=None)
    return "\n".join("    " + line for line in text.rstrip().splitlines())


def card(item: dict, kind: str, number: int, total: int, check_results: list[checks.CheckResult], text: str | None,
         rests_on: list[str] | None = None) -> list[str]:
    receipt = item["receipt"]
    lines = [f"Card {number} of {total}: {kind} {item['id']}"]
    title = item.get("label") or item.get("says") or ""
    if title:
        lines.append(f"  {title}")
    if "quote" in receipt:
        quote = receipt["quote"]["exact"]
        if text is None:
            where = "the paper's text isn't downloaded, so this wasn't looked up"
        elif checks._squash(quote) in checks._squash(text):
            where = "found in the paper"
        else:
            where = "NOT found in the paper"
        lines.append(f"  from the words: \"{quote}\" ({where})")
    elif "run" in receipt:
        lines.append(f"  from the run: {receipt['run']['command']}")
    lines.append(_short(item))
    for line in rests_on or []:
        lines.append(f"  rests on: {line}")
    for r in check_results:
        if r.item == item["id"]:
            lines.append(f"  check [{checks_word(r.status)}] {r.check}: {r.message}")
    return lines


def checks_word(status: str) -> str:
    return {"decision_error": "changes a conclusion", "inconsistent": "doesn't add up"}.get(status, status)


def _parse_path(path: str) -> list[str | int]:
    return [int(p) if p.isdigit() else p for p in path.strip().split(".") if p]


def _get(node, path: list[str | int]):
    for key in path:
        node = node[key]
    return node


def apply_change(item, path_text: str, value_text: str):
    """Set item[path] = value. The value keeps the type of what it replaces: a number printed as text stays text."""
    path = _parse_path(path_text)
    if not path:
        raise ValueError("say which field, for example estimate.value")
    parent = _get(item, path[:-1])
    key = path[-1]
    try:
        old = parent[key]
    except (KeyError, IndexError):
        old = None
    raw = value_text.strip()
    if isinstance(old, str):
        new = raw[1:-1] if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'" else raw
    else:
        new = yaml.safe_load(raw)
    parent[key] = new
    return old, new


def _find(data, item_id: str):
    for kind in KINDS:
        for item in data.get(kind) or []:
            if item["id"] == item_id:
                return kind, item
    raise KeyError(item_id)


def run(
    root: Path | str,
    source: str,
    by: str,
    ask: Callable[[str], str] | None = None,
    say: Callable[[str], None] | None = None,
    include_checked: bool = False,
) -> dict[str, int]:
    """Walk the cards. Returns counts of confirmed, corrected and skipped."""
    ask, say = ask or input, say or print
    root = Path(root)
    corpus = load(root)
    if source not in corpus.extracted:
        raise ValueError(f"no source {source} in extracted/")
    check_results = checks.run(corpus)
    text = checks.source_text(root, source)
    path = root / "extracted" / f"{source}.yaml"
    raw = path.read_text(encoding="utf-8")
    y = round_trip_yaml(raw)
    data = y.load(raw)
    validators = _validators()
    log_path = root / "reviews" / f"{source}.yaml"
    log = (yaml.safe_load(log_path.read_text(encoding="utf-8")) or []) if log_path.exists() else []

    todo = [(kind, item) for kind in KINDS for item in corpus.extracted[source].get(kind) or []
            if "receipt" in item and (include_checked or not item["receipt"].get("checked_by_person"))]
    counts = {"confirmed": 0, "corrected": 0, "skipped": 0}
    if not todo:
        say(f"Every card in {source} has been checked by a person.")
    for number, (kind, item) in enumerate(todo, 1):
        rests_on = None
        if kind == "conclusions":
            rests_on = [f"{p.role} {p.id} \"{corpus.label(p.id)}\"" + (f" (route {p.route})" if p.route != "main" else "")
                        for p in corpus.premises(item["id"])]
        say("\n".join(card(item, KINDS[kind], number, len(todo), check_results, text, rests_on)))
        while True:
            answer = ask("Is this right? [y] yes  [c] correct it  [s] skip  [q] stop: ").strip().lower()
            if answer in ("y", "c", "s", "q"):
                break
        if answer == "q":
            break
        if answer == "s":
            counts["skipped"] += 1
            continue
        _, target = _find(data, item["id"])
        changes = []
        if answer == "c":
            changes = _correct(target, KINDS[kind], validators, ask, say)
            if changes is None:
                counts["skipped"] += 1
                continue
        target["receipt"]["checked_by_person"] = True
        entry = {"item": item["id"], "verdict": "corrected" if changes else "confirmed", "by": by,
                 "date": date.today().isoformat()}
        if changes:
            entry["changes"] = [{"field": f, "was": _plain(o), "now": _plain(n)} for f, o, n in changes]
            why = ask("Why? (optional, Enter to leave blank): ").strip()
            if why:
                entry["why"] = why
        log.append(entry)
        counts[entry["verdict"]] += 1
        _save(y, data, path, log, log_path)

    every = [item for kind in KINDS for item in data.get(kind) or [] if "receipt" in item]
    if every and all(item["receipt"].get("checked_by_person") for item in every) and not data["extracted"]["checked_by_person"]:
        data["extracted"]["checked_by_person"] = True
        _save(y, data, path, log, log_path)
        say(f"Every card in {source} is now checked by a person; the source is marked checked.")
    say(f"{counts['confirmed']} confirmed, {counts['corrected']} corrected, {counts['skipped']} skipped.")
    return counts


def _plain(value):
    """Round-trip values (CommentedMap, ScalarFloat...) as plain YAML-safe values, for the log."""
    return yaml.safe_load(yaml.safe_dump(_strip(value)))


def _strip(value):
    if isinstance(value, dict):
        return {str(k): _strip(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return float(value)
    return str(value)


def _correct(target, schema: str, validators, ask, say) -> list[tuple[str, object, object]] | None:
    say("Type each correction as field = value (for example: estimate.value = 0.21). An empty line ends.")
    while True:
        trial = copy.deepcopy(target)
        changes = []
        while True:
            line = ask("  correction: ").strip()
            if not line:
                break
            if "=" not in line:
                say("  Write it as field = value.")
                continue
            field_text, value_text = line.split("=", 1)
            try:
                old, new = apply_change(trial, field_text, value_text)
            except (KeyError, IndexError, TypeError, ValueError) as error:
                say(f"  Can't set {field_text.strip()}: {error}")
                continue
            changes.append((field_text.strip(), old, new))
        if not changes:
            say("  No corrections given; the card is left as it was.")
            return None
        errors = [e.message for e in validators[schema].iter_errors(_strip(trial))]
        if not errors:
            for field_text, _, _ in changes:
                path = _parse_path(field_text)
                _get(target, path[:-1])[path[-1]] = _get(trial, path)
            return changes
        say("  That doesn't fit the format: " + "; ".join(errors[:3]))
        say("  Try again, or give an empty line to leave the card as it was.")


def _save(y: YAML, data, path: Path, log: list, log_path: Path) -> None:
    buffer = io.StringIO()
    y.dump(data, buffer)
    path.write_text(buffer.getvalue(), encoding="utf-8")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    header = "# Written by `groundwork review`: every decision a person made about an extracted card.\n"
    log_path.write_text(header + yaml.safe_dump(log, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
