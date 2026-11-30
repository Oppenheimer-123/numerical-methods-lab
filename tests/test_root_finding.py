"""Check numerical results, stopping rules, and representative edge cases."""

from dataclasses import FrozenInstanceError
from math import exp, inf, nan, nextafter, sqrt, ulp

import pytest

from root_finding import bisection, newton


def square_equation(x: float) -> float:
    return x * x - 2.0


def square_derivative(x: float) -> float:
    return 2.0 * x


def test_bisection_converges_and_tracks_error_bounds() -> None:
    result = bisection(square_equation, 1.0, 2.0)
    reference = sqrt(2.0)
    assert result.converged
    assert result.reason == "interval_tolerance"
    assert result.root == result.history[-1].x
    assert result.iterations == 40
    assert [step.iteration for step in result.history] == list(range(1, 41))
    for step in result.history:
        assert step.error_bound == 2.0 ** (-step.iteration)
        assert abs(step.x - reference) <= step.error_bound + ulp(reference)


@pytest.mark.parametrize("root", [1.0, 1.5, 2.0])
def test_bisection_handles_computed_zeros(root: float) -> None:
    result = bisection(lambda x: x - root, 1.0, 2.0)
    assert result.converged
    assert result.reason == "exact_root"
    assert result.root == root
    assert result.iterations == (1 if root == 1.5 else 0)


def test_bisection_handles_a_bracket_with_overflowing_width() -> None:
    result = bisection(lambda x: x, -1e308, 1e308)
    assert result.converged
    assert result.root == 0.0
    assert result.history[0].error_bound == 1e308


def test_bisection_rejects_same_sign_even_if_product_would_underflow() -> None:
    with pytest.raises(ValueError, match="opposite signs"):
        bisection(lambda x: 1e-300, 0.0, 1.0)


def test_bisection_reports_rounding_stagnation() -> None:
    left = 1.0
    right = nextafter(left, inf)
    spacing = right - left
    result = bisection(
        lambda x: 2.0 * (x - left) - spacing, left, right, atol=0.0
    )
    assert not result.converged
    assert result.reason == "stagnation"
    assert result.history[-1].error_bound == spacing


def test_bisection_returns_last_midpoint_on_iteration_cap() -> None:
    result = bisection(square_equation, 1.0, 2.0, max_iter=1)
    assert not result.converged
    assert result.reason == "max_iterations"
    assert result.root == 1.5
    assert result.iterations == 1


def test_newton_converges_with_local_quadratic_error_reduction() -> None:
    result = newton(square_equation, square_derivative, 1.5)
    reference = sqrt(2.0)
    errors = [abs(step.x - reference) for step in result.history]
    assert result.converged
    assert result.reason in {"exact_root", "step_and_residual_tolerance"}
    assert result.root == pytest.approx(reference, rel=0, abs=1e-14)
    assert result.history[0].iteration == 0
    assert result.iterations == len(result.history) - 1
    assert all(step.error_bound is None for step in result.history)
    for k in (1, 2):
        assert errors[k + 1] / errors[k] ** 2 == pytest.approx(
            1.0 / (2.0 * reference), rel=0.01
        )


def test_newton_accepts_an_initial_zero_with_zero_derivative() -> None:
    result = newton(lambda x: x**2, lambda x: 2.0 * x, 0.0)
    assert result.converged
    assert result.reason == "exact_root"
    assert result.root == 0.0
    assert result.iterations == 0


def test_newton_stops_at_zero_derivative_with_nonzero_residual() -> None:
    result = newton(square_equation, square_derivative, 0.0)
    assert not result.converged
    assert result.reason == "zero_derivative"
    assert result.iterations == 0


def test_newton_requires_small_residual_even_after_a_small_step() -> None:
    result = newton(
        lambda x: exp(x / 1e-9) + 1.0,
        lambda x: exp(x / 1e-9) / 1e-9,
        0.0,
        atol=1e-8,
        max_iter=1,
    )
    assert not result.converged
    assert result.reason == "max_iterations"
    assert abs(result.root) < 1e-8
    assert result.history[-1].fx > 1.0


def test_newton_reports_a_nonfinite_step() -> None:
    result = newton(lambda x: 1.0, lambda x: 5e-324, 0.0)
    assert not result.converged
    assert result.reason == "nonfinite_step"
    assert result.iterations == 0


def test_newton_reports_rounding_stagnation() -> None:
    x0 = float(2**53)
    result = newton(lambda x: (x - x0) + 0.25, lambda x: 1.0, x0)
    assert not result.converged
    assert result.reason == "stagnation"
    assert result.iterations == 0


@pytest.mark.parametrize("a,b", [(2.0, 1.0), (1.0, 1.0), (nan, 2.0)])
def test_bisection_rejects_invalid_endpoints(a: float, b: float) -> None:
    with pytest.raises(ValueError):
        bisection(square_equation, a, b)


@pytest.mark.parametrize(
    "options",
    [{"atol": -1.0}, {"rtol": inf}, {"max_iter": 0}, {"max_iter": 1.5}, {"max_iter": True}],
)
def test_solvers_reject_invalid_options(options: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        bisection(square_equation, 1.0, 2.0, **options)
    with pytest.raises(ValueError):
        newton(square_equation, square_derivative, 1.5, **options)


def test_newton_rejects_nonfinite_inputs() -> None:
    with pytest.raises(ValueError, match="x0"):
        newton(square_equation, square_derivative, inf)
    with pytest.raises(ValueError, match="ftol"):
        newton(square_equation, square_derivative, 1.5, ftol=nan)


def test_nonfinite_function_values_raise_value_error() -> None:
    with pytest.raises(ValueError, match=r"f\(x\)"):
        bisection(lambda x: nan if x == 0.5 else x - 0.5, 0.0, 1.0)
    with pytest.raises(ValueError, match=r"df\(x\)"):
        newton(square_equation, lambda x: inf, 1.0)
    with pytest.raises(ValueError, match=r"f\(x\)"):
        newton(lambda x: nan, square_derivative, 1.0)


def test_results_and_steps_are_immutable() -> None:
    result = bisection(square_equation, 1.0, 2.0, max_iter=1)
    assert isinstance(result.history, tuple)
    with pytest.raises(FrozenInstanceError):
        setattr(result, "root", 0.0)
    with pytest.raises(FrozenInstanceError):
        setattr(result.history[0], "x", 0.0)


def test_bisection_accepts_a_relative_interval_tolerance() -> None:
    rtol = 0.01
    result = bisection(lambda x: x * x - 2000.0, 32.0, 64.0, atol=0.0, rtol=rtol)
    assert result.converged
    assert result.reason == "interval_tolerance"
    final, previous = result.history[-1], result.history[-2]
    assert final.error_bound is not None
    assert previous.error_bound is not None
    assert final.error_bound <= rtol * abs(final.x)
    assert previous.error_bound > rtol * abs(previous.x)


def test_newton_requires_a_small_step_even_after_a_small_residual() -> None:
    result = newton(
        lambda x: 1e-10 * square_equation(x),
        lambda x: 1e-10 * square_derivative(x),
        1.5,
        ftol=1e-12,
        max_iter=1,
    )
    assert not result.converged
    assert result.reason == "max_iterations"
    assert abs(result.history[-1].fx) <= 1e-12
    assert abs(result.history[-1].x - result.history[0].x) > 1e-12
