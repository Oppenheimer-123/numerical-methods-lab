"""Proof gates, four solver modes, and expression-driven regression cases."""

from fractions import Fraction
import json
import math
import os
import subprocess
import sys

import pytest

pytest.importorskip("sympy")

from root_finding.intelligent import Status, solve


@pytest.mark.parametrize(
    "source,interval,expected,method,bound",
    (
        ("x**2 - 2", (1, 2), math.sqrt(2), "qeb", 2),
        ("exp(x) - 2", (0, 1), math.log(2), "qeb", math.e),
        ("cos(x) - x", (0, 1), 0.7390851332151607, "qeb", 1),
        ("log(x) - 1", (1, 4), math.e, "bisection", 1),
        ("x**3", (-1, 2), 0, "bisection", 12),
    ),
)
def test_smooth_acceptance(source, interval, expected, method, bound):
    result = solve(source, interval, 1e-8)
    assert result.analysis.continuity.status == Status.PROVED
    assert result.analysis.differentiability.status == Status.PROVED
    assert result.analysis.unique_root.status == Status.PROVED
    assert result.analysis.lipschitz.status == Status.PROVED
    assert result.analysis.lipschitz.value == pytest.approx(bound, rel=1e-12)
    assert result.selected.algorithm == method
    assert result.converged and abs(result.root - expected) <= 1e-8


def test_abs_cusp_uses_bisection_and_preserves_restricted_uniqueness():
    result = solve("abs(x)-1", (0, 2))
    assert result.analysis.continuity.status == Status.PROVED
    assert result.analysis.differentiability.status == Status.DISPROVED
    assert result.analysis.unique_root.status == Status.PROVED
    assert result.analysis.lipschitz.status == Status.UNKNOWN
    assert result.second_derivative is None
    assert result.selected.algorithm == "bisection"
    assert result.converged and result.root == 1


def test_abs_away_from_cusp_has_classical_derivatives():
    result = solve("abs(t)-1", ("1/2", 2))
    assert str(result.variable) == "t"
    assert result.first_derivative == 1
    assert result.second_derivative == 0
    assert result.analysis.lipschitz.value == 0
    assert result.converged


@pytest.mark.parametrize("source,interval", (
    ("1/x", (-1, 1)), ("1/(x-0.27)", (-1, 1)),
    ("x/x", (-1, 1)), ("(x-1)/(x-1)", (0, 2)),
    ("log(x)-1", (0, 4)), ("log(-1)", (0, 1)),
))
def test_domain_counterexamples_are_rejected(source, interval):
    result = solve(source, interval)
    assert result.analysis.domain.status == Status.DISPROVED
    assert result.analysis.continuity.status == Status.DISPROVED
    assert result.reason == "continuity_disproved"
    assert result.selected is None


def test_pole_endpoints_are_opposite_and_still_rejected():
    result = solve("1/x", (-1, 1))
    assert result.analysis.opposite_signs.status == Status.PROVED
    assert [point.sign for point in result.analysis.endpoints] == [-1, 1]
    assert not result.runs


def test_unknown_continuity_refuses_to_solve():
    result = solve("log(1 + sin(x))", (-20, 20))
    assert result.analysis.continuity.status == Status.UNKNOWN
    assert result.reason == "continuity_unknown"
    assert not result.runs


def test_multiple_roots_and_nonmonotonicity_are_proved():
    result = solve("x**2-1", (-2, 2))
    assert result.analysis.monotonicity.status == Status.DISPROVED
    assert result.analysis.unique_root.status == Status.DISPROVED
    assert "2 distinct roots" in result.analysis.unique_root.basis
    assert result.reason == "bracket_disproved"


def test_rational_function_has_rigorous_curvature_bound():
    result = solve("1/x - 1/2", (1, 3), mode="qeb")
    assert result.analysis.lipschitz.exact_upper == 2
    assert result.selected.algorithm == "qeb"
    assert result.converged and abs(result.root - 2) <= 1e-8


def test_polynomial_certificate_at_tight_tolerance_and_observed_costs():
    result = solve("x**2-2", (1, 2), "1e-24", "certified")
    run = result.selected
    a, b = run.interval
    assert run.certified and run.converged
    assert a*a <= 2 <= b*b and run.error_bound <= Fraction(1, 10**24)
    assert run.n_f >= 2 and run.n_df == run.n_lipschitz == run.iterations


def test_certified_mode_does_not_claim_transcendental_certificate():
    result = solve("exp(x)-2", (0, 1), mode="certified")
    assert result.analysis.continuity.status == Status.PROVED
    assert result.reason == "unsupported_certification"
    assert result.runs == ()


def test_exact_endpoint_has_independent_zero_proof():
    result = solve("sin(x)", (0, 1))
    assert result.selected.reason == "exact_endpoint"
    assert result.selected.certified and result.selected.error_bound == 0
    assert result.selected.n_f == 0


