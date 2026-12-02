"""Independent numerical checks of the QEB experimental comparators."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from math import inf, nextafter, sqrt, ulp
from pathlib import Path

import pytest

pytest.importorskip("scipy", reason="Install the Chapter 01 QEB experiment requirements.")
from root_finding import newton


@pytest.fixture(scope="module")
def baselines():
    root = Path(__file__).resolve().parents[1]
    path = root / "chapters" / "01-root-finding" / "1.4-qeb" / "baselines.py"
    spec = spec_from_file_location("qeb_experiment_baselines", path)
    assert spec and spec.loader
    module = module_from_spec(spec)
    try:
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def quadratic(x):
    return x * x - 2


def derivative(x):
    return 2 * x


def derivative_range(a, b):
    return 2 * a, 2 * b


def constant_bound(a, b):
    return 2


@pytest.mark.parametrize(
    "method",
    ["bisection", "newton", "safeguarded_newton", "brent", "interval_newton", "average_slope"],
)
def test_reference_and_instrumentation(baselines, method):
    calls = []

    def tracked(x):
        calls.append(x)
        return quadratic(x)

    run = baselines.compare_method(
        method, tracked, 1, 2, df=derivative,
        derivative_range=derivative_range, lipschitz=constant_bound,
    )
    assert run.converged
    assert run.root == pytest.approx(sqrt(2), abs=1e-12)
    assert run.costs.n_f == len(calls)
    assert run.costs.n_endpoint_f <= run.costs.n_f
    if method in {"newton", "brent"}:
        assert run.interval is None
        assert run.error_bound is None
        assert all(row.interval is None for row in run.history)
    else:
        assert run.history[0].interval == (1, 2)
        for old, new in zip(run.history, run.history[1:]):
            assert old.interval[0] <= new.interval[0] <= new.interval[1] <= old.interval[1]
        assert run.error_bound <= 1e-12


@pytest.mark.parametrize(
    ("method", "expected", "width"),
    [
        ("bisection", (1, 1.5), 0.5),
        ("interval_newton", (1.375, 1.4375), 1 / 16),
        ("average_slope", (1.4, 10 / 7), 1 / 35),
    ],
)
def test_one_step_theory(baselines, method, expected, width):
    run = baselines.compare_method(
        method, quadratic, 1, 2, df=derivative,
        derivative_range=derivative_range, lipschitz=constant_bound, max_iter=1,
    )
    assert run.interval == pytest.approx(expected, rel=0, abs=1e-14)
    assert run.interval[1] - run.interval[0] == pytest.approx(width, rel=0, abs=1e-14)
    assert run.iterations == 1
    if method != "bisection":
        assert run.history[1].half_interval == (1, 1.5)
        assert run.costs.n_accelerated == 1
        assert run.costs.n_endpoint_f == 2
        assert run.costs.n_f == 5
    if method == "interval_newton":
        assert run.costs.n_derivative_range == 1
        assert run.costs.n_df == 0
    elif method == "average_slope":
        assert run.costs.n_lipschitz == run.costs.n_df == 1


def test_classical_newton_reproduces_existing_solver_and_cycle(baselines):
    def f(x):
        return x**3 - 2*x + 2

    def df(x):
        return 3*x*x - 2

    expected = newton(f, df, 0, max_iter=6)
    run = baselines.compare_method("newton", f, -3, 0, df=df, x0=0, max_iter=6)
    assert not run.converged
    assert run.reason == expected.reason
    assert [step.root for step in run.history] == [row.x for row in expected.history]
    assert [step.root for step in run.history] == [0, 1, 0, 1, 0, 1, 0]
    assert run.costs.n_f == 7
    assert run.costs.n_df == 6


def test_safeguarded_newton_counts_rejection_followed_by_midpoint_zero(baselines):
    run = baselines.compare_method(
        "safeguarded_newton", lambda x: x**3 - 1, 0, 2, df=lambda x: 3*x*x,
    )
    assert run.converged and run.root == 1
    assert run.costs.n_df == 1
    assert run.costs.n_fallback == 1
    assert run.costs.n_accelerated == 0
    assert run.costs.n_f == 3


def test_safeguarded_newton_contracts_bracket_by_at_least_one_quarter(baselines):
    run = baselines.compare_method(
        "safeguarded_newton", quadratic, 1, 2, df=derivative,
    )
    assert run.costs.n_accelerated > 0
    assert run.costs.n_fallback > 0
    for a, b in zip(run.history, run.history[1:]):
        a_lo, a_hi = a.interval
        b_lo, b_hi = b.interval
        assert b_hi - b_lo <= 0.75 * (a_hi - a_lo) + 2 * ulp(b_hi)


def test_interval_newton_bisects_when_derivative_range_crosses_zero(baselines):
    run = baselines.compare_method(
        "interval_newton", lambda x: x**3, -1, 2,
        derivative_range=lambda a, b: (0, max(3*a*a, 3*b*b)), max_iter=1,
    )
    assert run.interval == (-1, 0.5)
    assert run.costs.n_derivative_range == 1
    assert run.costs.n_fallback == 1
    assert run.costs.n_endpoint_f == 0


def test_average_slope_falls_back_when_bound_is_missing(baselines):
    run = baselines.compare_method(
        "average_slope", quadratic, 1, 2, df=derivative,
        lipschitz=lambda a, b: None, max_iter=1,
    )
    assert run.interval == (1, 1.5)
    assert run.costs.n_lipschitz == 1
    assert run.costs.n_fallback == 1
    assert run.costs.n_endpoint_f == 0


def test_brent_samples_actual_evaluations_and_has_no_brackets(baselines):
    run = baselines.compare_method("brent", quadratic, 1, 2)
    assert run.converged
    assert run.costs.n_df == run.costs.n_lipschitz == 0
    assert all(row.kind == "evaluation" for row in run.history)
    assert [row.costs.n_f for row in run.history] == list(range(1, run.costs.n_f + 1))


def test_brent_endpoint_zero_has_no_iterations(baselines):
    run = baselines.compare_method("brent", lambda x: x - 2, 1, 2)
    assert run.root == 2 and run.converged and run.iterations == 0
    assert run.costs.n_f == 2
    assert run.interval is None


@pytest.mark.parametrize(
    "method", ["bisection", "safeguarded_newton", "brent", "interval_newton", "average_slope"],
)
def test_bracketing_baselines_reject_same_sign_endpoints(baselines, method):
    with pytest.raises(ValueError, match="opposite signs"):
        baselines.compare_method(method, quadratic, 3, 4)


def test_bisection_stops_at_binary64_spacing_without_claiming_convergence(baselines):
    a = 1.0
    b = nextafter(a, inf)
    gap = b - a
    run = baselines.compare_method("bisection", lambda x: 2*(x-a) - gap, a, b, atol=0)
    assert not run.converged
    assert run.reason == "floating_point_stagnation"
    assert run.interval == (a, b)
    assert run.costs.n_f == 2
