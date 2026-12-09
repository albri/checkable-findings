"""groundwork: check what scientific claims stand on.

  groundwork fetch <source>     download a paper's files and confirm their fingerprints
  groundwork check              recompute what papers report; write judged/checks.yaml
  groundwork confidence         confidence under a rule set; write judged/<rules>/
  groundwork why <claim>        the chain that sets one claim's confidence
  groundwork lineup             pool results that estimate the same thing (random effects)
  groundwork links [<study>]    links between studies, and which of them count
  groundwork enters <study>     what changes when one study enters the corpus
  groundwork review <study>     a person confirms or corrects each extracted card
  groundwork freeze             show (or, with --confirm, record) the fingerprints that fix a rule set
  groundwork predict            confidence for sampled findings, as of the year before each replication
  groundwork score              compare predictions with replication outcomes (only after a freeze)
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import yaml

from . import checks, confidence, lineup, links, review, sources, validation
from .corpus import Corpus, load, load_rules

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
        print(f"{args.paper} is a dataset. groundwork doesn't download datasets: the tool that built the file does "
              f"(see each file's script). To confirm a copy is the same file, compare `shasum -a 256 FILE` with "
              f"the sha256 in sources/{args.paper}/source.yaml.")
        return 0
    print(f"Fetching {args.paper} ({source['doi']})")
    problems = sources.fetch(Path(args.root), source)
    for problem in problems:
        print(f"  ! {problem}", file=sys.stderr)
    return 1 if problems else 0


def run_checks(corpus: Corpus) -> tuple[list[checks.Finding], dict[str, tuple[int, int, bool]]]:
    findings = checks.run(corpus)
    quotes = {study: checks.check_quotes(corpus, study) for study, data in corpus.studies.items()
              if data["kind"] == "paper"}
    return findings, quotes


def cmd_check(args) -> int:
    corpus = _load(args)
    findings, quotes = run_checks(corpus)
    counts = Counter(f.status for f in findings)
    print(f"Checked {_count(corpus.results, 'result')}, {_count(corpus.figures, 'figure')} and "
          f"{_count(corpus.claims, 'claim')} from {_count(corpus.studies, 'study', 'studies')}.")
    print("  " + ", ".join(f"{counts[s]} {STATUS_WORDS[s]}" for s in checks.ORDER if counts[s]))
    for paper, (found, total, available) in quotes.items():
        if available:
            print(f"  quotes: {found} of {total} found in {paper}'s text")
        else:
            print(f"  quotes: not checked for {paper} (run `groundwork fetch {paper}` first)")
    print()
    for finding in findings:
        if finding.status == "ok" and not args.all:
            continue
        print(f"[{STATUS_WORDS[finding.status]}] {finding.item} ({finding.check})")
        print(f"    {finding.message}")
    if not args.all and counts["ok"]:
        print(f"\n({counts['ok']} checks passed; --all lists them.)")
    if args.write:
        out = Path(args.root) / "judged" / "checks.yaml"
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "quotes": {p: {"found": f, "total": t, "checked": a} for p, (f, t, a) in quotes.items()},
            "findings": [f.as_dict() for f in findings],
        }
        out.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
        print(f"\nWrote {out.relative_to(args.root)}")
    return 1 if _fail_on_problems(corpus) else 0


def _judge(args) -> tuple[Corpus, confidence.Judgement, list[checks.Finding]]:
    corpus = _load(args)
    rules = load_rules(args.root, args.rules)
    findings = checks.run(corpus)
    return corpus, confidence.judge(corpus, rules, findings), findings


def _report(corpus: Corpus, judgement: confidence.Judgement, findings: list[checks.Finding], as_of) -> str:
    rules = judgement.rules
    lines = [
        f"# Confidence under rules {rules['name']} ({rules['dated']})",
        "",
        "Written by `groundwork confidence`. Don't edit by hand." + (f" Literature as of {as_of}." if as_of else ""),
        "",
        "## Claims",
        "",
        "| Claim | Says | Confidence | Premises read | Flags |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    flags_by_item: dict[str, list[str]] = {}
    for f in findings:
        if f.status == "flag":
            flags_by_item.setdefault(f.item, []).append(f.check)
    for cid in corpus.claims:
        j = judgement.claims[cid]
        flags = flags_by_item.get(cid, []) + (["unread premises"] if j.read < j.total else [])
        conf = "unknown" if j.confidence is None else f"{j.confidence:.2f}"
        lines.append(f"| {cid} | {corpus.claims[cid]['says']} | {conf} | {j.read} of {j.total} | {', '.join(flags)} |")
    lines += ["", "## Results", "", "| Result | What it measured | Base | After contradictions | How the base was set |",
              "| --- | --- | ---: | ---: | --- |"]
    for rid, j in judgement.results.items():
        how = confidence.describe_steps(j)
        lines.append(f"| {rid} | {corpus.results[rid]['label']} | {j.base:.2f} | {j.final:.2f} | {how} |")
    if judgement.pending:
        lines += ["", "## Waiting on papers not in the corpus", ""] + [f"- {p}" for p in judgement.pending]
    lines += ["", "## Why each claim has its number", ""]
    for cid in corpus.claims:
        lines += ["```text", *confidence.explain(corpus, judgement, cid, findings=findings), "```", ""]
    return "\n".join(lines)


def cmd_confidence(args) -> int:
    corpus, judgement, findings = _judge(args)
    if _fail_on_problems(corpus):
        return 1
    print(f"Rules {judgement.rules['name']}" + (f", literature as of {args.as_of}" if args.as_of else ""))
    for cid in corpus.claims:
        j = judgement.claims[cid]
        conf = "unknown" if j.confidence is None else f"{j.confidence:.2f}"
        print(f"  {conf:>7}  {cid}  {corpus.claims[cid]['says']}")
    for line in judgement.pending:
        print(f"  waiting: {line}")
    if args.write:
        folder = Path(args.root) / "judged" / (args.rules + (f"-as-of-{args.as_of}" if args.as_of else ""))
        folder.mkdir(parents=True, exist_ok=True)
        data = {
            "rules": judgement.rules["name"],
            "as_of": args.as_of,
            "results": {
                rid: {"base": round(j.base, 4), "final": round(j.final, 4),
                      "steps": [{"reason": r, "change": round(c, 4)} for r, c in j.steps],
                      "contradicted_by": [s for s, _ in j.contradicted_by], "flags": j.flags}
                for rid, j in judgement.results.items()
            },
            "claims": {
                cid: {"confidence": None if j.confidence is None else round(j.confidence, 4),
                      "premises_read": j.read, "premises": j.total,
                      "routes": [{"name": r.name, "step": r.step, "value": None if r.value is None else round(r.value, 4),
                                  "premises": [p.id for p in r.premises]} for r in j.routes],
                      "flags": j.flags}
                for cid, j in ((c, judgement.claims[c]) for c in corpus.claims)
            },
            "waiting": judgement.pending,
        }
        (folder / "confidence.yaml").write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
        (folder / "REPORT.md").write_text(_report(corpus, judgement, findings, args.as_of), encoding="utf-8")
        print(f"Wrote {folder.relative_to(args.root)}/confidence.yaml and REPORT.md")
    return 0


def cmd_why(args) -> int:
    corpus, judgement, findings = _judge(args)
    if _fail_on_problems(corpus):
        return 1
    if args.claim not in judgement.claims:
        print(f"No claim {args.claim}", file=sys.stderr)
        return 1
    print("\n".join(confidence.explain(corpus, judgement, args.claim, findings=findings)))
    return 0


def cmd_lineup(args) -> int:
    corpus = _load(args)
    if _fail_on_problems(corpus):
        return 1
    try:
        question = lineup.load_question(args.root, args.question)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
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
    if args.study and not corpus.known_study(args.study):
        print(f"No study {args.study}", file=sys.stderr)
        return 1
    print("\n".join(links.describe_links(corpus, links.gather(corpus), args.study)))
    return 0


def cmd_enters(args) -> int:
    corpus = load(args.root)
    if _fail_on_problems(corpus):
        return 1
    try:
        results, claims, pooled = links.enters(args.root, args.study, args.rules)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    lines = links.describe_enters(args.study, args.rules, results, claims, pooled)
    print("\n".join(lines))
    if args.write:
        out = Path(args.root) / "judged" / args.rules / f"enters-{args.study}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# " + lines[0] + "\n\nWritten by `groundwork enters`. Don't edit by hand.\n\n```text\n"
                       + "\n".join(lines[2:]) + "\n```\n", encoding="utf-8")
        print(f"\nWrote {out.relative_to(args.root)}")
    return 0


def cmd_review(args) -> int:
    by = args.by or input("Who is reviewing? (your name or initials, kept in reviews/): ").strip()
    if not by:
        print("A review needs a name or initials.", file=sys.stderr)
        return 1
    try:
        review.run(args.root, args.study, by, include_checked=args.all)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Decisions made so far are saved.")
    return 0


def cmd_freeze(args) -> int:
    path = validation.freeze_path(args.root, args.rules)
    if not args.confirm:
        if path.exists():
            problems = validation.check_freeze(args.root, args.rules)
            print(f"rules {args.rules} were frozen ({path.name}).")
            print("Still matches." if not problems else "No longer matches: " + "; ".join(problems))
            return 0 if not problems else 1
        print(f"Not frozen. Freezing rules {args.rules} would record:\n")
        print(yaml.safe_dump(validation.proposed_freeze(args.root, args.rules), sort_keys=False, width=100))
        print("Only a person should freeze. Read validation/PLAN.md first; then run this again with --confirm --by NAME.")
        return 0
    if not args.by:
        print("A freeze needs --by: the name or initials of the person agreeing to it.", file=sys.stderr)
        return 1
    try:
        written = validation.write_freeze(args.root, args.rules, args.by)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Frozen: wrote {written}")
    return 0


def cmd_predict(args) -> int:
    sample = validation.read_csv(args.sample)
    rows = validation.predict(args.root, sample, args.rules)
    out = Path(args.out or Path(args.root) / "validation" / f"predictions-{args.rules}.csv")
    validation.write_csv(out, rows)
    missing = [r for r in rows if not r["confidence"]]
    print(f"Wrote {len(rows)} predictions to {out}" + (f"; {len(missing)} without a number (see note)" if missing else ""))
    return 0


def cmd_score(args) -> int:
    predictions = validation.read_csv(args.predictions or Path(args.root) / "validation" / f"predictions-{args.rules}.csv")
    outcomes = validation.read_csv(args.outcomes)
    try:
        s = validation.score(args.root, predictions, outcomes, args.rules, args.constant)
    except PermissionError as error:
        print(error, file=sys.stderr)
        return 1
    lo, hi = s.brier_gain_interval
    print(f"{s.n} finding{'s' if s.n != 1 else ''}; {s.base_rate:.0%} replicated.")
    print(f"Brier {s.brier:.3f} against {s.brier_constant:.3f} for the constant {args.constant}: "
          f"improvement {s.brier_constant - s.brier:+.3f} (95% interval {lo:+.3f} to {hi:+.3f}).")
    print(f"AUC {s.auc:.3f}; log loss {s.log_loss:.3f}.")
    print("Calibration (band: mean confidence, share replicated, n):")
    for band_lo, band_hi, mean_p, share, n in s.calibration:
        print(f"  {band_lo:.1f}–{band_hi:.1f}: {mean_p:.2f}, {share:.2f}, {n}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="groundwork", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="the corpus folder (default: here)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("fetch", help="download a paper's files and confirm their fingerprints")
    p.add_argument("paper")
    p.set_defaults(run=cmd_fetch)

    p = sub.add_parser("check", help="recompute what papers report")
    p.add_argument("--all", action="store_true", help="list passing checks too")
    p.add_argument("--write", action="store_true", help="write judged/checks.yaml")
    p.set_defaults(run=cmd_check)

    for name, helptext, run in (
        ("confidence", "confidence for every claim under a rule set", cmd_confidence),
        ("why", "the chain that sets one claim's confidence", cmd_why),
    ):
        p = sub.add_parser(name, help=helptext)
        if name == "why":
            p.add_argument("claim")
        p.add_argument("--rules", default="v0")
        p.add_argument("--as-of", type=int, help="only papers published up to this year")
        p.add_argument("--leave-out", help="comma-separated paper ids to leave out")
        if name == "confidence":
            p.add_argument("--write", action="store_true", help="write judged/<rules>/")
        p.set_defaults(run=run)

    p = sub.add_parser("lineup", help="pool results that estimate the same thing (random effects)")
    p.add_argument("--question", help="which file in questions/ (needed when there is more than one)")
    p.add_argument("--as-of", type=int, help="only studies published up to this year")
    p.add_argument("--leave-out", help="comma-separated study ids to leave out")
    p.add_argument("--preregistered-only", action="store_true", help="pool only preregistered results")
    p.add_argument("--by-year", action="store_true", help="also show the pooled estimate as each year's studies arrive")
    p.add_argument("--write", action="store_true", help="write judged/lineup/<question>.yaml")
    p.set_defaults(run=cmd_lineup)

    p = sub.add_parser("links", help="links between studies, and which of them count")
    p.add_argument("study", nargs="?", help="one study, with the links into it too")
    p.set_defaults(run=cmd_links)

    p = sub.add_parser("enters", help="what changes when one study enters the corpus")
    p.add_argument("study")
    p.add_argument("--rules", default="v0")
    p.add_argument("--write", action="store_true", help="write judged/<rules>/enters-<study>.md")
    p.set_defaults(run=cmd_enters)

    p = sub.add_parser("review", help="a person confirms or corrects each extracted card")
    p.add_argument("study")
    p.add_argument("--by", help="the reviewer's name or initials")
    p.add_argument("--all", action="store_true", help="include cards already checked")
    p.set_defaults(run=cmd_review)

    p = sub.add_parser("freeze", help="show, or with --confirm record, the fingerprints that fix a rule set")
    p.add_argument("--rules", default="v0")
    p.add_argument("--confirm", action="store_true", help="record the freeze (a person's decision)")
    p.add_argument("--by", help="who agreed to the freeze")
    p.set_defaults(run=cmd_freeze)

    p = sub.add_parser("predict", help="confidence for sampled findings, as of the year before each replication")
    p.add_argument("--sample", required=True, help="CSV: finding, result, replication_year, replication")
    p.add_argument("--rules", default="v0")
    p.add_argument("--out", help="default: validation/predictions-<rules>.csv")
    p.set_defaults(run=cmd_predict)

    p = sub.add_parser("score", help="compare predictions with replication outcomes (only after a freeze)")
    p.add_argument("--outcomes", required=True, help="CSV: finding, outcome (success or failure)")
    p.add_argument("--predictions", help="default: validation/predictions-<rules>.csv")
    p.add_argument("--rules", default="v0")
    p.add_argument("--constant", type=float, default=0.36, help="the constant to beat (validation/PLAN.md)")
    p.set_defaults(run=cmd_score)

    for sp in sub.choices.values():
        sp.add_argument("--root", default=argparse.SUPPRESS, help="the corpus folder (default: here)")
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
