import math

import pytest

from numerical_lab.gradient_descent import MAX_ITERATIONS, classify, simulate, symmetric_steps, theoretical_state


@pytest.mark.parametrize(
    ("eta", "regime", "stability", "states"),
    [
        (0.25, "monotone", "asymptotically_stable", [2, 1, 0.5, 0.25]),
        (0.5, "one_step", "asymptotically_stable", [2, 0, 0, 0]),
        (0.75, "oscillatory_convergent", "asymptotically_stable", [2, -1, 0.5, -0.25]),
        (1, "persistent_oscillation", "stable", [2, -2, 2, -2]),
        (1.1, "oscillatory_divergent", "unstable", [2, -2.4, 2.88, -3.456]),
    ],
)
def test_five_regimes_and_analytic_states(eta, regime, stability, states):
    run = simulate(2, eta, 2, iterations=3)

    assert classify(2, eta) == run.regime == regime
    assert run.stability == stability
    assert [row.x for row in run.records] == pytest.approx(states)
    assert [theoretical_state(2, eta, 2, k) for k in range(4)] == pytest.approx(states)
    assert run.stop_reason == "iteration_limit"


def test_record_matches_actual_implemented_step():
    run = simulate(2.5, 0.18, -1.3, iterations=11)
    assert run.records[-1].delta is None

    for state, following in zip(run.records, run.records[1:]):
        assert state.gradient == run.a * state.x
        assert state.delta == -run.eta * state.gradient
        assert following.x == state.x + state.delta
        assert state.loss == pytest.approx(0.5 * run.a * state.x**2)
        assert state.error == abs(state.x)


def test_symmetric_steps_produce_distinct_states_with_equal_losses():
    steps = symmetric_steps(a=2, alpha=0.5)
    left, right = (simulate(2, eta, 2, iterations=8) for eta in steps)

    assert steps == (0.25, 0.75)
    assert left.contraction == right.contraction == 0.5
    for first, second in zip(left.records, right.records):
        assert first.x == (-1)**first.k * second.x
        assert first.loss == second.loss
        assert first.error == second.error


@pytest.mark.parametrize(
    ("eta", "x0", "horizon", "tol", "theory", "actual"),
    [
        (0.25, 2, 10, 0.5, 2, 2),
        (0.25, 2, 1, 0.5, 2, None),
        (0.5, 2, 10, 1e-8, 1, 1),
        (0.5, 2, 0, 1e-8, 1, None),
        (1.0, 2, 10, 1e-8, None, None),
        (1.1, 2, 10, 1e-8, None, None),
        (0.0, 2, 10, 1e-8, None, None),
        (0.0, 2, 10, 2.0, 0, 0),
        (1.1, 0, 10, 1e-8, 0, 0),
    ],
)
def test_first_tolerance_hit_is_separate_from_run_horizon(eta, x0, horizon, tol, theory, actual):
    run = simulate(2, eta, x0, horizon, tol)

    assert run.theoretical_iterations == theory
    assert run.actual_iterations == actual
    assert len(run.records) == horizon + 1
    if x0 == 0 or eta == 0:
        assert all(row.x == x0 for row in run.records)


def test_exact_threshold_and_rounded_first_hit_can_differ():
    run = simulate(1, 0.3, 2, 4, 1.4)

    assert run.records[1].x == 1.4
    assert run.actual_iterations == 1
    assert run.theoretical_iterations == 2


def test_no_heuristic_tolerance_band_at_stability_boundaries():
    assert classify(2, math.nextafter(0.5, 0)) == "monotone"
    assert classify(2, math.nextafter(0.5, 1)) == "oscillatory_convergent"
    assert classify(2, math.nextafter(1.0, 0)) == "oscillatory_convergent"
    assert classify(2, math.nextafter(1.0, 2)) == "oscillatory_divergent"
    tiny_step = simulate(1, math.ulp(0.0), 1.0, iterations=2, tolerance=0.5)
    assert tiny_step.exact_multiplier < 1
    assert tiny_step.stability == "asymptotically_stable"
    assert tiny_step.actual_iterations is None
    assert tiny_step.theoretical_iterations > 10**300


def test_nonfinite_diagnostics_stop_without_emitting_infinity():
    run = simulate(1e308, 1e308, 10, 2)
    state = run.records[0]

    assert run.stability == "unstable"
    assert run.stop_reason == "nonfinite"
    assert run.multiplier is run.contraction is None
    assert [row.x for row in run.records] == [10]
    assert state.gradient is state.delta is state.loss is None
    assert theoretical_state(1e308, 1e308, 10, 2) is None


def test_update_overflow_stops_with_finite_objective_and_gradient():
    run = simulate(2, 1e308, 2, 2)

    assert run.stop_reason == "nonfinite"
    assert len(run.records) == 1
    assert run.records[0].gradient == run.records[0].loss == 4
    assert run.records[0].delta is None


def test_extreme_finite_objective_does_not_overflow_intermediate_square():
    run = simulate(1e-308, 1, 1e200, iterations=0)

    assert run.stop_reason == "iteration_limit"
    assert run.records[0].loss == pytest.approx(5e91)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"a": 0}, "must be positive"),
        ({"eta": -0.25}, "must be nonnegative"),
        ({"x0": math.nan}, "finite real number"),
        ({"a": math.inf}, "finite real number"),
        ({"eta": True}, "finite real number"),
        ({"tolerance": 0}, "tolerance must be positive"),
        ({"iterations": MAX_ITERATIONS + 1}, "iteration count"),
    ],
)
def test_invalid_input(overrides, message):
    arguments = {"a": 2, "eta": 0.25, "x0": 2}
    arguments.update(overrides)

    with pytest.raises(ValueError, match=message):
        simulate(**arguments)


def test_unrepresentable_pair_is_not_reported_symmetric():
    with pytest.raises(ValueError, match="cannot be represented"):
        symmetric_steps(1, math.ulp(0.0))
