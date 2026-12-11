"""The FReD sample draw: the port of the FReD package's conversions, eligibility, and that no outcome is read."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from checkable_findings import cli, fred


@pytest.mark.parametrize(("value", "kind", "r"), [
    ("0.3", "r", 0.3),
    ("0.5", "d", 0.5 / (0.25 + 4) ** 0.5),
    ("0.5", "Cohen’s d", 0.5 / (0.25 + 4) ** 0.5),
    ("0.09", "r-squared", 0.3),
    ("t(98) = 2.5", "test statistic", 2.5 / (6.25 + 98) ** 0.5),
    ("F(1, 98) = 6.25", "test statistic", 2.5 / (6.25 + 98) ** 0.5),
    ("z = 2, N = 100", "test statistic", 2 / (4 + 100) ** 0.5),
    ("χ2(1, N = 100) = 9, p = .003", "test statistic", 0.3),
    ("1", "r", 0.9999),
])
def test_effect_sizes_convert_to_r_as_the_fred_package_does(value, kind, r):
    assert fred.to_r(value, kind) == pytest.approx(r)


@pytest.mark.parametrize(("value", "kind", "blocked"), [
    ("0.3", "beta (std)", ""),          # a type FReD won't convert
    ("0.3", "partial correlation", ""),  # a type it doesn't know
    ("F(2, 98) = 6.25", "test statistic", ""),
    ("χ2(2, N = 100) = 9", "test statistic", ""),
    ("1.2", "r", ""),
    ("0.3", "r", "not a contingency table"),
    ("", "r", ""),
])
def test_what_fred_does_not_convert(value, kind, blocked):
    assert fred.to_r(value, kind, blocked) is None


def test_the_p_value_follows_freds_p_from_r():
    """r = .3, N = 50: t = .3 * sqrt(48 / .91) = 2.18, p = .034."""
    assert fred.p_from_r(0.3, 50) == pytest.approx(0.0343, abs=1e-4)
    assert fred.p_from_r(0.3, 2) is None


def _row(**over) -> dict:
    row = {c: "" for c in fred.COLUMNS}
    row.update({"effect_uid": "fe0001", "entry_id": "1", "doi_o": "10.1/a", "study_o": "1", "n_o": "50",
                "es_value_o": "0.3", "es_type_o": "r", "es_value_r": "0.1", "n_r": "200", "year_r": "2015"})
    row.update(over)
    return row


def test_eligibility():
    assert fred.why_not(_row()) is None
    assert "not significant" in fred.why_not(_row(es_value_o="0.1"))
    assert "can't tell" in fred.why_not(_row(es_type_o="beta (std)"))
    assert "replication's effect size" in fred.why_not(_row(es_value_r=""))
    assert "original's effect size" in fred.why_not(_row(n_o="NA"))


def test_only_the_earliest_replication_of_a_finding_counts():
    rows = [_row(effect_uid="fe2", year_r="2018", entry_id="9"), _row(effect_uid="fe1", year_r="2014", entry_id="12"),
            _row(effect_uid="fe3", year_r="2014", entry_id="3", es_value_r=""), _row(effect_uid="fe4", study_o="2")]
    kept = {r["effect_uid"] for r in fred.earliest(rows)}
    assert kept == {"fe3", "fe4"}  # fe3 is earliest (2014, entry 3), even though it can't be scored
    assert fred.why_not(next(r for r in fred.earliest(rows) if r["effect_uid"] == "fe3")) is not None


def test_the_draw_is_fixed_by_the_seed():
    rows = [_row(effect_uid=f"fe{i:03d}", doi_o=f"10.1/{i}") for i in range(40)]
    a, counts = fred.draw(rows, 10, 20261209)
    b, _ = fred.draw(list(reversed(rows)), 10, 20261209)
    assert [r["effect_uid"] for r in a] == [r["effect_uid"] for r in b]
    assert counts["eligible"] == 40


def test_reading_drops_every_outcome_column(tmp_path: Path):
    path = tmp_path / "fred.csv"
    header = fred.COLUMNS + ["entry_id_dup", "pval_value_r", "reported_success", "reported_success_quote", "ref_r"]
    header.remove("entry_id_dup")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerow({**_row(), "pval_value_r": ".001", "reported_success": "success",
                    "reported_success_quote": "it held", "ref_r": "Someone (2015)"})
    (row,) = fred.read(path)
    assert set(row) == set(fred.COLUMNS)
    assert not {"pval_value_r", "reported_success", "reported_success_quote", "ref_r"} & set(row)


def test_the_sample_csv_has_each_readable_case_and_its_replication_year():
    rows = [_row(effect_uid="fe1", year_r="2016"), _row(effect_uid="fe2", year_r="NA"),
            _row(effect_uid="fe3", es_type_o="beta (std)")]
    cases = [{"case": "P1-001", "fred_effect_uid": "fe1", "finding": "a2010.f1", "status": "extracted"},
             {"case": "P1-002", "fred_effect_uid": "fe2", "finding": "b2011.f2", "status": "extracted"},
             {"case": "P1-003", "fred_effect_uid": "fe1", "finding": "", "status": "not readable"},
             {"case": "P1-004", "fred_effect_uid": "fe3", "finding": "c2012.f1", "status": "extracted"}]
    out, problems = fred.sample_rows(rows, cases)
    assert out == [{"case": "P1-001", "effect_uid": "fe1", "finding": "a2010.f1", "replication_year": "2016",
                    "replication": "", "original_n": "50", "original_p": f"{fred.p_from_r(0.3, 50):.12g}"}]
    assert problems == ["P1-002: no replication year for fe2", "P1-004: FReD gives no p for the original of fe3"]


def test_the_sample_carries_the_p_the_draw_judged_significance_by():
    """The p-value comparison in validation/PLAN.md ranks by the same number the draw used for eligibility."""
    row = _row(es_value_o="t(48) = 2.5", es_type_o="test statistic")
    case = {"case": "P1-001", "fred_effect_uid": "fe0001", "finding": "a2010.f1", "status": "extracted"}
    (out,), _ = fred.sample_rows([row], [case])
    assert float(out["original_p"]) == pytest.approx(fred.original_p(row), rel=1e-11)
    assert fred.original_p(row) == pytest.approx(0.0159, abs=1e-4)
    assert fred.original_significant(row) is True


def test_the_sample_p_is_rounded_so_the_file_regenerates_byte_for_byte():
    """repr() of a float worked out through the incomplete beta can differ in its last digits between machines;
    12 significant figures doesn't."""
    case = {"case": "P1-001", "fred_effect_uid": "fe0001", "finding": "a2010.f1", "status": "extracted"}
    (out,), _ = fred.sample_rows([_row(es_value_o="t(48) = 2.5", es_type_o="test statistic")], [case])
    digits = out["original_p"].lstrip("0.").split("e")[0].replace(".", "")
    assert len(digits) <= 12


