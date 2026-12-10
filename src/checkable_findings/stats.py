"""The arithmetic the checker needs, with no dependencies.

Papers report rounded numbers, so every check works with ranges: "t = 1.46"
means anything from 1.455 to 1.465. A reported value is consistent when the
range it allows overlaps the range the other numbers allow.

The tests cross-check these functions against scipy.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


def _beta_fraction(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 500):
        m2 = 2 * m
        for aa in (
            m * (b - m) * x / ((qam + m2) * (a + m2)),
            -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)),
        ):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            step = d * c
            h *= step
        if abs(step - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_front = (
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(log_front) * _beta_fraction(a, b, x) / a
    return 1.0 - math.exp(log_front) * _beta_fraction(b, a, 1.0 - x) / b


def p_from_t(t: float, df: float) -> float:
    """Two-tailed p for a t statistic."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def p_from_f(f: float, df1: float, df2: float) -> float:
    """Upper-tail p for an F statistic."""
    if f <= 0:
        return 1.0
    return betainc(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * f))


def p_from_r(r: float, df: float) -> float:
    """Two-tailed p for a correlation, via its t statistic."""
    if abs(r) >= 1:
        return 0.0
    return p_from_t(r * math.sqrt(df / (1 - r * r)), df)


def d_from_means(m1: float, sd1: float, n1: int, m2: float, sd2: float, n2: int) -> float:
    """Cohen's d with a pooled standard deviation."""
    pooled = math.sqrt(((n1 - 1) * sd1**2 + (n2 - 1) * sd2**2) / (n1 + n2 - 2))
    return (m1 - m2) / pooled


def d_from_t(t: float, n1: int, n2: int) -> float:
    """Cohen's d implied by an independent-samples t statistic."""
    return t * math.sqrt(1 / n1 + 1 / n2)


def se_of_d(d: float, n1: int, n2: int) -> float:
    """Approximate standard error of Cohen's d."""
    return math.sqrt((n1 + n2) / (n1 * n2) + d * d / (2 * (n1 + n2)))


def interval_of_d(d: float, n1: int, n2: int) -> tuple[float, float]:
    """Approximate 95% interval for Cohen's d."""
    se = se_of_d(d, n1, n2)
    return (d - 1.96 * se, d + 1.96 * se)


@dataclass(frozen=True)
class Reported:
    """A number as a paper printed it: its value, how it was rounded, and any < or >."""

    value: float
    decimals: int
    relation: str = "="

    @classmethod
    def parse(cls, text: str | float) -> Reported:
        s = str(text).strip().replace(" ", "").replace("−", "-")
        relation = "="
        for sign in ("<=", ">=", "<", ">", "="):
            if s.startswith(sign):
                relation, s = sign[0], s[len(sign) :]
                break
        try:
            number = Decimal(s)
        except InvalidOperation as error:
            raise ValueError(f"not a number: {text!r}") from error
        exponent = number.as_tuple().exponent
        decimals = max(0, -exponent) if isinstance(exponent, int) else 0
        return cls(float(number), decimals, relation)

    def bounds(self) -> tuple[float, float]:
        """The range of true values this printed number allows."""
        if self.relation == "<":
            return (-math.inf, self.value)
        if self.relation == ">":
            return (self.value, math.inf)
        half = 0.5 * 10.0**-self.decimals
        return (self.value - half, self.value + half)

    def __str__(self) -> str:
        prefix = "" if self.relation == "=" else self.relation
        return f"{prefix}{self.value:.{self.decimals}f}"


def overlaps(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


def p_bounds(kind: str, statistic: Reported, df: list[int]) -> tuple[float, float]:
    """The range of p values a rounded test statistic allows."""
    lo, hi = statistic.bounds()
    if kind == "t":
        ends = [p_from_t(abs(v), df[0]) for v in (lo, hi)]
        if lo <= 0 <= hi:
            ends.append(1.0)
    elif kind == "F":
        ends = [p_from_f(max(v, 0.0), df[0], df[1]) for v in (lo, hi)]
    elif kind == "r":
        ends = [p_from_r(max(min(v, 0.999999), -0.999999), df[0]) for v in (lo, hi)]
        if lo <= 0 <= hi:
            ends.append(1.0)
    else:
        raise ValueError(f"unknown test kind {kind!r}")
    return (min(ends), max(ends))


def p_reported_bounds(p: Reported) -> tuple[float, float]:
    lo, hi = p.bounds()
    return (max(lo, 0.0), min(hi, 1.0))


def d_bounds_from_means(
    m1: Reported, sd1: Reported, n1: int, m2: Reported, sd2: Reported, n2: int
) -> tuple[float, float]:
    """The range of d values that rounded means and SDs allow."""
    values = [
        d_from_means(a, max(s, 1e-12), n1, b, max(t, 1e-12), n2)
        for a, s, b, t in itertools.product(m1.bounds(), sd1.bounds(), m2.bounds(), sd2.bounds())
    ]
    return (min(values), max(values))


def d_bounds_from_t(t: Reported, n1: int, n2: int) -> tuple[float, float]:
    lo, hi = t.bounds()
    ends = sorted(abs(d_from_t(v, n1, n2)) for v in (lo, hi))
    return (0.0 if lo <= 0 <= hi else ends[0], ends[1])


def p_from_z(z: float) -> float:
    """Two-sided p for a normal z."""
    return math.erfc(abs(z) / math.sqrt(2))


def t_quantile(q: float, df: float) -> float:
    """The t value with probability q below it (q > 0.5), by bisection on p_from_t."""
    target = 2 * (1 - q)  # two-sided p at that t
    lo, hi = 0.0, 1.0
    while p_from_t(hi, df) > target:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if p_from_t(mid, df) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
