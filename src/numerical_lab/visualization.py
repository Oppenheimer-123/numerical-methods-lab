"""Interactive views of actual root-finding experiments."""

from __future__ import annotations

from fractions import Fraction
from math import log
from typing import TYPE_CHECKING

import plotly.graph_objects as go

from root_finding.intelligent import Status, _rational
from root_finding.intelligent.plotting import (
    _envelope_data,
    _finite,
    _sample_function,
    _sample_points,
)

if TYPE_CHECKING:
    from root_finding.intelligent import Envelope, IntelligentResult, SolverRun, TracePoint


_TEXT = {
    "function": ("Function", "函数"),
    "function_value": ("Function value", "函数值"),
    "initial": ("Analyzed interval", "分析区间"),
    "final": ("final interval", "最终区间"),
    "candidate": ("unverified interval", "未经验证的区间"),
    "last": ("last estimate", "最后近似值"),
    "tangent": ("Newton tangent", "牛顿切线"),
    "lower": ("Lower bound Q₋", "下界 Q₋"),
    "upper": ("Upper bound Q₊", "上界 Q₊"),
    "half": ("Retained half", "二分保留区间"),
    "compressed": ("QEB interval", "QEB 压缩区间"),
    "iteration": ("Iteration", "迭代步"),
    "width": ("Interval width", "区间宽度"),
    "residual": ("Absolute residual |f(x)|", "绝对残差 |f(x)|"),
    "reference_error": ("Absolute error vs. supplied reference", "相对给定参考值的绝对误差"),
    "width_order": ("Observed width convergence order", "区间宽度经验收敛阶"),
    "positive": ("positive values only", "仅正值"),
    "calls": ("Evaluator calls", "计算调用次数"),
    "function_calls": ("Function f", "函数 f"),
    "derivative_calls": ("Derivative f′", "导数 f′"),
    "bound_calls": ("Lipschitz bound", "Lipschitz 上界"),
    "omitted": ("Unavailable counts are omitted.", "无法获得的调用次数不绘制。"),
}

# Distinct marker shapes and dash patterns carry meaning independently of color.
_METHODS = {
    "bisection": ("Bisection", "二分法", "#2D659A", "#87BCF4", "circle-open", "dash"),
    "newton": ("Newton", "牛顿法", "#9C5C12", "#F3BB69", "triangle-down-open", "dot"),
    "qeb": ("QEB", "QEB", "#067970", "#65D7C1", "diamond", "solid"),
    "qeb_certified": ("Certified QEB", "认证 QEB", "#754F9B", "#C4A4F1", "square", "dashdot"),
    "exact_endpoint": ("Exact endpoint", "精确端点", "#754F9B", "#C4A4F1", "square-open", "solid"),
    "brent": ("Brent", "Brent 法", "#963B71", "#E7A8CF", "hexagon", "dash"),
    "safeguarded_newton": (
        "Safeguarded Newton", "保护牛顿法", "#6C6A27", "#DAD47E", "triangle-up", "dashdot"
    ),
    "interval_newton": (
        "Interval Newton", "区间牛顿法", "#6F5747", "#E0B8A0", "square-open", "dot"
    ),
    "average_slope": (
        "Average-slope enclosure", "平均斜率包围法", "#576781", "#ADC1E2", "diamond-open", "dash"
    ),
}

_LIGHT = {
    "plot": "#FFFFFF", "text": "#182A3D", "grid": "#E5EBF0", "guide": "#7C8DA0",
    "blue": "#386B9B", "teal": "#067970", "teal_fill": "rgba(6,121,112,.18)",
    "blue_fill": "rgba(56,107,155,.08)", "envelope_fill": "rgba(56,107,155,.12)",
    "amber": "#A46B27",
}
_DARK = {
    "plot": "#141E2A", "text": "#EBF1F6", "grid": "#324254", "guide": "#A2B1C1",
    "blue": "#96C2EA", "teal": "#65D7C1", "teal_fill": "rgba(101,215,193,.20)",
    "blue_fill": "rgba(150,194,234,.12)", "envelope_fill": "rgba(150,194,234,.16)",
    "amber": "#F3BB69",
}


def _chinese(language: str) -> bool:
    return language.lower().startswith("zh")


def _label(key: str, language: str) -> str:
    return _TEXT[key][_chinese(language)]


def _method(algorithm: str, language: str, dark: bool) -> tuple[str, str, str, str]:
    name = algorithm.lower().replace("-", "_")
    label, chinese, light_color, dark_color, symbol, dash = _METHODS.get(
        name, (name.replace("_", " ").capitalize(), name, "#526782", "#AAC1DC", "x", "dash")
    )
    return (chinese if _chinese(language) else label), (dark_color if dark else light_color), symbol, dash


