"""Regression and mathematical tests for QEB V1.0."""

import math
import random
from decimal import Decimal, localcontext
from fractions import Fraction as F

import pytest

from root_finding.qeb import (
    _envelope_components,
    _envelope_hull,
    _quadratic_nonnegative,
    _sqrt_bounds,
    qeb,
)


def square(x):
    return x * x - 2


def square_derivative(x):
    return 2 * x


def square_bound(a, b):
    return 2


def test_first_sqrt_two_step_matches_exact_formula_and_contains_boundary_root():
    result = qeb(square, 1, 2, df=square_derivative, lipschitz=square_bound, max_iter=1)
    lo, hi = result.interval
    with localcontext() as ctx:
        ctx.prec = 100
        lower_exact = Decimal(2).sqrt()
        upper_exact = 3 - Decimal(10).sqrt() / 2
        assert Decimal.from_float(lo) <= lower_exact < Decimal.from_float(hi)
        assert Decimal.from_float(hi) >= upper_exact
        assert lower_exact - Decimal.from_float(lo) < Decimal("1e-15")
        assert Decimal.from_float(hi) - upper_exact < Decimal("1e-15")
    assert result.history[1].half_interval == (1.0, 1.5)
    assert result.history[1].used_acceleration
    assert result.costs.n_f == 5
    assert result.costs.n_endpoint_f == 2
    assert result.costs.n_df == result.costs.n_lipschitz == 1
    assert result.reason == "max_iterations"


def test_sqrt_two_trace_has_nested_halves_and_a_correct_numerical_enclosure():
    result = qeb(square, 1, 2, df=square_derivative, lipschitz=square_bound)
    with localcontext() as ctx:
        ctx.prec = 100
        root = Decimal(2).sqrt()
        for prior, step in zip(result.history, result.history[1:]):
            old_left, old_right = prior.interval
            half_left, half_right = step.half_interval
            left, right = step.interval
            assert old_left <= half_left <= left <= right <= half_right <= old_right
            assert right - left <= (old_right - old_left) / 2 + math.ulp(
                (old_left + old_right) / 2
            )
            assert Decimal.from_float(left) <= root <= Decimal.from_float(right)
    assert result.converged
    assert result.reason == "interval_tolerance"
    assert 0 < result.error_bound <= 1e-12


@pytest.mark.parametrize(
    ("a", "b", "c", "expected"),
    [
        (0, 0, 1, [(F(-2), F(2))]),
        (0, 0, -1, []),
        (0, 2, -1, [(F(1, 2), F(2))]),
        (0, -2, -1, [(F(-2), F(-1, 2))]),
        (1, 0, 1, [(F(-2), F(2))]),
        (-1, 0, -1, []),
        (1, -2, 1, [(F(-2), F(2))]),
        (-1, 2, -1, [(F(1), F(1))]),
        (1, 0, -1, [(F(-2), F(-1)), (F(1), F(2))]),
        (-1, 0, 1, [(F(-1), F(1))]),
    ],
)
def test_quadratic_inequality_degeneracies_and_discriminants(a, b, c, expected):
    assert _quadratic_nonnegative(F(a), F(b), F(c), (F(-2), F(2))) == expected


def test_radical_bounds_are_directed_across_extreme_scales():
    for value in (F(2) ** -2149, F(13), F(5) ** 1023):
        lower, upper = _sqrt_bounds(value)
        assert lower * lower <= value <= upper * upper
        assert upper - lower < lower * F(1, 2**77)


def test_envelope_contains_both_disconnected_components():
    half = (F(0), F(4))
    components = _envelope_components(F(1), F(-3), F(2), F(0), half)
    assert len(components) == 2
    first, second = sorted(components)
    assert first[0] < F(1, 3) < first[1] < F(1) < second[0] < second[1]
    assert _envelope_hull(F(1), F(-3), F(2), F(0), half) == (
        first[0],
        F(4),
    )


def test_envelope_keeps_isolated_point_when_l_is_zero():
    half = (F(-1), F(0))
    assert _envelope_components(F(1), F(2), F(0), F(0), half) == [
        (F(-1, 2), F(-1, 2))
    ]


def test_linear_case_uses_valid_zero_bound():
    result = qeb(lambda x: 4 * x - 1, 0, 1, df=lambda x: 4, lipschitz=lambda *ab: 0)
    assert result.root == 0.25
    assert result.reason == "computed_zero"
    assert result.error_bound is None
    step = result.history[-1]
    assert step.reason == "enclosure_computed_zero"
    assert step.trial_interval == (0.25, 0.25)
    assert result.interval == step.half_interval == (0.0, 0.5)
    assert result.costs.n_accelerated == 0
    assert result.costs.n_fallback == 1
    assert result.costs.n_endpoint_f == 1


