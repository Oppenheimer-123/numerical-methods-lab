"""Checks for the rational interval rules used by the intelligent solver."""

from fractions import Fraction as F
from math import nextafter

import pytest

sp = pytest.importorskip("sympy")

from root_finding.intelligent._bounds import BoundUnavailable, evaluate_interval, upper_float


x = sp.Symbol("x", real=True)


@pytest.mark.parametrize(
    ("expression", "domain", "expected"),
    [
        (x**2, (-2, 1), (0, 4)),
        (x**3, (-2, 1), (-8, 1)),
        (x**-2, (-2, -1), (F(1, 4), 1)),
        (1 / x, (-2, -1), (-1, F(-1, 2))),
        (sp.Abs(x), (-2, 1), (0, 2)),
        (sp.sign(x), (-2, 1), (-1, 1)),
        (sp.Rational("1.25") - x, (0, 2), (F(-3, 4), F(5, 4))),
        (sp.diff(x**2 - 2, x, 2), (1, 2), (2, 2)),
        (sp.diff(sp.log(x) - 1, x, 2), (1, 4), (-1, F(-1, 16))),
    ],
)
def test_algebraic_rules(expression, domain, expected):
    assert evaluate_interval(expression, x, domain) == expected


@pytest.mark.parametrize(
    ("expression", "domain", "message"),
    [
        (1 / x, (-1, 1), "denominator"),
        (sp.log(x), (0, 1), "positive"),
        (sp.sqrt(x), (1, 2), "Pow"),
        (sp.exp(x), (0, 1025), "exponential"),
        (x**129, (0, 1), "budget"),
        (x, (2, 1), "ordered"),
    ],
)
def test_unavailable_bounds_retain_a_reason(expression, domain, message):
    with pytest.raises(BoundUnavailable, match=message):
        evaluate_interval(expression, x, domain)


def test_exponential_ranges_and_constant_e():
    lower, upper = evaluate_interval(sp.exp(x) - 2, x, (0, 1))
    assert lower == -1
    assert F("0.71828") < upper < F("0.71829")
    e = evaluate_interval(sp.E, x, (0, 0))
    assert e[0] > F("2.71828") and e[1] < F("2.71829")
    e8 = evaluate_interval(sp.exp(x), x, (8, 8))
    em8 = evaluate_interval(sp.exp(x), x, (-8, -8))
    assert F("2980.95") < e8[0] <= e8[1] < F("2980.97")
    assert F("0.00033546") < em8[0] <= em8[1] < F("0.00033547")
    assert e8[0] * em8[0] <= 1 <= e8[1] * em8[1]


def test_logarithm_endpoints_and_power_of_two_reduction():
    lower, upper = evaluate_interval(sp.log(x) - 1, x, (1, 4))
    assert lower == -1
    assert F("0.38629") < upper < F("0.38630")
    negative = evaluate_interval(sp.log(x), x, (F(1, 8), F(1, 8)))
    assert F("-2.07945") < negative[0] <= negative[1] < F("-2.07944")


def test_cosine_bracket_sign_and_derivative_bound():
    f = sp.cos(x) - x
    assert evaluate_interval(f, x, (0, 0)) == (1, 1)
    left, right = evaluate_interval(f, x, (1, 1))
    assert F("-0.45970") < left <= right < F("-0.45969")
    left, right = evaluate_interval(sp.diff(f, x, 2), x, (0, 1))
    assert left == -1 and right < 0


def test_trigonometric_range_reduction_and_symmetry():
    sine = evaluate_interval(sp.sin(x), x, (2, 2))
    negative = evaluate_interval(sp.sin(x), x, (-2, -2))
    cosine = evaluate_interval(sp.cos(x), x, (2, 2))
    assert F("0.90929") < sine[0] <= sine[1] < F("0.90930")
    assert negative == (-sine[1], -sine[0])
    assert F("-0.41615") < cosine[0] <= cosine[1] < F("-0.41614")
    assert evaluate_interval(sp.sin(x), x, (0, 10)) == (-1, 1)
    assert evaluate_interval(sp.cos(x), x, (10**100, 10**100)) == (-1, 1)


def test_upper_float_is_outward_and_rejects_overflow():
    value = F(1, 10)
    assert F(upper_float(value)) >= value
    barely_larger = F(1) + F(1, 1 << 54)
    assert upper_float(barely_larger) == nextafter(1.0, 2.0)
    assert upper_float(F(1, 1 << 1075)) == nextafter(0.0, 1.0)
    with pytest.raises(BoundUnavailable, match="binary64"):
        upper_float(F(10**500))

