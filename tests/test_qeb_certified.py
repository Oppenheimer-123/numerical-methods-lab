"""Tests that verify enclosures using integer and rational arithmetic."""

from fractions import Fraction
from random import Random

import pytest

from root_finding.qeb_certified import qeb_polynomial


def test_coarse_outward_grid_remains_safe() -> None:
    result = qeb_polynomial((1, 0, -2), 1, 2, grid_bits=1, max_iter=1)
    lo, hi = result.interval
    assert lo**2 < 2 < hi**2 and hi - lo <= Fraction(1, 2)


def test_negative_simple_root_and_negative_leading_coefficient() -> None:
    result = qeb_polynomial((-1, 0, 2), -2, -1)
    lo, hi = result.interval
    assert result.converged and lo**2 >= 2 >= hi**2


def test_first_sqrt_two_step_covers_both_endpoints_of_exact_hull() -> None:
    result = qeb_polynomial((1, 0, -2), 1, 2, max_iter=1)
    lo, hi = result.interval
    assert result.history[-1].half_interval == (Fraction(1), Fraction(3, 2))
    assert lo**2 < 2
    assert (3 - hi)**2 <= Fraction(5, 2)
    assert abs(float(hi - lo) - 0.004647607542715) < 1e-15


def test_sqrt_two_at_sub_binary64_absolute_tolerance() -> None:
    tol = Fraction(1, 10**30)
    result = qeb_polynomial((1, 0, -2), 1, 2, atol=tol)
    lo, hi = result.interval
    assert result.converged and lo**2 <= 2 <= hi**2
    assert hi - lo <= 2 * tol
    assert result.root == (lo + hi) / 2
    for before, after in zip(result.history, result.history[1:]):
        a, b = before.interval
        u, v = after.interval
        assert a <= u <= v <= b and 2 * (v - u) <= b - a


def test_linear_case_returns_exact_nondyadic_rational() -> None:
    result = qeb_polynomial((3, -1), 0, 1)
    assert result.root == Fraction(1, 3) and result.error_bound == 0


def test_cubic_odd_multiple_root_is_certified() -> None:
    result = qeb_polynomial((1, 0, 0, 0), -1, 2, atol=Fraction(1, 10**18))
    assert result.converged and result.interval[0] <= 0 <= result.interval[1]


def test_certified_solver_rejects_inexact_data_and_same_sign() -> None:
    with pytest.raises(ValueError, match="Fraction"):
        qeb_polynomial((1, 0, -2), 1.0, 2)
    with pytest.raises(ValueError, match="opposite signs"):
        qeb_polynomial((1, -2, 1), 0, 2)


def test_seeded_polynomials_preserve_all_known_half_roots() -> None:
    rng = Random(20261201)
    population = tuple(Fraction(x, 19) for x in range(-52, 53))
    for _ in range(64):
        roots = rng.sample(population, rng.choice((1, 3, 5, 7)))
        coefficients = (rng.choice((-1, 1)),)
        for root in roots:
            terms = [Fraction(0)] * (len(coefficients) + 1)
            for index, coefficient in enumerate(coefficients):
                terms[index] += coefficient
                terms[index + 1] -= coefficient * root
            coefficients = tuple(terms)
        result = qeb_polynomial(
            coefficients, -3, 3, atol=Fraction(1, 10**22), grid_bits=rng.randrange(3, 110)
        )
        assert result.converged
        for prev, step in zip(result.history, result.history[1:]):
            a, b = prev.interval
            u, v = step.interval
            assert a <= u <= v <= b and 2*(v-u) <= b-a
            if step.reason == "exact_rational_root":
                assert u == v and u in roots
            elif step.half_interval is not None:
                left, right = step.half_interval
                assert all(u <= root <= v for root in roots if left <= root <= right)