@pytest.mark.parametrize(("a", "b", "expected_calls"), [(1, 3, 1), (-1, 1, 2), (0, 2, 3)])
def test_computed_zeros_are_distinguished_from_certified_zeros(a, b, expected_calls):
    result = qeb(lambda x: x - 1, a, b)
    assert result.converged
    assert result.reason == "computed_zero"
    assert result.root == 1
    assert result.error_bound is None
    assert result.costs.n_f == expected_calls


def test_initial_width_stop_performs_no_midpoint_evaluation():
    result = qeb(square, 1, 2, atol=0.5)
    assert result.converged
    assert result.iterations == 0
    assert result.root == 1.5
    assert result.interval == (1, 2)
    assert result.error_bound == 0.5
    assert result.costs.n_f == 2


def test_zero_derivative_can_still_supply_quadratic_information():
    def f(x):
        return x**3 - 1

    result = qeb(f, -2, 2, df=lambda x: 3*x*x,
                 lipschitz=lambda u, v: 6 * max(abs(u), abs(v)), max_iter=1)
    assert result.root > 0
    assert result.interval[0] <= 1 <= result.interval[1]
    assert result.history[1].used_acceleration
    assert result.costs.n_df == 1


@pytest.mark.parametrize(
    ("df", "bound", "reason"),
    [
        (None, square_bound, "acceleration_unavailable"),
        (square_derivative, lambda *ab: None, "lipschitz_unavailable"),
        (lambda x: math.nan, square_bound, "invalid_derivative"),
        (square_derivative, lambda *ab: math.inf, "invalid_lipschitz"),
        (square_derivative, lambda *ab: -1, "invalid_lipschitz"),
        (lambda x: 0, lambda *ab: 0, "empty_envelope"),
        (square_derivative, lambda *ab: 0, "enclosure_sign_mismatch"),
    ],
)
def test_failures_use_the_entire_bisection_half(df, bound, reason):
    result = qeb(square, 1, 2, df=df, lipschitz=bound, max_iter=1)
    assert result.interval == (1, 1.5)
    assert result.history[1].interval == result.history[1].half_interval
    assert result.history[1].reason == reason
    assert result.costs.n_accelerated == 0
    assert result.costs.n_fallback == 1


def test_missing_bound_for_non_lipschitz_half_converges_by_bisection():
    def f(x):
        return x + x * math.sqrt(abs(x))

    result = qeb(f, -1, 2, df=lambda x: 1 + 1.5 * math.sqrt(abs(x)),
                 lipschitz=lambda *ab: None)
    assert result.converged
    assert result.interval[0] <= 0 <= result.interval[1]
    assert result.costs.n_lipschitz == result.costs.n_fallback == result.iterations


def test_local_bound_is_requested_only_on_the_bisection_half():
    requested = []

    def bound(u, v):
        requested.append((u, v))
        return 2

    result = qeb(square, 1, 2, df=square_derivative, lipschitz=bound, max_iter=1)
    assert requested == [result.history[1].half_interval] == [(1, 1.5)]


def test_odd_multiple_root_converges_without_a_simple_root_assumption():
    result = qeb(lambda x: x**3, -1, 2, df=lambda x: 3*x*x,
                 lipschitz=lambda u, v: 6 * max(abs(u), abs(v)))
    assert result.converged
    assert result.interval[0] <= 0 <= result.interval[1]


def test_one_accelerated_step_retains_all_roots_in_selected_half():
    def f(x):
        return (x - 1) * (x - 2) * (x - 3)

    result = qeb(f, 0, 8, df=lambda x: 3*x*x - 12*x + 11,
                 lipschitz=lambda u, v: 6*max(abs(u-2), abs(v-2)), max_iter=1)
    assert result.history[1].half_interval == (0, 4)
    assert all(result.interval[0] <= root <= result.interval[1] for root in (1, 2, 3))


@pytest.mark.parametrize("scale", [1e-250, 1e250, -1e100])
def test_function_scaling_preserves_sensible_bracket(scale):
    result = qeb(lambda x: scale * square(x), 1, 2,
                 df=lambda x: scale*square_derivative(x),
                 lipschitz=lambda *ab: 2 * abs(scale))
    assert result.converged
    assert result.interval[0] <= math.sqrt(2) <= result.interval[1]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"a": 2}, {"b": math.inf}, {"a": math.nan}, {"atol": 0}, {"atol": -1},
        {"atol": math.nan}, {"max_iter": True}, {"max_iter": 0}, {"max_iter": 1.5},
        {"df": 7}, {"lipschitz": 2},
    ],
)
def test_invalid_inputs_raise(kwargs):
    with pytest.raises(ValueError):
        qeb(square, **({"a": 1, "b": 2} | kwargs))


