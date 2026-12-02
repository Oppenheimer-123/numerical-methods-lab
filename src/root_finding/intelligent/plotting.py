"""Visualize a V1.1 solve on its proved continuity interval."""

from __future__ import annotations

from fractions import Fraction
from math import inf, isfinite, nan, nextafter
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    from . import IntelligentResult


_STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 10,
    "axes.labelsize": 10,
    "axes.titlesize": 10,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "legend.frameon": False,
    "axes.linewidth": 0.65,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "svg.hashsalt": "qeb-intelligent-v1-1",
    "savefig.dpi": 600,
}
_METHODS = {
    "bisection": ("Bisection", "#416685", "o"),
    "newton": ("Newton", "#695481", "v"),
    "qeb": ("QEB", "#932948", "D"),
    "certified": ("Certified QEB", "#356B61", "s"),
    "qeb_polynomial": ("Certified QEB", "#356B61", "s"),
    "brent": ("Brent", "#74767E", "x"),
}
_FUNCTION = "#192432"
_GUIDE = "#8A9098"


def _method(algorithm: str) -> tuple[str, str, str]:
    name = algorithm.lower().replace("-", "_")
    if name in _METHODS:
        return _METHODS[name]
    if "certif" in name or "polynomial" in name:
        return _METHODS["certified"]
    if name.startswith("qeb"):
        return _METHODS["qeb"]
    return algorithm.replace("_", " ").capitalize(), _GUIDE, "o"


