"""Exercise the public registry and the root experiment service."""

from dataclasses import replace
from fractions import Fraction
import math
from pathlib import Path

import pytest

pytest.importorskip("sympy")

from numerical_lab import root_finding as service
from numerical_lab.registry import AlgorithmRegistry, AlgorithmSpec
from numerical_lab.root_finding import ROOT_METHODS, RootProblem, run_root_experiment
from root_finding.intelligent import Status


@pytest.mark.parametrize(("expression", "interval", "root", "algorithm"), (
    ("x**2-2", (1, 2), math.sqrt(2), "qeb"),
    ("exp(x)-2", (0, 1), math.log(2), "qeb"),
    ("cos(x)-x", (0, 1), 0.7390851332151607, "qeb"),
    ("log(x)-1", (1, 4), math.e, "bisection"),
    ("x**3", (-1, 2), 0, "bisection"),
    ("abs(x)-1", (0, 2), 1, "bisection"),
    ("1/x", (-1, 1), None, None),
))
def test_existing_study_end_to_end(expression, interval, root, algorithm):
    experiment = run_root_experiment(RootProblem(expression, *interval))
    result = experiment.result
    if root is None:
        assert result.reason == "continuity_disproved"
        assert not result.runs and not experiment.timing_samples_ns
        assert experiment.existence.status is Status.UNKNOWN
    else:
        assert result.converged
        assert abs(float(result.root) - root) <= 1e-8
        assert result.selected.algorithm == algorithm
        assert experiment.existence.status is Status.PROVED


def test_registry_exposes_supported_routes_but_no_future_study():
    assert set(ROOT_METHODS) == {"auto", "qeb", "bisection", "newton", "compare", "certified"}
    assert ROOT_METHODS["qeb"].derivative_for_acceleration
    assert not ROOT_METHODS["qeb"].requires_derivative
    assert ROOT_METHODS["newton"].requires_derivative
    assert not ROOT_METHODS["newton"].supports_bracket
    assert ROOT_METHODS["certified"].supports_certification
    root = Path(__file__).resolve().parent.parent
    assert all((root / item.theory_path.partition("#")[0]).is_file() for item in ROOT_METHODS.values())
    with pytest.raises(TypeError):
        ROOT_METHODS["other"] = ROOT_METHODS["auto"]


def test_registry_can_add_a_distinct_problem_without_touching_root_finding():
    registry = AlgorithmRegistry()
    probe = AlgorithmSpec("test-adapter", "Test adapter", "test-domain", "0",
                          lambda vector: {"dimension": len(vector)})
    registry.register(probe)
    assert registry.get("test-adapter").solver((1, 2)) == {"dimension": 2}
    assert registry.get("unknown") is None
    with pytest.raises(ValueError, match="already registered"):
        registry.register(probe)
    assert "test-adapter" not in ROOT_METHODS


def test_compare_uses_requested_methods_and_real_timing_repetitions(monkeypatch):
    original = ROOT_METHODS["compare"]
    executions = []

    def observe(*args, **kwargs):
        trial = original.solver(*args, **kwargs)
        executions.append(trial)
        return trial

    monkeypatch.setattr(service, "ROOT_METHODS", {**ROOT_METHODS, "compare": replace(original, solver=observe)})
    experiment = run_root_experiment(RootProblem("x**2-2", 1, 2), "compare", ("qeb", "bisection"), 3)
    assert len(executions) == experiment.repeats == 3
    assert experiment.result is executions[0]
    assert experiment.methods == ("qeb", "bisection")
    assert [run.algorithm for run in experiment.result.runs] == ["qeb", "bisection"]
    assert experiment.analysis_samples_ns == tuple(value.analysis_ns for value in executions)
    assert experiment.timing_samples_ns["qeb"] == tuple(value.runs[0].elapsed_ns for value in executions)
    assert all(sample > 0 for times in experiment.timing_samples_ns.values() for sample in times)
    assert experiment.elapsed_ns >= sum(experiment.analysis_samples_ns)