def test_qeb_mode_falls_back_without_lipschitz():
    result = solve("abs(x)-1", (0, 2), mode="qeb")
    assert result.selected.algorithm == "bisection"
    assert not result.selected.certified


def test_comparison_has_actual_calls_enclosures_and_explanation():
    result = solve("x**2-2", (1, 2), mode="compare")
    assert [run.algorithm for run in result.runs] == ["bisection", "newton", "qeb"]
    assert all(run.n_f and run.elapsed_ns > 0 for run in result.runs)
    assert result.runs[1].interval is None
    assert result.envelopes and result.envelopes[0].lipschitz == 2
    assert all(run.converged for run in result.runs)


def test_comparison_newton_cannot_evaluate_outside_the_proved_interval():
    result = solve("x**3-1", (-0.9, 1.1), mode="compare")
    run = next(run for run in result.runs if run.algorithm == "newton")
    assert run.reason == "newton_left_proved_interval"
    assert not run.converged and run.n_f == 1 and run.n_df == 1


def test_decimal_bounds_round_inward_and_narrow_interval_is_rejected():
    result = solve("x-1", ("1", "1.00000000000000000001"), mode="auto")
    assert result.reason == "no_binary64_interval_or_tolerance"
    assert not result.runs
    result = solve("x**2-2", ("1.1", "1.9"))
    assert result.analysis.interval[0] >= Fraction("1.1")
    assert result.analysis.interval[1] <= Fraction("1.9")


@pytest.mark.parametrize("interval,tol", (
    ((2, 1), 1e-8), ((1, 2), 0), ((float("nan"), 2), 1e-8), ((1, 2), True),
))
def test_invalid_numeric_inputs(interval, tol):
    with pytest.raises(ValueError):
        solve("x**2-2", interval, tol)


def test_plain_cli_json_reports_a_domain_refusal():
    result = subprocess.run(
        [sys.executable, "-m", "root_finding.intelligent", "1/x", "-1", "1", "--json"],
        capture_output=True, text=True, check=True,
    )
    record = json.loads(result.stdout)
    assert record["reason"] == "continuity_disproved"
    assert record["proofs"]["continuity"]["status"] == "disproved"
    assert record["runs"] == []


def test_binary64_endpoints_must_match_the_proved_sign():
    formula = "x-1.00000000000000001"
    ordinary = solve(formula, (1, 2))
    assert ordinary.analysis.opposite_signs.status == Status.PROVED
    assert ordinary.reason == "endpoint_numeric_sign_mismatch"
    assert not ordinary.converged and ordinary.selected.root is None
    exact = solve(formula, (1, 2), "1e-20", "certified")
    assert exact.converged and exact.root == Fraction("1.00000000000000001")


def test_human_cli_output_works_in_gbk_console():
    response = subprocess.run(
        [sys.executable, "-m", "root_finding.intelligent", "cos(x)-x", "0", "1"],
        capture_output=True, check=True,
        env={**os.environ, "PYTHONIOENCODING": "gbk"},
    )
    printed = response.stdout.decode("gbk")
    assert "interval_tolerance" in printed and "Lipschitz" in printed


@pytest.mark.parametrize("mode", ("auto", "qeb", "compare"))
def test_rounded_zero_does_not_report_convergence(mode):
    result = solve("exp(x) - 1.0000000000000002", (0, "4.8e-16"), "1e-20", mode)
    expected = math.log1p(2e-16)
    assert result.runs
    for run in result.runs:
        assert abs(run.root - expected) > 1e-20
        assert not run.converged
        assert run.reason == "computed_zero_unverified"
        assert run.error_bound is None


def test_rounded_interior_signs_do_not_validate_wrong_bracket():
    result = solve("exp(x)-1-0.5*x", (-1e-8, 1.00000001e-8), 1e-20, "compare")
    for algorithm in ("bisection", "qeb"):
        run = next(run for run in result.runs if run.algorithm == algorithm)
        assert run.interval[0] > 0  # The mathematical root in this neighborhood is 0.
        assert not run.converged
        assert run.reason == "numeric_interval_unverified"
        assert run.error_bound is None


def test_exact_decimal_endpoint_root_survives_binary64_rounding():
    result = solve("x - 0.1", ("0.1", "0.2"))
    assert result.reason == "exact_endpoint"
    assert result.root == Fraction(1, 10)
    assert result.selected.certified


def test_exact_decimal_endpoint_pole_is_checked_before_rounding():
    result = solve("(x - 0.4)/(x - 0.3)", ("0.3", "0.5"))
    assert result.analysis.continuity.status == Status.DISPROVED
    assert result.reason == "continuity_disproved"
    assert not result.runs
