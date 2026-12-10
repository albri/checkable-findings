import math

import pytest

from checkable_findings import stats
from checkable_findings.stats import Reported

scipy_stats = pytest.importorskip("scipy.stats")


@pytest.mark.parametrize("t", [0.0, 0.19, 1.46, 1.97, 2.42, 6.85, 11.94])
@pytest.mark.parametrize("df", [5, 30, 198, 2000])
def test_p_from_t_matches_scipy(t, df):
    assert stats.p_from_t(t, df) == pytest.approx(2 * scipy_stats.t.sf(t, df), rel=1e-9, abs=1e-14)


@pytest.mark.parametrize("f", [0.08, 0.58, 0.86, 2.13, 762.82])
@pytest.mark.parametrize("df", [(1, 196), (4, 792), (2, 20), (10, 15)])
def test_p_from_f_matches_scipy(f, df):
    assert stats.p_from_f(f, *df) == pytest.approx(scipy_stats.f.sf(f, *df), rel=1e-9, abs=1e-14)


@pytest.mark.parametrize("r", [0.05, 0.3, 0.97])
def test_p_from_r_matches_scipy(r):
    df = 48
    expected = 2 * scipy_stats.t.sf(r * math.sqrt(df / (1 - r * r)), df)
    assert stats.p_from_r(r, df) == pytest.approx(expected, rel=1e-9, abs=1e-14)


def test_reported_keeps_rounding_and_relation():
    assert Reported.parse(".146") == Reported(0.146, 3, "=")
    assert Reported.parse("<.001") == Reported(0.001, 3, "<")
    assert Reported.parse("> .134").relation == ">"
    assert Reported.parse("0.80").decimals == 2
    assert Reported.parse("1.46").bounds() == pytest.approx((1.455, 1.465))
    assert Reported.parse("<.001").bounds()[1] == 0.001


def test_d_from_means_and_t_agree_for_equal_groups():
    d = stats.d_from_means(10.6, 4.3, 36, 8.2, 3.9, 36)
    t = d / math.sqrt(1 / 36 + 1 / 36)
    assert stats.d_from_t(t, 36, 36) == pytest.approx(d)


def test_d_bounds_cover_rounding():
    lo, hi = stats.d_bounds_from_means(
        Reported.parse(".39"), Reported.parse(".14"), 100, Reported.parse(".36"), Reported.parse(".13"), 100
    )
    assert lo < 0.22 < hi
    assert stats.d_bounds_from_t(Reported.parse("1.46"), 100, 100) == pytest.approx((0.2058, 0.2072), abs=1e-4)