def test_rejects_same_sign_intervals_without_multiplying_tiny_function_values():
    with pytest.raises(ValueError, match="opposite signs"):
        qeb(lambda x: 1e-300, 0, 1)
    with pytest.raises(ValueError, match="opposite signs"):
        qeb(lambda x: x*x, -1, 1)


def test_nonfinite_initial_and_interior_values_differ():
    with pytest.raises(ValueError, match="finite"):
        qeb(lambda x: math.inf, -1, 1)
    result = qeb(lambda x: math.nan if x == 0 else x, -1, 1)
    assert not result.converged
    assert result.reason == "invalid_midpoint_value"
    assert result.interval == (-1, 1)


def test_tolerance_below_adjacent_spacing_reports_stagnation():
    lo = 1.0
    hi = math.nextafter(lo, math.inf)
    spacing = hi - lo
    result = qeb(lambda x: 2 * (x - lo) - spacing, lo, hi, atol=spacing/4)
    assert result.interval == (lo, hi)
    assert not result.converged
    assert result.reason == "stagnation"
    assert result.error_bound == spacing


def test_very_wide_interval_uses_finite_midpoint():
    result = qeb(lambda x: x, -1.7e308, 1.7e308)
    assert result.converged
    assert result.root == 0
    assert result.reason == "computed_zero"


def test_seeded_exact_arithmetic_samples_satisfy_first_step_model():
    rng = random.Random(1729)
    for _ in range(20):
        # Every quantity is dyadic and small enough for exact evaluation.
        root = rng.randint(257, 511) / 512
        curvature = rng.randint(1, 5) / 8

        def f(x):
            return (x-root)*(1+curvature*(x-root))

        def df(x):
            return 1+2*curvature*(x-root)

        result = qeb(f, 0, 1, df=df, lipschitz=lambda *ab: 2*curvature, max_iter=1)
        step = result.history[1]
        assert step.used_acceleration or step.reason == "enclosure_computed_zero"
        model = step.trial_interval or step.interval
        assert model[0] <= root <= model[1]
        assert step.interval[0] <= root <= step.interval[1]
        assert step.interval[1] - step.interval[0] <= 0.5




def test_underflowed_zero_does_not_report_a_position_error_bound():
    smallest = math.ulp(0.0)
    result = qeb(lambda x: smallest * square(x), 1, 2)
    assert result.converged
    assert result.root == 1.5
    assert result.reason == "computed_zero"
    assert result.error_bound is None
    assert result.interval == (1.0, 2.0)


def test_nonfinite_accelerated_endpoint_falls_back_without_losing_half():
    def f(x):
        return square(x) if x in (1.0, 1.5, 2.0) else math.inf

    result = qeb(f, 1, 2, df=square_derivative, lipschitz=square_bound, max_iter=1)
    assert result.interval == (1, 1.5)
    assert result.history[-1].reason == "invalid_enclosure_value"
    assert result.costs.n_endpoint_f == 1


def test_linear_model_keeps_small_offsets_at_large_coordinates():
    origin = float(2**53)
    result = qeb(lambda x: (x - origin) - 2, origin, origin + 16,
                 df=lambda x: 1, lipschitz=lambda *ab: 0, atol=0.25)
    assert result.root == origin + 2
    assert result.reason == "computed_zero"
    assert result.error_bound is None
    step = result.history[-1]
    assert step.trial_interval == (origin + 2, origin + 2)
    assert step.reason == "enclosure_computed_zero"
    assert result.interval == step.half_interval == (origin, origin + 8)
    assert result.costs.n_fallback == 1


def test_cubic_rounded_zero_rejects_a_trial_interval_without_the_real_root():
    def exact_f(x):
        value = F(x)
        return value**3 - 2*value + 2

    def f(x):
        # Explicitly round the cube to avoid relying on the system pow implementation.
        return float(F(x)**3) - 2*x + 2

    result = qeb(f, -3, 0, df=lambda x: 3*x*x - 2,
                 lipschitz=lambda u, v: 60 * max(abs(u), abs(v)))
    step = result.history[-1]
    assert result.converged and result.reason == "computed_zero"
    assert step.reason == "enclosure_computed_zero" and not step.used_acceleration
    assert step.trial_interval is not None
    assert result.interval == step.interval == step.half_interval
    assert f(result.root) == 0 < exact_f(result.root)
    assert result.error_bound is None
    assert result.costs.n_fallback == 1
    assert all(exact_f(x) > 0 for x in step.trial_interval)
    assert exact_f(result.interval[0]) < 0 < exact_f(result.interval[1])