def test_newton_start_is_used_and_point_has_no_bracket():
    result = run_root_experiment(RootProblem("x**2-2", 1, 2, initial_guess="1.25"), "newton").result
    assert result.selected.history[0].estimate == 1.25
    assert result.converged and result.selected.algorithm == "newton"
    assert result.selected.interval is None
    assert result.selected.error_bound is None
    assert not result.selected.certified
    with pytest.raises(ValueError, match="inside the requested interval"):
        run_root_experiment(RootProblem("x**2-2", 1, 2, initial_guess=3), "newton")
    with pytest.raises(ValueError, match="binary64 analysis interval"):
        run_root_experiment(RootProblem("x-0.5", "0.1", 1, initial_guess="0.1"), "newton")


def test_direct_bisection_and_ineligible_methods_are_explained():
    bisection = run_root_experiment(RootProblem("x**2-2", 1, 2), "bisection")
    assert bisection.result.selected.algorithm == "bisection"
    cusp = RootProblem("abs(x)-1", 0, 2)
    newton = run_root_experiment(cusp, "newton")
    assert newton.result.reason == "newton_unavailable"
    compare = run_root_experiment(cusp, "compare", ("qeb", "newton"))
    assert compare.result.reason == "no_eligible_methods"
    assert len(compare.result.skipped) == 2 and not compare.result.runs


@pytest.mark.parametrize(("mode", "methods", "repeats"), (
    ("other", (), 1),
    ("auto", ("qeb", "newton"), 1),
    ("compare", ("qeb",), 1),
    ("compare", ("qeb", "qeb"), 1),
    ("compare", ("qeb", "certified"), 1),
    ("auto", (), True),
    ("auto", (), 21),
))
def test_service_rejects_invalid_parameters(mode, methods, repeats):
    with pytest.raises(ValueError):
        run_root_experiment(RootProblem("x", -1, 1), mode, methods, repeats)


@pytest.mark.parametrize("problem", (
    RootProblem("x", 1, -1),
    RootProblem("x", -1, "inf"),
    RootProblem("x", -1, 1, "0"),
    RootProblem("x", -1, 1, max_iter=0),
    RootProblem("x", -1, 1, reference_root="NaN"),
    RootProblem("abs(x) + y", -1, 1),
    RootProblem("math.sin(x)", -1, 1),
    RootProblem("x**99999", -1, 1),
))
def test_invalid_input_fails_without_evaluation(problem):
    with pytest.raises(ValueError):
        run_root_experiment(problem)


def test_certification_and_exact_decimal_endpoint_keep_exact_values():
    run = run_root_experiment(RootProblem("x**2-2", 1, 2, "1e-25"), "certified").result.selected
    assert run.certified and run.converged
    assert isinstance(run.error_bound, Fraction)
    assert run.interval[0]**2 <= 2 <= run.interval[1]**2
    assert run.error_bound <= Fraction("1e-25")
    decimal = run_root_experiment(RootProblem("x-0.1", "0.1", "0.5")).result.selected
    assert decimal.root == Fraction("0.1") and decimal.reason == "exact_endpoint"
    unavailable = run_root_experiment(RootProblem("exp(x)-2", 0, 1), "certified")
    assert unavailable.result.reason == "unsupported_certification"
    assert not unavailable.result.runs


def test_proved_reference_and_polynomial_existence_are_independent_of_run():
    verified = run_root_experiment(RootProblem("x**3", -1, 2, reference_root="0"))
    assert verified.reference_root == 0
    wrong = run_root_experiment(RootProblem("x**3", -1, 2, reference_root="0.1"))
    assert wrong.reference_root is None and "nonzero" in wrong.reference_note
    multiple = run_root_experiment(RootProblem("x**2-1", -2, 2))
    assert multiple.existence.status is Status.PROVED
    assert multiple.result.analysis.unique_root.status is Status.DISPROVED
    assert not multiple.result.runs
    absent = run_root_experiment(RootProblem("x**2+1", -2, 2))
    assert absent.existence.status is Status.DISPROVED


def test_float_false_zero_and_wrong_terminal_bracket_guards_are_preserved():
    zero = run_root_experiment(RootProblem("exp(x)-1.0000000000000002", 0, "4.8e-16", "1e-20"))
    assert zero.result.selected.reason == "computed_zero_unverified"
    wrong = run_root_experiment(RootProblem("exp(x)-1-0.5*x", -1e-8, 1.00000001e-8, "1e-20"), "bisection")
    assert wrong.result.selected.reason == "numeric_interval_unverified"
    for experiment in (zero, wrong):
        assert not experiment.result.converged
        assert experiment.result.selected.error_bound is None
