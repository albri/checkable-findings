"""Check what scientific conclusions stand on.

  checkable fetch <source>       download a source's files and confirm their fingerprints
  checkable check                recompute what sources report; write judged/checks.yaml
  checkable confidence           confidence under the rulebook; write judged/
  checkable why <conclusion>     the chain that sets one conclusion's confidence
  checkable lineup               pool findings that estimate the same thing (random effects)
  checkable links [<source>]     links between sources, and which of them count
  checkable enters <source>      what changes when one source enters the corpus
  checkable review <source>      a person confirms or corrects each extracted card
  checkable upgrade              move records in the first shape to findings, conclusions and links
  checkable export               write each finding and conclusion as a nanopublication (JSON-LD)
  checkable draw                 draw the validation sample from FReD (no outcomes read)
  checkable freeze               show (or, with --confirm, record) the fingerprints that fix the replication test
  checkable predict              confidence for sampled findings, as of the year before each replication
  checkable score                compare predictions with replication outcomes (only after a freeze)
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

from . import (
    checks,
    confidence,
    export,
    lineup,
    links,
    review,
    sources,
    upgrade,
    validation,
)
from .corpus import Corpus, is_rulebook, load, load_rules

STATUS_WORDS = {
    "decision_error": "changes a conclusion",
    "inconsistent": "doesn't add up",
    "flag": "flag",
    "note": "note",
    "ok": "ok",
}


def _count(things, one: str, many: str | None = None) -> str:
    return f"{len(things)} {one if len(things) == 1 else many or one + 's'}"


def _load(args) -> Corpus:
    leave_out = set(args.leave_out.split(",")) if getattr(args, "leave_out", None) else set()
    return load(args.root, as_of=getattr(args, "as_of", None), leave_out=leave_out)


def _fail_on_problems(corpus: Corpus) -> bool:
    if corpus.problems:
        print("Problems with the corpus files (ours, not the papers'):", file=sys.stderr)
        for problem in corpus.problems:
            print(f"  - {problem}", file=sys.stderr)
        return True
    return False


def cmd_fetch(args) -> int:
    corpus = load(args.root)
    source = corpus.sources.get(args.paper)
    if not source:
        _fail_on_problems(corpus)
        print(f"No valid sources/{args.paper}/source.yaml", file=sys.stderr)
        return 1
    if source["kind"] == "dataset":
        print(f"{args.paper} is a dataset. Checkable Findings doesn't download datasets: the tool that built the file does "
              f"(see each file's script). To confirm a copy is the same file, compare `shasum -a 256 FILE` with "
              f"the sha256 in sources/{args.paper}/source.yaml.")
        return 0
    print(f"Fetching {args.paper}" + (f" ({source['doi']})" if source.get("doi") else ""))
    problems = sources.fetch(Path(args.root), source)
    for problem in problems:
        print(f"  ! {problem}", file=sys.stderr)
    return 1 if problems else 0


def run_checks(corpus: Corpus) -> tuple[list[checks.CheckResult], dict[str, tuple[int, int, bool]]]:
    check_results = checks.run(corpus)
    quotes = {source: checks.check_quotes(corpus, source) for source in corpus.extracted if corpus.quoted(source)}
    return check_results, quotes


def cmd_check(args) -> int:
    corpus = _load(args)
    check_results, quotes = run_checks(corpus)
    counts = Counter(r.status for r in check_results)
    print(f"Checked {_count(corpus.findings, 'finding')} (with {_count(corpus.charts(), 'figure')} read as data) "
          f"and {_count(corpus.conclusions, 'conclusion')} from {_count(corpus.extracted, 'source')}.")
    print("  " + ", ".join(f"{counts[s]} {STATUS_WORDS[s]}" for s in checks.ORDER if counts[s]))
    for source, (found, total, available) in quotes.items():
        if available:
            print(f"  quotes: {found} of {total} found in {source}'s text")
        else:
            print(f"  quotes: not checked for {source} (run `checkable fetch {source}` first)")
    print()
    for r in check_results:
        if r.status == "ok" and not args.all:
            continue
        print(f"[{STATUS_WORDS[r.status]}] {r.item} ({r.check})")
        print(f"    {r.message}")
    if not args.all and counts["ok"]:
        print(f"\n({counts['ok']} checks passed; --all lists them.)")
    if args.write:
        out = Path(args.root) / "judged" / "checks.yaml"
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "quotes": {p: {"found": f, "total": t, "checked": a} for p, (f, t, a) in quotes.items()},
            "checks": [r.as_dict() for r in check_results],
        }
        out.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
        print(f"\nWrote {out.relative_to(args.root)}")
    return 1 if _fail_on_problems(corpus) else 0


def _judged_folder(args, rules: dict) -> Path:
    """Where --write puts confidence: judged/ for the rulebook, judged/<name>/ (as a slug) for a rule file of someone's own."""
    folder = Path(args.root) / "judged"
    return folder if is_rulebook(args.root, args.rules) else folder / re.sub(r"[^a-z0-9]+", "-", rules["name"].lower()).strip("-")