def _figure(
    x_title: str, y_title: str | None, colors: dict[str, str], *, height: int = 410,
) -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        template="none",
        height=height,
        autosize=True,
        plot_bgcolor=colors["plot"],
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=colors["text"]),
        hovermode="closest",
        margin=dict(l=54, r=22, t=24, b=66),
        legend=dict(orientation="h", x=0, y=-0.21, xanchor="left", yanchor="top"),
    )
    figure.update_xaxes(
        title_text=x_title, gridcolor=colors["grid"], linecolor=colors["guide"],
        showline=True, showgrid=True, zeroline=False, automargin=True,
    )
    figure.update_yaxes(
        title_text=y_title, gridcolor=colors["grid"], linecolor=colors["guide"],
        showline=True, showgrid=True, zeroline=False, automargin=True,
    )
    return figure


def _drawable(result: IntelligentResult) -> bool:
    return result.analysis.continuity.status == Status.PROVED and result.function is not None


def _curve(
    function, interval: tuple, *,
    points: list[float] | None = None,
) -> tuple[list[float], list[float | None]]:
    axis = _sample_points(interval) if points is None else points
    return axis, [_finite(value) for value in _sample_function(function, axis)]


def _line(
    figure: go.Figure, x: list, y: list, label: str, color: str, dash: str = "solid", *,
    width: float = 2, fill: str | None = None,
) -> None:
    figure.add_scatter(
        x=x, y=y, name=label, mode="lines", connectgaps=False,
        line=dict(color=color, dash=dash, width=width),
        fill="tonexty" if fill is not None else None, fillcolor=fill,
        hovertemplate="%{x:.10g}<br>%{y:.7g}<extra>%{fullData.name}</extra>",
    )


def _interval(
    figure: go.Figure, interval: tuple, name: str, color: str, fill: str,
    *, dash: str = "solid",
) -> None:
    left, right = map(_finite, interval)
    if left is None or right is None:
        return
    line = dict(color=color, width=1, dash=dash)
    if left == right:
        figure.add_vline(x=left, name=name, showlegend=True, line=line, layer="below")
    else:
        figure.add_vrect(
            x0=left, x1=right, name=name, showlegend=True, layer="below",
            line=line, fillcolor=fill,
        )


def function_figure(
    result: IntelligentResult, *, language: str = "en", dark: bool = False,
) -> go.Figure | None:
    """Show the proved-continuous interval and the returned root estimates."""
    if not _drawable(result):
        return None
    domain = result.analysis.interval
    points, values = _curve(result.function, domain)
    if not any(value is not None for value in values):
        return None

    colors = _DARK if dark else _LIGHT
    figure = _figure(str(result.variable), _label("function_value", language), colors)
    figure.add_hline(y=0, line_width=1, line_dash="dot", line_color=colors["guide"])
    _line(figure, points, values, _label("function", language), colors["text"], width=2.6)
    _interval(figure, domain, _label("initial", language), colors["blue"], colors["blue_fill"])

    for run in result.runs:
        name, color, marker, dash = _method(run.algorithm, language, dark)
        if run.interval is not None and run.interval != domain:
            role = "final" if run.error_bound is not None or run.certified else "candidate"
            _interval(
                figure, run.interval, f"{name} · {_label(role, language)}", color,
                colors["teal_fill"] if run is result.selected else "rgba(0,0,0,0)", dash=dash,
            )
        root = _finite(run.root)
        if root is None or not points[0] <= root <= points[-1]:
            continue
        value = _finite(_sample_function(result.function, [root])[0])
        if value is None:
            continue
        label = name if run.converged else f"{name} · {_label('last', language)}"
        figure.add_scatter(
            x=[root], y=[value], name=label, mode="markers",
            marker=dict(symbol=marker if run.converged else "x", color=color,
                        size=10 if marker == "diamond" else 12),
            hovertemplate="%{x:.12g}<br>f = %{y:.5g}<extra>%{fullData.name}</extra>",
        )
    return figure


def _parent_interval(result: IntelligentResult, envelope: Envelope) -> tuple:
    for run in result.runs:
        if run.algorithm == envelope.algorithm:
            parent = next(
                (point.interval for point in run.history if point.iteration == envelope.iteration - 1),
                None,
            )
            if parent and parent[0] <= envelope.half[0] <= envelope.half[1] <= parent[1]:
                return parent
    return envelope.half


def envelope_figure(
    result: IntelligentResult, envelope_index: int, *, language: str = "en", dark: bool = False,
) -> go.Figure | None:
    """Replay a recorded QEB acceptance, using its tangent and quadratic models."""
    if not _drawable(result) or not 0 <= envelope_index < len(result.envelopes):
        return None
    envelope = result.envelopes[envelope_index]
    a, b = result.analysis.interval
    left, right = envelope.half
    if not a <= left <= envelope.interval[0] <= envelope.interval[1] <= right <= b:
        return None
    data = _envelope_data(envelope)
    if data is None:
        return None
    axis, lower, upper = data
    colors = _DARK if dark else _LIGHT
    parent = _parent_interval(result, envelope)
    if not a <= parent[0] < parent[1] <= b:
        parent = envelope.half

    figure = _figure(str(result.variable), _label("function_value", language), colors, height=430)
    figure.add_hline(y=0, line_width=1, line_dash="dot", line_color=colors["guide"])
    _interval(figure, envelope.half, _label("half", language), colors["blue"], colors["blue_fill"])
    _interval(
        figure, envelope.interval, _label("compressed", language),
        colors["teal"], colors["teal_fill"],
    )
    _line(figure, axis, list(map(_finite, lower)), _label("lower", language), colors["blue"], "dash")
    _line(
        figure, axis, list(map(_finite, upper)), _label("upper", language), colors["blue"], "dot",
        fill=colors["envelope_fill"],
    )
    tangent = [_finite(envelope.value + envelope.derivative * (x - envelope.center)) for x in axis]
    _line(figure, axis, tangent, _label("tangent", language), colors["amber"], "dashdot", width=1.7)
    plotted_x, plotted_y = _curve(result.function, parent)
    _line(figure, plotted_x, plotted_y, _label("function", language), colors["text"], width=2.6)
    return figure


