"""Interactive plots use solver records and preserve scientific limitations."""

from dataclasses import replace
from fractions import Fraction
from math import isfinite

import pytest

pytest.importorskip("plotly")
pytest.importorskip("sympy")

from numerical_lab.visualization import (
    convergence_figure,
    cost_figure,
    envelope_figure,
    function_figure,
)
from root_finding.intelligent import solve


@pytest.fixture(scope="module")
def comparison():
    return solve("x**2 - 2", (1, 2), mode="compare")


@pytest.mark.parametrize("formula", ("1/x", "x/x", "log(x)"))
def test_function_plot_omitted_if_domain_is_not_continuous(formula):
    result = solve(formula, (-1, 1))
    assert function_figure(result) is None
    assert envelope_figure(result, 0) is None


def test_function_plot_uses_true_geometry_and_localized_labels(comparison):
    figure = function_figure(comparison, language="zh-CN", dark=True)
    assert figure.layout.yaxis.title.text == "函数值"
    curve, *estimates = figure.data
    assert curve.connectgaps is False
    assert [curve.x[0], curve.x[-1]] == list(comparison.analysis.interval)
    index = list(curve.x).index(1.5)
    assert curve.y[index] == comparison.function(1.5)
    assert [trace.x[0] for trace in estimates] == [run.root for run in comparison.runs]
    by_name = {shape.name: shape for shape in figure.layout.shapes if shape.name}
    assert "分析区间" in by_name
    qeb_shape = by_name["QEB · 最终区间"]
    assert (qeb_shape.x0, qeb_shape.x1) == comparison.runs[-1].interval
    assert figure.layout.plot_bgcolor != function_figure(comparison).layout.plot_bgcolor


def test_nonfinite_evaluations_leave_gaps():
    result = solve("exp(800*x)-2", (0, 1))
    curve = function_figure(result).data[0]
    assert None in curve.y
    assert any(y is not None and isfinite(y) for y in curve.y)
    assert curve.connectgaps is False


def test_function_plot_does_not_call_unverified_position_a_root():
    result = solve("exp(x)-1-0.5*x", (-1e-8, 1.00000001e-8), 1e-20)
    assert result.reason == "numeric_interval_unverified"
    figure = function_figure(result)
    assert any("last estimate" in trace.name for trace in figure.data)
    assert any("unverified interval" in (shape.name or "") for shape in figure.layout.shapes)


def test_each_replayed_envelope_is_tied_to_the_actual_iteration(comparison):
    assert len(comparison.envelopes) >= 2
    for index, actual in enumerate(comparison.envelopes):
        figure = envelope_figure(comparison, index)
        shapes = {shape.name: shape for shape in figure.layout.shapes if shape.name}
        half = shapes["Retained half"]
        assert (half.x0, half.x1) == actual.half
        compressed = shapes["QEB interval"]
        assert (compressed.x0, compressed.x1) == actual.interval
        lower, upper, tangent, curve = figure.data
        assert tangent.name == "Newton tangent"
        assert (lower.x[0], lower.x[-1]) == actual.half
        for x, lo, hi, linear in zip(lower.x, lower.y, upper.y, tangent.y, strict=True):
            assert linear == pytest.approx(actual.value + actual.derivative * (x - actual.center))
            assert lo <= linear <= hi
        assert curve.x[0] <= half.x0 <= half.x1 <= curve.x[-1]
    assert envelope_figure(comparison, -1) is None
    assert envelope_figure(comparison, len(comparison.envelopes)) is None


def test_width_history_preserves_algorithm_specific_availability(comparison):
    figure = convergence_figure(comparison, metric="width")
    runs = {run.algorithm: run for run in comparison.runs}
    traces = {trace.name.lower(): trace for trace in figure.data}
    assert figure.layout.yaxis.type == "log"
    assert set(traces) == {"bisection", "qeb"}
    for identifier, trace in traces.items():
        assert tuple(trace.x) == tuple(item.iteration for item in runs[identifier].history)
        assert tuple(trace.y) == tuple(item.interval[1] - item.interval[0] for item in runs[identifier].history)


def test_reference_error_uses_supplied_number_and_never_a_surrogate(comparison):
    assert convergence_figure(comparison, metric="reference_error") is None
    reference = Fraction("1.414213562373095048801688724")
    figure = convergence_figure(comparison, metric="reference_error", reference_root=reference)
    assert "supplied reference" in figure.layout.yaxis.title.text
    assert tuple(figure.data[0].y) == tuple(
        float(abs(Fraction(point.estimate) - reference)) for point in comparison.runs[0].history
    )


def test_width_order_is_one_for_classical_bisection(comparison):
    figure = convergence_figure(comparison, metric="width_order")
    assert figure.layout.yaxis.type is None
    bisection = next(trace for trace in figure.data if trace.name == "Bisection")
    assert list(bisection.y[:2]) == [None, None]
    assert bisection.y[2] == pytest.approx(1)


def test_exact_zeros_are_visible_when_log_scale_cannot_be_used():
    result = solve("x", (-1, 1))
    figure = convergence_figure(result, metric="residual")
    assert figure.layout.yaxis.type is None
    assert set(figure.data[0].y) == {0}


def test_no_fake_zeros_in_missing_costs(comparison):
    changed = replace(comparison, runs=tuple(replace(run, n_df=None) for run in comparison.runs))
    figure = cost_figure(changed)
    assert [trace.name for trace in figure.data] == ["Function f", "Lipschitz bound"]
    assert list(figure.data[0].x) == [run.n_f for run in changed.runs]
    assert figure.layout.annotations[0].text == "Unavailable counts are omitted."