def _judge(args) -> tuple[Corpus, confidence.Judgement, list[checks.CheckResult]] | None:
    """The corpus judged under the rules --rules names; None, said why, when that rule file is missing or bad."""
    try:
        rules = load_rules(args.root, args.rules)
    except (ValueError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return None
    corpus = _load(args)
    check_results = checks.run(corpus)
    return corpus, confidence.judge(corpus, rules, check_results), check_results


def _report(corpus: Corpus, judgement: confidence.Judgement, check_results: list[checks.CheckResult], as_of) -> str:
    rules = judgement.rules
    lines = [
        f"# Confidence under {confidence.rules_label(rules)}",
        "",
        "Written by `checkable confidence`. Don't edit by hand." + (f" Literature as of {as_of}." if as_of else ""),
        "",
        ("Each finding's steps are filed under GRADE's reasons for marking evidence down (risk of bias, "
         "inconsistency, indirectness, imprecision, publication bias). Each number also says what it couldn't take "
         "into account."),
        "",
        "## Conclusions",
        "",
        "| Conclusion | Says | Confidence | Premises read | Flags |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    flags_by_item: dict[str, list[str]] = {}
    for r in check_results:
        if r.status == "flag":
            flags_by_item.setdefault(r.item, []).append(r.check)
    for cid in corpus.conclusions:
        j = judgement.conclusions[cid]
        flags = flags_by_item.get(cid, []) + (["unread premises"] if j.read < j.total else [])
        conf = "unknown" if j.confidence is None else f"{j.confidence:.2f}"
        lines.append(f"| {cid} | {corpus.conclusions[cid]['says']} | {conf} | {j.read} of {j.total} | {', '.join(flags)} |")
    lines += ["", "## Findings", "",
              "| Finding | What it measured | Base | After contradictions | How the base was set | Not known |",
              "| --- | --- | ---: | ---: | --- | --- |"]
    for fid, j in judgement.findings.items():
        how = "<br>".join(confidence.describe_by_grade(j))
        unknown = "; ".join(j.coverage)
        lines.append(f"| {fid} | {corpus.findings[fid]['label']} | {j.base:.2f} | {j.final:.2f} | {how} | {unknown} |")
    if judgement.pending:
        lines += ["", "## Waiting on sources not in the corpus", ""] + [f"- {p}" for p in judgement.pending]
    lines += ["", "## Why each conclusion has its number", ""]
    for cid in corpus.conclusions:
        lines += ["```text", *confidence.explain(corpus, judgement, cid, check_results=check_results), "```", ""]
    return "\n".join(lines)


def cmd_confidence(args) -> int:
    judged = _judge(args)
    if judged is None:
        return 1
    corpus, judgement, check_results = judged
    if _fail_on_problems(corpus):
        return 1
    print(f"Under {confidence.rules_label(judgement.rules)}" + (f", literature as of {args.as_of}" if args.as_of else ""))
    for cid in corpus.conclusions:
        j = judgement.conclusions[cid]
        conf = "unknown" if j.confidence is None else f"{j.confidence:.2f}"
        print(f"  {conf:>7}  {cid}  {corpus.conclusions[cid]['says']}")
    for line in judgement.pending:
        print(f"  waiting: {line}")
    if args.write:
        folder = _judged_folder(args, judgement.rules)
        folder = folder / f"as-of-{args.as_of}" if args.as_of else folder
        folder.mkdir(parents=True, exist_ok=True)
        data = {
            "rules": judgement.rules["name"],
            "as_of": args.as_of,
            "findings": {
                fid: {"base": round(j.base, 4), "final": round(j.final, 4),
                      "steps": [{"reason": s.reason, "change": round(s.change, 4), "grade": s.grade} for s in j.steps],
                      "contradicted_by": [s for s, _ in j.contradicted_by], "flags": j.flags,
                      "not_known": j.coverage}
                for fid, j in judgement.findings.items()
            },
            "conclusions": {
                cid: {"confidence": None if j.confidence is None else round(j.confidence, 4),
                      "premises_read": j.read, "premises": j.total,
                      "routes": [{"name": r.name, "step": r.step, "value": None if r.value is None else round(r.value, 4),
                                  "premises": [p.id for p in r.premises]} for r in j.routes],
                      "flags": j.flags, "not_read": j.coverage}
                for cid, j in ((c, judgement.conclusions[c]) for c in corpus.conclusions)
            },
            "waiting": judgement.pending,
        }
        (folder / "confidence.yaml").write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
        (folder / "REPORT.md").write_text(_report(corpus, judgement, check_results, args.as_of), encoding="utf-8")
        print(f"Wrote {(folder / 'confidence.yaml').relative_to(args.root)} and REPORT.md")
    return 0


def cmd_why(args) -> int:
    judged = _judge(args)
    if judged is None:
        return 1
    corpus, judgement, check_results = judged
    if _fail_on_problems(corpus):
        return 1
    if args.conclusion not in judgement.conclusions:
        print(f"No conclusion {args.conclusion}", file=sys.stderr)
        return 1
    print("\n".join(confidence.explain(corpus, judgement, args.conclusion, check_results=check_results)))
    return 0


def cmd_lineup(args) -> int:
    corpus = _load(args)
    if _fail_on_problems(corpus):
        return 1
    folder = Path(args.root) / "questions"
    names = [args.question] if args.question else sorted(p.stem for p in folder.glob("*.yaml")) if folder.exists() else []
    try:
        questions = [lineup.load_question(args.root, name) for name in names] or [lineup.load_question(args.root, None)]
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    for i, question in enumerate(questions):
        if i:
            print("\n" + "─" * 80 + "\n")
        found = lineup.line_up(corpus, question, args.as_of, args.preregistered_only)
        print("\n".join(lineup.describe(corpus, found, by_year=args.by_year)))
        if args.write:
            name = question["id"] + (f"-as-of-{args.as_of}" if args.as_of else "") + (
                "-preregistered" if args.preregistered_only else "")
            out = Path(args.root) / "judged" / "lineup" / f"{name}.yaml"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(yaml.safe_dump(lineup.as_data(found), sort_keys=False, allow_unicode=True, width=100),
                           encoding="utf-8")
            print(f"\nWrote {out.relative_to(args.root)}")
    return 0


def cmd_links(args) -> int:
    corpus = _load(args)
    if _fail_on_problems(corpus):
        return 1
    if args.source and not corpus.known_source(args.source):
        print(f"No source {args.source} in extracted/", file=sys.stderr)
        return 1
    print("\n".join(links.describe_links(corpus, links.gather(corpus), args.source)))
    return 0


def cmd_enters(args) -> int:
    corpus = load(args.root)
    if _fail_on_problems(corpus):
        return 1
    try:
        rules = load_rules(args.root, args.rules)
        moved, conclusions, pooled = links.enters(args.root, args.source, args.rules)
    except (ValueError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return 1
    lines = links.describe_enters(args.source, confidence.rules_label(rules), moved, conclusions, pooled,
                                  links.readers(corpus, args.source))
    print("\n".join(lines))
    if args.write:
        out = _judged_folder(args, rules) / f"enters-{args.source}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# " + lines[0] + "\n\nWritten by `checkable enters`. Don't edit by hand.\n\n```text\n"
                       + "\n".join(lines[2:]) + "\n```\n", encoding="utf-8")
        print(f"\nWrote {out.relative_to(args.root)}")
    return 0


def cmd_review(args) -> int:
    by = args.by or input("Who is reviewing? (your name or initials, kept in reviews/): ").strip()
    if not by:
        print("A review needs a name or initials.", file=sys.stderr)
        return 1
    try:
        review.run(args.root, args.source, by, include_checked=args.all)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Decisions made so far are saved.")
    return 0


def cmd_upgrade(args) -> int:
    try:
        changed = upgrade.upgrade(args.root, write=not args.dry_run)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    if not changed:
        print("Nothing to upgrade: every file is already in the four-object shape.")
        return 0
    verb = "Would upgrade" if args.dry_run else "Upgraded"
    print(f"{verb} {_count(changed, 'file')}:")
    for path in changed:
        print(f"  {path}")
    if not args.dry_run:
        print("Run `checkable check` to confirm the result.")
    return 0


def cmd_export(args) -> int:
    corpus = _load(args)
    if _fail_on_problems(corpus):
        return 1
    out = Path(args.out or Path(args.root) / "export" / "nanopubs")
    written = export.write_nanopubs(corpus, out)
    print(f"Wrote {_count(written, 'nanopublication')} to {out}")
    return 0


def cmd_freeze(args) -> int:
    path = validation.freeze_path(args.root)
    if not args.confirm:
        if path.exists():
            problems = validation.check_freeze(args.root)
            print(f"The test was frozen ({validation.FREEZE.as_posix()}).")
            print("Still matches." if not problems else "No longer matches: " + "; ".join(problems))
            return 0 if not problems else 1
        print("Not frozen. Freezing the test would record:\n")
        print(yaml.safe_dump(validation.proposed_freeze(args.root), sort_keys=False, width=100))
        print("Only a person should freeze. Read validation/PLAN.md first; then run this again with --confirm --by NAME.")
        return 0
    if not args.by:
        print("A freeze needs --by: the name or initials of the person agreeing to it.", file=sys.stderr)
        return 1
    try:
        written = validation.write_freeze(args.root, args.by)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Frozen: wrote {written}")
    return 0


def cmd_cases(args) -> int:
    from . import fred

    cases = validation.read_csv(args.cases)
    rows = fred.read(args.fred)
    sample, problems = fred.sample_rows(rows, cases)
    for problem in problems:
        print(problem, file=sys.stderr)
    validation.write_csv(args.out, sample)
    print(f"Wrote {len(sample)} readable cases to {args.out}" + (f"; {len(problems)} without a year" if problems else ""))
    draw = Path(args.draw)
    if draw.exists():
        drawn = [f["effect_uid"] for f in yaml.safe_load(draw.read_text(encoding="utf-8"))["findings"]]
        readable = {row["effect_uid"] for row in sample}
        print(f"\nThe {len(readable)} readable findings against the other {len(drawn) - len(readable)} drawn "
              "(the original's own columns; medians, and the chance a readable one is higher):")
        def shown(x, spec):  # a side with no values has no median
            return "none" if x is None else format(x, spec)

        for m in fred.readable_against_rest(rows, drawn, readable):
            print(f"  {m['measure']:>4}: readable {shown(m['readable_median'], '.4g')} ({m['readable']}), "
                  f"the rest {shown(m['rest_median'], '.4g')} ({m['rest']}); "
                  f"chance higher {shown(m['chance_above'], '.2f')}")
    return 1 if problems else 0


def cmd_draw(args) -> int:
    import hashlib
    import platform

    from . import fred

    rows = fred.read(args.fred)
    drawn, counts = fred.draw(rows, args.size, args.seed)
    data = Path(args.fred).read_bytes()
    payload = {
        "release": {
            "database": "FORRT Replication Database (FReD)",
            "version": args.release,
            "zenodo_record": args.zenodo_record,
            "concept_doi": fred.CONCEPT_DOI,
            "file": "fred.csv",
            "url": f"https://zenodo.org/api/records/{args.zenodo_record}/files/fred.csv/content",
            "md5": hashlib.md5(data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "licence": "CC BY 4.0",
        },
        "draw": {
            "date": args.date,
            "seed": args.seed,
            "size": args.size,
            "python": platform.python_version(),
            "how": [
                "Read only these columns of fred.csv: " + ", ".join(fred.ORIGINAL)
                + "; " + ", ".join(fred.PRESENCE_ONLY) + " only to see whether they are filled in; and "
                + ", ".join(fred.ORDER_ONLY) + " and entry_id only to order replications.",
                ("An original finding is one paper, study, sample size and effect size (doi_o, study_o, n_o, "
                 "es_value_o). Keep only its earliest replication (by year_r, then entry_id)."),
                ("Eligible: both effect sizes and both sample sizes are filled in, and the FReD package's "
                 "significance_r criterion, called as the FReD Explorer calls it, finds the original significant "
                 "(p < .05 from its effect size as r and its n). Originals it can't judge are not eligible."),
                ("Sort the eligible findings by effect_uid and draw with Python's "
                 "random.Random(seed).sample(eligible, size). The draw order gives the ids."),
                ("Whether each original can be read in full is judged after collection; every row dropped then "
                 "is listed with its reason (validation/PLAN.md)."),
            ],
            "counts": counts,
        },
        "findings": [
            {"id": f"P1-{i:03d}", "effect_uid": row["effect_uid"], "doi": row["doi_o"], "reference": row["ref_o"],
             "study": row["study_o"] or None, "description": row["description"] or None,
             "effect_size": {"value": row["es_value_o"], "type": row["es_type_o"] or None},
             "n": row["n_o"]}
            for i, row in enumerate(drawn, start=1)
        ],
    }
    print(yaml.safe_dump(payload["draw"]["counts"], sort_keys=False, width=100))
    if args.write:
        out = Path(args.root) / "validation" / "sample.yaml"
        out.write_text("# Written by `checkable draw`. Don't edit by hand. No replication outcome is in this file.\n"
                       + yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
        print(f"Wrote {len(drawn)} findings to {out}")
    return 0


def cmd_predict(args) -> int:
    sample = validation.read_csv(args.sample)
    try:
        rows = validation.predict(args.root, sample)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    out = Path(args.out)
    validation.write_csv(out, rows)
    missing = [r for r in rows if not r["confidence"]]
    print(f"Wrote {len(rows)} predictions to {out}" + (f"; {len(missing)} without a number (see note)" if missing else ""))
    return 0


def _interval(interval: tuple[float, float], signed: bool = False) -> str:
    fmt = "{:+.3f}" if signed else "{:.3f}"
    return "not worked out" if interval[0] != interval[0] else f"{fmt.format(interval[0])} to {fmt.format(interval[1])}"


def cmd_score(args) -> int:
    predictions = validation.read_csv(args.predictions or Path(args.root) / "validation" / "predictions.csv")
    outcomes = validation.read_csv(args.outcomes)
    try:
        s = validation.score(args.root, predictions, outcomes)
    except (PermissionError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{s.n} case{'s' if s.n != 1 else ''} from {s.papers} paper{'s' if s.papers != 1 else ''}; "
          f"{s.base_rate:.0%} replicated. Intervals are 95%, resampling papers.")
    print(f"\nMain test: AUC {s.auc:.3f} (interval {_interval(s.auc_interval)}).")
    for label, value, gap in (("the original's sample size alone", s.auc_sample_size, s.gap_sample_size_interval),
                              ("its p-value alone", s.auc_p_value, s.gap_p_value_interval)):
        print(f"  Against {label}: AUC {value:.3f}; the rules minus it {s.auc - value:+.3f} "
              f"(interval {_interval(gap, signed=True)}); the rules add to it: {validation.gap_verdict(gap)}.")
    print("\nThe pass test (validation/PLAN.md): both must hold.")
    print(f"  1. The AUC's interval lies above 0.5: {'yes' if s.discriminates else 'no'}")
    print(f"  2. The AUC is above both comparisons: {'yes' if s.above_comparisons else 'no'}")
    print(f"The rules {'pass' if s.passes else 'fail'} the pilot.")
    print("\nSecondary outcomes:")
    print(f"  Brier after recalibration, leaving out each paper in turn: {s.brier:.3f}, against {s.brier_base_rate:.3f} "
          f"for the base rate worked out the same way: improvement {s.brier_base_rate - s.brier:+.3f} "
          f"(interval {_interval(s.brier_gain_interval, signed=True)}).")
    print(f"  Brier of the confidence read as a probability: {s.brier_raw:.3f}. "
          f"Log loss after recalibration: {s.log_loss:.3f}.")
    if s.shrinkage_n:
        print(f"  Shrinkage: Spearman {s.shrinkage:+.3f} between confidence and the replication's effect over the "
              f"original's, on {s.shrinkage_n} cases (interval {_interval(s.shrinkage_interval, signed=True)}).")
    else:
        print("  Shrinkage: not worked out (outcomes.csv has no es_o and es_r).")
    print("  Calibration of the confidence as it stands (band: mean confidence, share replicated, n):")
    for band_lo, band_hi, mean_p, share, n in s.calibration:
        print(f"    {band_lo:.1f}–{band_hi:.1f}: {mean_p:.2f}, {share:.2f}, {n}")
    if s.dropped:
        print(f"\nNot scored ({len(s.dropped)}):")
        for case, why in s.dropped:
            print(f"  {case}: {why}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="checkable", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="the corpus folder (default: here)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("fetch", help="download a source's files and confirm their fingerprints")
    p.add_argument("paper", metavar="source")
    p.set_defaults(run=cmd_fetch)

    p = sub.add_parser("check", help="recompute what sources report")
    p.add_argument("--all", action="store_true", help="list passing checks too")
    p.add_argument("--write", action="store_true", help="write judged/checks.yaml")
    p.set_defaults(run=cmd_check)

    for name, helptext, run in (
        ("confidence", "confidence for every conclusion under a rule set", cmd_confidence),
        ("why", "the chain that sets one conclusion's confidence", cmd_why),
    ):
        p = sub.add_parser(name, help=helptext)
        if name == "why":
            p.add_argument("conclusion")
        p.add_argument("--rules", help="a rule file of your own (default: the rulebook, rules/rules.yaml)")
        p.add_argument("--as-of", type=int, help="only sources published up to this year")
        p.add_argument("--leave-out", help="comma-separated source ids to leave out")
        if name == "confidence":
            p.add_argument("--write", action="store_true", help="write judged/ (judged/<name>/ for other rules)")
        p.set_defaults(run=run)

    p = sub.add_parser("lineup", help="pool findings that estimate the same thing (random effects)")
    p.add_argument("--question", help="which file in questions/ (default: every one, in turn)")
    p.add_argument("--as-of", type=int, help="only sources published up to this year")
    p.add_argument("--leave-out", help="comma-separated source ids to leave out")
    p.add_argument("--preregistered-only", action="store_true", help="pool only preregistered findings")
    p.add_argument("--by-year", action="store_true", help="also show the pooled estimate as each year's sources arrive")
    p.add_argument("--write", action="store_true", help="write judged/lineup/<question>.yaml")
    p.set_defaults(run=cmd_lineup)

    p = sub.add_parser("links", help="links between sources, and which of them count")
    p.add_argument("source", nargs="?", help="one source, with the links into it too")
    p.set_defaults(run=cmd_links)

    p = sub.add_parser("enters", help="what changes when one source enters the corpus")
    p.add_argument("source")
    p.add_argument("--rules", help="a rule file of your own (default: the rulebook, rules/rules.yaml)")
    p.add_argument("--write", action="store_true", help="write judged/enters-<source>.md")
    p.set_defaults(run=cmd_enters)

    p = sub.add_parser("review", help="a person confirms or corrects each extracted card")
    p.add_argument("source")
    p.add_argument("--by", help="the reviewer's name or initials")
    p.add_argument("--all", action="store_true", help="include cards already checked")
    p.set_defaults(run=cmd_review)

    p = sub.add_parser("upgrade", help="move records in the first shape to findings, conclusions and links")
    p.add_argument("--dry-run", action="store_true", help="say which files would change, and change nothing")
    p.set_defaults(run=cmd_upgrade)

    p = sub.add_parser("export", help="write each finding and conclusion as a nanopublication (JSON-LD)")
    p.add_argument("--out", help="default: export/nanopubs/")
    p.set_defaults(run=cmd_export)

    p = sub.add_parser("freeze", help="show, or with --confirm record, the fingerprints that fix the replication test")
    p.add_argument("--confirm", action="store_true", help="record the freeze (a person's decision)")
    p.add_argument("--by", help="who agreed to the freeze")
    p.set_defaults(run=cmd_freeze)

    p = sub.add_parser("cases", help="write the CSV predict reads: each readable case's finding, replication year, "
                                     "and the original's n and p")
    p.add_argument("--fred", required=True, help="the pinned release's fred.csv")
    p.add_argument("--cases", default="validation/corpus/cases.csv")
    p.add_argument("--out", default="validation/sample.csv")
    p.add_argument("--draw", default="validation/sample.yaml", help="the draw, to compare the readable findings with")
    p.set_defaults(run=cmd_cases)

    p = sub.add_parser("draw", help="draw the validation sample from FReD, without reading replication outcomes")
    p.add_argument("--fred", required=True, help="the pinned release's fred.csv")
    p.add_argument("--release", required=True, help="the release's version, e.g. 2026.11.2")
    p.add_argument("--zenodo-record", required=True, help="the release's Zenodo record id")
    p.add_argument("--date", required=True, help="the date of the draw, YYYY-MM-DD")
    p.add_argument("--size", type=int, default=150)
    p.add_argument("--seed", type=int, default=20261209)
    p.add_argument("--write", action="store_true", help="write validation/sample.yaml")
    p.set_defaults(run=cmd_draw)

    p = sub.add_parser("predict", help="confidence for sampled findings, as of the year before each replication")
    p.add_argument("--sample", required=True, help="CSV: case, finding, replication_year, replication")
    p.add_argument("--out", default="validation/predictions.csv")
    p.set_defaults(run=cmd_predict)

    p = sub.add_parser("score", help="compare predictions with replication outcomes (only after a freeze)")
    p.add_argument("--outcomes", required=True, help="CSV: case, outcome (success or failure), es_o, es_r")
    p.add_argument("--predictions", help="default: validation/predictions.csv")
    p.set_defaults(run=cmd_score)

    for sp in sub.choices.values():
        sp.add_argument("--root", default=argparse.SUPPRESS, help="the corpus folder (default: here)")
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