def _width(point: TracePoint) -> float | None:
    if point.interval is None:
        return None
    low, high = point.interval
    return _finite(Fraction(high) - Fraction(low))


def _observed_order(values: list[float | None]) -> list[float | None]:
    orders: list[float | None] = [None] * len(values)
    for index, (previous, middle, current) in enumerate(zip(values, values[1:], values[2:]), start=2):
        if previous is None or middle is None or current is None or not 0 < current < middle < previous:
            continue
        denominator = log(middle) - log(previous)
        if denominator:
            orders[index] = _finite((log(current) - log(middle)) / denominator)
    return orders


def _series(run: SolverRun, metric: str, reference: Fraction | None) -> list[float | None]:
    if metric in ("width", "width_order"):
        widths = [_width(point) for point in run.history]
        return widths if metric == "width" else _observed_order(widths)
    if metric == "residual":
        return [_finite(point.residual) for point in run.history]
    if reference is None:
        return []
    return [_finite(abs(Fraction(point.estimate) - reference)) for point in run.history]


def convergence_figure(
    result: IntelligentResult, *, metric: str, reference_root=None,
    language: str = "en", dark: bool = False,
) -> go.Figure | None:
    """Plot measured histories. A supplied reference is an explicit assumption."""
    if metric not in ("width", "residual", "reference_error", "width_order"):
        raise ValueError(f"Unknown convergence metric: {metric}")
    reference = _rational(reference_root) if metric == "reference_error" and reference_root is not None else None
    curves = [(run, _series(run, metric, reference)) for run in result.runs]
    samples = [value for _, y in curves for value in y if value is not None and value >= 0]
    if not samples:
        return None

    logarithmic = metric != "width_order" and any(value > 0 for value in samples)
    label = _label(metric, language)
    if logarithmic and 0 in samples:
        label += f" ({_label('positive', language)})"

    colors = _DARK if dark else _LIGHT
    figure = _figure(_label("iteration", language), label, colors)
    for run, y in curves:
        name, color, marker, dash = _method(run.algorithm, language, dark)
        x = [point.iteration for point in run.history]
        visible = [value if value is not None and (value > 0 or (value == 0 and not logarithmic))
                   else None for value in y]
        if not any(value is not None for value in visible):
            continue
        figure.add_scatter(
            x=x, y=visible, name=name, mode="lines+markers", connectgaps=False,
            line=dict(color=color, dash=dash, width=2), marker=dict(symbol=marker, size=6),
            hovertemplate="%{x}<br>%{y:.8g}<extra>%{fullData.name}</extra>",
        )
    if logarithmic:
        figure.update_yaxes(type="log")
    figure.update_xaxes(tickformat="d")
    return figure


def cost_figure(result: IntelligentResult, *, language: str = "en", dark: bool = False) -> go.Figure | None:
    """Compare actual evaluator counts, preserving missing values as missing."""
    series = (
        ("n_f", "function_calls", "blue"),
        ("n_df", "derivative_calls", "teal"),
        ("n_lipschitz", "bound_calls", "amber"),
    )
    counts = [[getattr(run, attribute) for run in result.runs] for attribute, _, _ in series]
    if not any(value is not None for row in counts for value in row):
        return None

    colors = _DARK if dark else _LIGHT
    figure = _figure(_label("calls", language), None, colors, height=355)
    names = [_method(run.algorithm, language, dark)[0] for run in result.runs]
    for (_, label, color), row in zip(series, counts, strict=True):
        if any(value is not None for value in row):
            figure.add_bar(
                x=row, y=names, name=_label(label, language), orientation="h",
                marker_color=colors[color],
                hovertemplate="%{x:d}<extra>%{fullData.name}</extra>",
            )
    if any(value is None for row in counts for value in row):
        figure.add_annotation(
            x=1, y=1, xref="paper", yref="paper", xanchor="right", yanchor="bottom",
            text=_label("omitted", language), showarrow=False, font=dict(size=11),
        )
    figure.update_layout(barmode="group")
    figure.update_xaxes(rangemode="tozero", tickformat="d")
    figure.update_yaxes(type="category", autorange="reversed", showgrid=False)
    return figure