def test_the_readable_findings_are_compared_with_the_rest_of_the_draw():
    rows = [_row(effect_uid=f"fe{i}", n_o=str(n), year_o=str(y)) for i, (n, y) in
            enumerate([(40, 2005), (60, 2008), (200, 2012), (300, 2014)])]
    out = {m["measure"]: m for m in fred.readable_against_rest(rows, [r["effect_uid"] for r in rows], {"fe2", "fe3"})}
    assert (out["n"]["readable_median"], out["n"]["rest_median"], out["n"]["chance_above"]) == (250, 50, 1.0)
    assert (out["year"]["readable"], out["year"]["rest"], out["year"]["chance_above"]) == (2, 2, 1.0)
    assert out["p"]["chance_above"] == 0.0  # larger samples, same effect: smaller p


def test_cases_says_none_for_a_side_with_no_findings(tmp_path: Path, capsys):
    """Every drawn finding readable: the rest of the draw is empty, so it has no median and no comparison."""
    path = tmp_path / "fred.csv"
    rows = [_row(effect_uid=f"fe{i}", n_o=str(n), year_o="2010") for i, n in enumerate((40, 60))]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fred.COLUMNS)
        w.writeheader()
        w.writerows(rows)
    cases = tmp_path / "cases.csv"
    with open(cases, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["case", "fred_effect_uid", "finding", "status"])
        w.writeheader()
        w.writerows({"case": f"P1-00{i}", "fred_effect_uid": f"fe{i}", "finding": f"a201{i}.f1", "status": "extracted"}
                    for i in range(2))
    draw = tmp_path / "sample.yaml"
    draw.write_text("findings:\n  - {effect_uid: fe0}\n  - {effect_uid: fe1}\n", encoding="utf-8")
    out = tmp_path / "sample.csv"
    assert cli.main(["cases", "--fred", str(path), "--cases", str(cases), "--out", str(out), "--draw", str(draw)]) == 0
    printed = capsys.readouterr().out
    assert "n: readable 50 (2), the rest none (0); chance higher none" in printed
