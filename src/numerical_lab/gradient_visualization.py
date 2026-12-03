"""Plotly views for the scalar gradient descent lab."""

from math import sqrt
import sys

import plotly.graph_objects as go

from .visualization import _DARK, _LIGHT, _figure


def objective_figure(a, rows, step, language, dark):
    """Plot recorded states and the next recorded update against the exact objective."""
    zh = language == "zh"
    colors = _DARK if dark else _LIGHT
    figure = _figure("x", "目标函数 f(x)" if zh else "Objective f(x)", colors, height=385)
    current = rows[step]
    future = rows[step + 1] if step + 1 < len(rows) else None
    viewed = (*rows[:step + 1], future) if future is not None else rows[:step + 1]
    furthest = max(abs(p.x) for p in viewed)
    safe_radius = min(furthest * 1.12, sqrt(sys.float_info.max) / max(sqrt(a), 1.0))
    radius = max(safe_radius, 1e-5)
    xs = [radius * (i / 70 - 1) for i in range(141)]
    figure.add_trace(go.Scatter(
        x=xs, y=[x * ((0.5 * x) * a) for x in xs], mode="lines",
        line=dict(color=colors["blue"], width=2),
        name="二次目标函数" if zh else "Quadratic objective",
    ))
    history = rows[:step]
    if history:
        figure.add_trace(go.Scatter(
            x=[p.x for p in history], y=[p.loss for p in history], mode="markers",
            marker=dict(color=colors["guide"], size=7, symbol="circle-open"),
            text=[f"k = {p.k}" for p in history], name="历史迭代点" if zh else "Past states",
        ))
    figure.add_trace(go.Scatter(
        x=[0], y=[0], mode="markers", marker=dict(color=colors["text"], size=10, symbol="star"),
        name="唯一最优点" if zh else "Unique minimum",
    ))
    figure.add_trace(go.Scatter(
        x=[current.x], y=[current.loss], mode="markers",
        marker=dict(color=colors["teal"], size=11, symbol="diamond"),
        name="当前迭代点" if zh else "Current state",
    ))
    if future is not None:
        if future.x != current.x and current.loss is not None and future.loss is not None:
            figure.add_annotation(
                x=future.x, y=future.loss, ax=current.x, ay=current.loss,
                xref="x", yref="y", axref="x", ayref="y",
                text="", arrowhead=3, arrowwidth=1.4, arrowcolor=colors["amber"],
                standoff=7, startstandoff=7,
            )
        figure.add_trace(go.Scatter(
            x=[current.x, future.x], y=[current.loss, future.loss], mode="lines+markers",
            line=dict(color=colors["amber"], dash="dot"),
            marker=dict(color=colors["amber"], size=[0, 10], symbol=["circle", "x"]),
            name="下一步更新" if zh else "Next update",
        ))
    return figure


def phase_figure(a, eta, language, dark):
    """Draw the regime boundaries and mark the selected (curvature, step) pair."""
    zh = language == "zh"
    colors = _DARK if dark else _LIGHT
    figure = _figure("曲率 a" if zh else "Curvature a", "步长 η" if zh else "Step size η", colors, height=415)
    left, right = a / 3, 2.3 * a
    xs = sorted({a, *(left + (right - left) * k / 119 for k in range(120))})
    unit = [1 / x for x in xs]
    limit = [2 / x for x in xs]
    ceiling = max(1.1 * limit[0], 1.12 * eta)
    zones = (
        ("单调收敛" if zh else "Monotone convergence", [0] * len(xs), unit, colors["teal_fill"], colors["teal"]),
        ("振荡收敛" if zh else "Oscillatory convergence", unit, limit, colors["blue_fill"], colors["blue"]),
        ("振荡发散" if zh else "Oscillatory divergence", limit, [ceiling] * len(xs),
         "rgba(202,120,45,.18)", colors["amber"]),
    )
    for name, lo, hi, fill, color in zones:
        figure.add_trace(go.Scatter(
            x=xs + xs[::-1], y=lo + hi[::-1], fill="toself", mode="lines",
            line=dict(width=0, color=color), fillcolor=fill, name=name,
            hoveron="fills", hovertemplate=name + "<extra></extra>",
        ))
    for ys, name, dash in (
        (unit, ("一步收敛" if zh else "One-step convergence") + " · η=1/a", "dash"),
        (limit, ("持续振荡" if zh else "Sustained oscillation") + " · η=2/a", "dot"),
    ):
        figure.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name=name,
                                   line=dict(color=colors["guide"], width=2, dash=dash)))
    figure.add_trace(go.Scatter(
        x=[a], y=[eta], mode="markers", name="所选参数" if zh else "Selected parameters",
        marker=dict(color=colors["text"], size=12, symbol="diamond"),
    ))
    figure.update_xaxes(range=[left, right])
    figure.update_yaxes(range=[0, ceiling])
    return figure


def paired_figure(left, right, field, language, dark):
    """Plot the same measured field separately for each of two simulations."""
    zh = language == "zh"
    colors = _DARK if dark else _LIGHT
    labels = {
        "x": ("状态 xₖ", "State xₖ"),
        "error": ("绝对误差 |xₖ|", "Absolute error |xₖ|"),
        "loss": ("损失 f(xₖ)", "Loss f(xₖ)"),
    }
    y_title = labels[field][0 if zh else 1]
    figure = _figure("迭代步 k" if zh else "Iteration k", y_title, colors, height=310)
    for rows, label, color, symbol, dash in (
        (left, "η₁", colors["teal"], "circle", "solid"),
        (right, "η₂", colors["amber"], "diamond-open", "dash"),
    ):
        figure.add_trace(go.Scatter(
            x=[row.k for row in rows], y=[getattr(row, field) for row in rows], mode="lines+markers",
            marker=dict(size=6, symbol=symbol), line=dict(color=color, width=2, dash=dash), name=label,
        ))
    return figure