def _finite(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (ArithmeticError, TypeError, ValueError):
        return None
    if not isfinite(number) or (number == 0 and value != 0):
        return None
    return number


def _sample_points(interval: tuple, count: int = 301) -> list[float]:
    low, high = interval
    left, right = _finite(low), _finite(high)
    if left is None or right is None:
        return []

    # Evaluate only inside the proved real interval, even if conversion
    # of an exact rational endpoint to a float rounds outwards.
    if Fraction(left) < low:
        left = nextafter(left, inf)
    if Fraction(right) > high:
        right = nextafter(right, -inf)
    if not left < right:
        return []

    # Convex combinations avoid overflow in right - left.
    axis = [left]
    for index in range(1, count - 1):
        weight = index / (count - 1)
        point = (1.0 - weight) * left + weight * right
        if isfinite(point):
            axis.append(min(right, max(left, point)))
    axis.append(right)
    return sorted(set(axis))


def _sample_function(function, points: list[float]) -> list[float]:
    values = []
    for point in points:
        try:
            value = _finite(function(point))
        except (ArithmeticError, ValueError):
            value = None
        values.append(nan if value is None else value)
    return values


def _axes(count: int) -> tuple[Figure, list[Axes]]:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    rows = (count + 1) // 2
    figure = Figure(figsize=(183 / 25.4, (92 * rows) / 25.4), layout="constrained")
    FigureCanvasAgg(figure)
    cols = min(count, 2)
    return figure, [figure.add_subplot(rows, cols, n + 1) for n in range(count)]


def _panel(ax: Axes, letter: str, title: str) -> None:
    ax.set_title(r"$\mathbf{" + letter + "}$  " + title, loc="left", pad=8)
    ax.grid(axis="y", color="#E5E8ED", linewidth=0.55)
    ax.set_axisbelow(True)
    ax.margins(x=0.05, y=0.08)


def _function_panel(ax: Axes, result, points: list[float], values: list[float]) -> None:
    _panel(ax, "a", "Function and returned estimates")
    ax.axhline(0, color=_GUIDE, linewidth=0.75)
    ax.plot(points, values, color=_FUNCTION, linewidth=1.35, label="Function")
    for run in result.runs:
        x = _finite(run.root)
        if x is None or not points[0] <= x <= points[-1]:
            continue
        y = _sample_function(result.function, [x])[0]
        if not isfinite(y):
            continue
        name, color, marker = _method(run.algorithm)
        label = name if run.converged else f"{name} (last iterate)"
        filled = run.converged and (name == "QEB" or len(result.runs) == 1)
        size = 8 if name == "Bisection" else (7 if name == "Newton" else 5)
        ax.plot(
            x, y, marker=marker, linestyle="none", color=color, markersize=size,
            markerfacecolor=color if filled else "none", label=label,
        )
    ax.set(xlabel=str(result.variable), ylabel="Function value")
    ax.legend()


def _envelope_data(envelope) -> tuple[list[float], list[float], list[float]] | None:
    points = _sample_points(envelope.half)
    center, value, derivative, bound = (
        _finite(item)
        for item in (envelope.center, envelope.value, envelope.derivative, envelope.lipschitz)
    )
    if not points or any(item is None for item in (center, value, derivative, bound)):
        return None
    lower, upper = [], []
    for point in points:
        step = point - center
        linear = value + derivative * step
        spread = (0.5 * bound * step) * step
        lo, hi = linear - spread, linear + spread
        lower.append(lo if isfinite(lo) else nan)
        upper.append(hi if isfinite(hi) else nan)
    if not any(isfinite(lo) and isfinite(hi) for lo, hi in zip(lower, upper, strict=True)):
        return None
    return points, lower, upper


def _envelope_panel(ax: Axes, result, envelope, data) -> None:
    _panel(ax, "b", f"First accepted envelope (step {envelope.iteration})")
    axis, lower, upper = data
    values = _sample_function(result.function, axis)
    qeb_name, _, _ = _method(envelope.algorithm)
    ax.axhline(0, color=_GUIDE, linewidth=0.75)
    left, right = map(_finite, envelope.interval)
    if left is not None and right is not None:
        if left == right:
            ax.axvline(left, color="#932948", linewidth=1, label=f"{qeb_name} singleton")
        else:
            ax.axvspan(left, right, color="#F1D6DF", alpha=0.9, label=f"{qeb_name} bracket")
    ax.fill_between(axis, lower, upper, color="#D7E3ED", alpha=0.64, linewidth=0)
    ax.plot(axis, values, color=_FUNCTION, linewidth=1.35, label="Function")
    ax.plot(axis, lower, color="#4E748F", linestyle="--", linewidth=0.9, label=r"$Q_-$")
    ax.plot(axis, upper, color="#4E748F", linestyle=":", linewidth=1.0, label=r"$Q_+$")
    ax.set(xlabel=str(result.variable), ylabel="Function value")
    ax.legend(ncols=2)


def _history_series(runs, metric: str) -> list[tuple]:
    curves = []
    for run in runs:
        points = [point.iteration for point in run.history]
        if metric == "width":
            values = [
                _finite(point.interval[1] - point.interval[0])
                if point.interval is not None
                else None
                for point in run.history
            ]
        else:
            values = [_finite(point.residual) for point in run.history]
        if any(value is not None and value >= 0 for value in values):
            curves.append((run, points, values))
    return curves


def _trace(ax: Axes, letter: str, title: str, ylabel: str, curves: list[tuple]) -> None:
    from matplotlib.ticker import MaxNLocator

    _panel(ax, letter, title)
    logarithmic = any(value is not None and value > 0 for _, _, y in curves for value in y)
    if logarithmic:
        ax.set_yscale("log")
        if any(value == 0 for _, _, y in curves for value in y):
            ylabel += " (positive values)"
    for run, points, values in curves:
        name, color, marker = _method(run.algorithm)
        y = [
            value if value is not None and (value > 0 or (value == 0 and not logarithmic)) else nan
            for value in values
        ]
        ax.plot(
            points, y, color=color, marker=marker, linewidth=1.25, markersize=3.2,
            markevery=max(1, len(points) // 16), label=name,
        )
    ax.set(xlabel="Iteration", ylabel=ylabel)
    iterations = {point for _, points, _ in curves for point in points}
    if len(iterations) == 1:
        point = next(iter(iterations))
        ax.set(xlim=(point - 0.5, point + 0.5), xticks=[point])
    else:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    if not logarithmic:
        ax.set(ylim=(-0.05, 0.25), yticks=[0])
    ax.legend(ncols=2)


def _costs(ax: Axes, letter: str, runs, *, timing: bool) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.ticker import MaxNLocator

    _panel(ax, letter, "Elapsed time per solve" if timing else "Evaluator calls per solve")
    ax.yaxis.grid(False)
    ax.xaxis.grid(True, color="#E5E8ED", linewidth=0.55)
    names = []
    values = [0.0]
    for index, run in enumerate(runs):
        name, color, _ = _method(run.algorithm)
        names.append(name if run.converged else f"{name} (stopped)")
        if timing:
            entries = [(run.elapsed_ns / 1_000, index, "o")]
        else:
            entries = [
                (run.n_f, index - 0.22, "o"),
                (run.n_df, index, "^"),
                (run.n_lipschitz, index + 0.22, "s"),
            ]
        for value, position, marker in entries:
            if value is None:
                ax.text(0.04, position, "n/a", transform=ax.get_yaxis_transform(),
                        fontsize=8, color=_GUIDE, va="center")
                continue
            values.append(value)
            ax.hlines(position, 0, value, color=color, linewidth=1, alpha=0.65)
            ax.scatter(value, position, marker=marker, color=color, s=17, zorder=3)
    ax.set_yticks(range(len(names)), names)
    ax.set(
        xlabel="Wall time (µs)" if timing else "Evaluator calls",
        xlim=(-max(max(values), 1) * 0.04, max(max(values), 1) * 1.09),
        ylim=(len(names) - 0.5, -0.5),
    )
    if not timing:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        counts = [Line2D([], [], marker=marker, linestyle="none", color=_GUIDE, label=label)
                  for marker, label in [("o", r"$f$"), ("^", r"$f'$"), ("s", "Lipschitz")]]
        ax.legend(handles=counts, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncols=3)


def _export(figure: Figure, output: Path, stem: str) -> list[Path]:
    paths = []
    for suffix, options in (
        ("pdf", {"metadata": {"CreationDate": None}}),
        ("svg", {"metadata": {"Date": None}}),
        ("png", {"dpi": 600}),
    ):
        path = output / f"{stem}.{suffix}"
        figure.savefig(path, **options)
        if suffix == "svg":
            text = path.read_text(encoding="utf-8")
            text = "\n".join(line.rstrip() for line in text.splitlines()) + "\n"
            path.write_text(text, encoding="utf-8", newline="\n")
        paths.append(path)
    figure.clear()
    return paths


def plot_result(result: IntelligentResult, output: Path | str) -> list[Path]:
    """Save applicable plots as PDF, SVG and 600-dpi PNG; return their paths.

    Rejected solves yield an empty list. The input interval is sampled
    only after continuity has been proved. Non-representable values
    leave gaps. Models and diagnostics use recorded solver data.
    """
    if not result.runs or result.analysis.continuity.status != "proved":
        return []

    import matplotlib as mpl

    directory = Path(output)
    paths = []
    points = _sample_points(result.analysis.interval)
    values = _sample_function(result.function, points) if result.function is not None else []
    widths = _history_series(result.runs, "width")
    residuals = _history_series(result.runs, "residual")
    compare = len(result.runs) > 1

    with mpl.rc_context(_STYLE):
        if any(isfinite(y) for y in values):
            envelope = result.envelopes[0] if result.envelopes else None
            a, b = result.analysis.interval
            data = None
            if envelope is not None and a <= envelope.half[0] <= envelope.half[1] <= b:
                data = _envelope_data(envelope)
            figure, axes = _axes(2 if data is not None else 1)
            _function_panel(axes[0], result, points, values)
            if data is not None:
                _envelope_panel(axes[1], result, envelope, data)
            directory.mkdir(parents=True, exist_ok=True)
            paths.extend(_export(figure, directory, "function_and_enclosure"))

        count = bool(widths) + bool(residuals) + (2 if compare else 0)
        if count:
            figure, axes = _axes(count)
            active = iter(zip(axes, "abcd"))
            if widths:
                ax, letter = next(active)
                _trace(ax, letter, "Retained bracket by iteration", "Retained bracket width", widths)
            if residuals:
                ax, letter = next(active)
                _trace(ax, letter, "Residual by iteration", r"Recorded $|f(x)|$", residuals)
            if compare:
                ax, letter = next(active)
                _costs(ax, letter, result.runs, timing=False)
                ax, letter = next(active)
                _costs(ax, letter, result.runs, timing=True)
            directory.mkdir(parents=True, exist_ok=True)
            paths.extend(_export(figure, directory, "convergence_and_cost"))
    return paths
