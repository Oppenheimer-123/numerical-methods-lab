"""Reproduce the Chapter 02 fixed-step gradient descent experiments and figures."""

import argparse
import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
from PIL import Image

from numerical_lab.gradient_descent import Simulation, simulate, symmetric_steps, theoretical_state

HERE = Path(__file__).resolve().parent
STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 10,
    "axes.labelsize": 10,
    "axes.titlesize": 10,
    "legend.fontsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
    "axes.grid": False,
    "axes.titleweight": "normal",
    "axes.titlelocation": "left",
    "axes.labelweight": "normal",
    "lines.linewidth": 1.2,
    "patch.linewidth": 0.6,
    "figure.dpi": 200,
    "savefig.bbox": None,
    "svg.fonttype": "none",
    "svg.hashsalt": "nml-gradient-descent",
    "savefig.dpi": 300,
}
COLORS = {
    "monotone": "#175A9C",
    "one_step": "#735394",
    "oscillatory_convergent": "#9B4B0A",
    "persistent_oscillation": "#505A68",
    "oscillatory_divergent": "#96365C",
}
MARKS = {
    "monotone": ("o", "-"),
    "one_step": ("s", "--"),
    "oscillatory_convergent": ("^", "--"),
    "persistent_oscillation": ("D", ":"),
    "oscillatory_divergent": ("o", "-"),
}
LABELS = {
    "monotone": "Monotone",
    "one_step": "One step",
    "oscillatory_convergent": "Damped oscillation",
    "persistent_oscillation": "Persistent oscillation",
    "oscillatory_divergent": "Divergence",
}


@dataclass(frozen=True)
class Trial:
    case: str
    a: float
    eta: float
    x0: float = 2.0
    iterations: int = 10
    tolerance: float = 1e-2

    def run(self) -> Simulation:
        return simulate(self.a, self.eta, self.x0, self.iterations, self.tolerance)


def collect() -> dict[str, list[tuple[Trial, Simulation]]]:
    """Run each numerical study independently with explicit parameter settings."""
    steps = (0.25, 0.5, 0.75, 1.0, 1.1)
    alpha = 0.5
    left, right = symmetric_steps(2.0, alpha)
    threshold = 1.4
    studies = {
        "dynamic_behaviors": [Trial(f"eta_{step:g}", 2.0, step) for step in steps],
        "learning_rate_and_convergence": [
            Trial(f"eta_{rate:g}", 2.0, rate, iterations=1)
            for rate in (index / 8 for index in range(11))
        ],
        "curvature_and_stability": [
            Trial(f"a_{a:g}", a, 0.5) for a in (1.0, 2.0, 3.0, 4.0, 4.4, 5.0)
        ],
        "same_loss": [Trial("monotone", 2.0, left), Trial("alternating", 2.0, right)],
        "recommended_thresholds": [
            Trial(f"recommended_eta_{step:g}", 1.0, step, x0=1.0, iterations=150, tolerance=1e-6)
            for step in (0.1, 0.25, 0.5, 1.0, 1.5, 1.75, 1.9)
        ],
        "thresholds": [
            Trial("regular_monotone", 2.0, 0.25),
            Trial("regular_oscillating", 2.0, 0.75),
            Trial("one_step", 2.0, 0.5),
            Trial("persistent_oscillation", 2.0, 1.0),
            Trial("oscillatory_divergence", 2.0, 1.1),
            Trial("zero_step", 2.0, 0.0),
            Trial("already_satisfied", 2.0, 0.25, x0=0.001),
            Trial("outside_horizon", 2.0, 0.25, iterations=3),
            Trial("below_rounding_boundary", 1.0, 0.3, tolerance=math.nextafter(threshold, 0.0)),
            Trial("at_rounding_boundary", 1.0, 0.3, tolerance=threshold),
            Trial("above_rounding_boundary", 1.0, 0.3, tolerance=math.nextafter(threshold, math.inf)),
        ],
    }
    return {key: [(trial, trial.run()) for trial in trials] for key, trials in studies.items()}


def state_rows(trial: Trial, result: Simulation):
    for point in result.records:
        exact_state = theoretical_state(trial.a, trial.eta, trial.x0, point.k)
        yield {
            "iteration": point.k,
            "state": point.x,
            "gradient": point.gradient,
            "outgoing_update": point.delta,
            "objective": point.loss,
            "absolute_error": point.error,
            "theoretical_state_rounded": exact_state,
            "state_minus_theory_rounded": point.x - exact_state if exact_state is not None else None,
        }


def case_metrics(trial: Trial, result: Simulation):
    return {
        "case": trial.case,
        "a": trial.a,
        "eta": trial.eta,
        "x0": trial.x0,
        "horizon": trial.iterations,
        "tolerance": trial.tolerance,
        "r": result.multiplier,
        "q": result.contraction,
        "regime": result.regime,
        "stability": result.stability,
        "theoretical_first_hit": result.theoretical_iterations,
        "actual_first_hit": result.actual_iterations,
        "stop_reason": result.stop_reason,
    }


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def observed_contractions(trials):
    """Compare first-step error ratios against the independent contraction factor."""
    return [
        {
            "eta": trial.eta,
            "q_theoretical": run.contraction,
            "q_observed": run.records[1].error / run.records[0].error,
        }
        for trial, run in trials
    ]


def write_results(directory, studies):
    traces = [
        {
            "experiment": name, "case": trial.case,
            "a": trial.a, "eta": trial.eta, "x0": trial.x0, "tolerance": trial.tolerance,
            **row,
        }
        for name, cases in studies.items()
        for trial, run in cases
        for row in state_rows(trial, run)
    ]
    fits = {
        key: [case_metrics(trial, result) for trial, result in trials]
        for key, trials in studies.items()
    }
    write_csv(directory / "iteration_trace.csv", traces)
    write_csv(directory / "thresholds.csv", fits["thresholds"] + fits["recommended_thresholds"])
    (_, monotone), (_, alternating) = studies["same_loss"]
    contractions = observed_contractions(studies["learning_rate_and_convergence"])
    summary = {
        "dynamic_behaviors": fits["dynamic_behaviors"],
        "learning_rate_and_convergence": {
            "a": 2.0,
            "q_formula": "abs(1 - a * eta)",
            "optimal_eta": 0.5,
            "persistent_oscillation_eta": 1.0,
            "observations": contractions,
            "max_absolute_difference": max(
                abs(record["q_observed"] - record["q_theoretical"]) for record in contractions
            ),
        },
        "curvature_and_stability": fits["curvature_and_stability"],
        "same_loss": {
            "alpha": 0.5,
            "trials": fits["same_loss"],
            "max_absolute_error_difference": max(
                abs(left.error - right.error)
                for left, right in zip(monotone.records, alternating.records, strict=True)
            ),
            "max_loss_difference": max(
                abs(left.loss - right.loss)
                for left, right in zip(monotone.records, alternating.records, strict=True)
            ),
        },
        "theory_versus_numerical": fits["thresholds"],
        "recommended_thresholds": fits["recommended_thresholds"],
    }
    (directory / "summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )


def figure_axes(ax, title, ylabel, *, xaxis="Iteration $k$", grid=True):
    ax.set_title(title, loc="left", pad=10)
    ax.set(xlabel=xaxis, ylabel=ylabel)
    if grid:
        ax.yaxis.grid(color="#E3E8EE", linewidth=0.65)
        ax.set_axisbelow(True)
    if xaxis == "Iteration $k$":
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(x=0.04, y=0.09)


def plot_run(ax, trial, result, field="x", *, markevery=None):
    marker, linestyle = MARKS[result.regime]
    ax.plot(
        [point.k for point in result.records],
        [getattr(point, field) for point in result.records],
        label=rf"{LABELS[result.regime]} ($\eta={trial.eta:g}$)",
        color=COLORS[result.regime],
        linestyle=linestyle,
        marker=marker,
        markersize=4.2,
        markevery=markevery,
        markerfacecolor="white" if result.regime == "oscillatory_convergent" else COLORS[result.regime],
        linewidth=1.5,
    )


def save(fig, directory, name):
    fig.savefig(directory / f"{name}.png")
    svg = directory / f"{name}.svg"
    fig.savefig(svg, metadata={"Date": None})
    text = svg.read_text(encoding="utf-8")
    svg.write_text("\n".join(line.rstrip() for line in text.splitlines()) + "\n",
                   encoding="utf-8", newline="\n")
    plt.close(fig)


def dynamic_figure(directory, trials):
    fig, (attraction, boundary) = plt.subplots(1, 2, figsize=(8.6, 3.25), layout="constrained")
    for trial, result in trials:
        ax = attraction if result.stability == "asymptotically_stable" else boundary
        plot_run(ax, trial, result)
    figure_axes(attraction, "Three ways to approach zero", "State $x_k$")
    figure_axes(boundary, "At and beyond the oscillation boundary", "State $x_k$")
    for ax in (attraction, boundary):
        ax.axhline(0, color="#9AA9B7", linewidth=0.8, zorder=0)
        ax.legend(loc="upper right" if ax is attraction else "upper left")
    attraction.set_ylim(-1.32, 2.35)
    save(fig, directory, "dynamic_behaviors")


def same_loss_figure(directory, trials):
    fig, axes = plt.subplots(1, 3, figsize=(10.0, 3.15), layout="constrained")
    for index, (ax, field, subtitle, ylabel) in enumerate(zip(
        axes,
        ("x", "error", "loss"),
        ("Different signed trajectories", "Equal error magnitudes", "Equal objective values"),
        ("State $x_k$", "Absolute error $|x_k|$", "Objective $f(x_k)$"),
        strict=True,
    )):
        for arm, (trial, result) in enumerate(trials):
            plot_run(ax, trial, result, field, markevery=(arm, 2) if index else None)
        figure_axes(ax, subtitle, ylabel)
        if index:
            ax.set_yscale("log")
        else:
            ax.axhline(0, color="#9AA9B7", linewidth=0.8, zorder=0)
            ax.legend(loc="upper right")
    axes[0].set_ylim(-1.30, 2.4)
    save(fig, directory, "same_loss")


def contraction_figure(directory, trials):
    a = 2.0
    eta = np.linspace(0.0, 1.28, 257)
    q = np.abs(1.0 - a * eta)
    fig, ax = plt.subplots(figsize=(6.4, 3.6), layout="constrained")
    ax.axvspan(0, 2 / a, color="#E8F0F8", label=r"$0<\eta<2/a$", zorder=0)
    ax.axhline(1, color="#677788", linestyle=":", linewidth=1.05, label="$q=1$")
    ax.plot(eta, q, color="#29445C", linewidth=1.7, label=r"$q(\eta)=|1-a\eta|$")
    observations = observed_contractions(trials)
    ax.scatter([row["eta"] for row in observations], [row["q_observed"] for row in observations],
               facecolors="white", edgecolors="#175A9C", s=26, linewidth=0.85, zorder=3,
               label=r"Measured $|x_1|/|x_0|$")
    ax.scatter(1 / a, 0, color=COLORS["one_step"], s=12, zorder=4)
    ax.annotate(
        r"Optimum $\eta=1/a$",
        (1 / a, 0),
        xytext=(0.64, 0.12),
        textcoords="data",
        arrowprops={"arrowstyle": "-", "lw": 0.8, "color": COLORS["one_step"]},
        color=COLORS["one_step"],
        fontsize=9,
    )
    figure_axes(
        ax, "The contraction factor is smallest at the reciprocal curvature",
        "Contraction factor $q$", xaxis=r"Learning rate $\eta$",
    )
    ax.set(xlim=(-0.043, 1.31), ylim=(-0.09, 1.66))
    ax.legend(loc="upper left")
    save(fig, directory, "contraction_factor")


def stability_figure(directory, trials):
    curvature = np.linspace(0.75, 5.25, 500)
    eta_top = 1.53
    reciprocal = 1 / curvature
    boundary = 2 / curvature
    clipped = np.minimum(boundary, eta_top)
    fig, ax = plt.subplots(figsize=(7.2, 4.05), layout="constrained")
    regions = (
        (0, reciprocal, "#DCEAF5", "monotone", "Monotone convergence"),
        (reciprocal, clipped, "#F7E9D7", "oscillatory_convergent", "Oscillatory convergence"),
        (clipped, eta_top, "#F1E2E9", "oscillatory_divergent", "Oscillatory divergence"),
    )
    for lower, upper, fill, _, _ in regions:
        ax.fill_between(curvature, lower, upper, color=fill)
    ax.plot(curvature, reciprocal, color=COLORS["one_step"], linewidth=1.5, label=r"$\eta=1/a$ (one step)")
    ax.plot(curvature, boundary, color=COLORS["persistent_oscillation"], linestyle="--",
            linewidth=1.5, label=r"$\eta=2/a$ (persistent)")
    ax.axhline(0.5, color="#667282", linestyle=":", linewidth=1.00, label=r"Fixed $\eta$ trials")
    for trial, run in trials:
        marker, _ = MARKS[run.regime]
        ax.plot(trial.a, trial.eta, marker=marker, color=COLORS[run.regime],
                linestyle="none", markerfacecolor="white", markersize=5.3, zorder=4)
    figure_axes(ax, "Curvature shifts both stability boundaries", r"Learning rate $\eta$",
                xaxis="Curvature $a$", grid=False)
    ax.set(xlim=(0.75, 5.25), ylim=(0.0, eta_top))
    region_keys = [
        Patch(facecolor=fill, edgecolor=COLORS[regime], linewidth=0.7, label=label)
        for _, _, fill, regime, label in regions
    ]
    line_keys, _ = ax.get_legend_handles_labels()
    ax.legend(handles=region_keys + line_keys, loc="upper right", ncols=2,
              columnspacing=1.0, handletextpad=0.4)
    save(fig, directory, "stability_regions")


def animation(directory, trials):
    fig, (shape, trace) = plt.subplots(1, 2, figsize=(7.5, 3.4), dpi=100, layout="constrained")
    trial, _ = trials[0]
    domain = np.linspace(-2.2, 2.2, 220)
    shape.plot(domain, 0.5 * trial.a * domain**2, color="#8A9AA8", linewidth=1.35)
    figure_axes(shape, "Position on the quadratic", "Objective $f(x)$", xaxis="State $x$")
    figure_axes(trace, "Signed states through iteration", "State $x_k$")
    shape.set(xlim=(-2.4, 2.4), ylim=(-0.18, 5.0))
    trace.set(xlim=(-0.3, 10.3), ylim=(-1.33, 2.4))
    trace.axhline(0, color="#8A9AA8", linewidth=0.8, zorder=0)
    samples = []
    for trial, result in trials:
        color = COLORS[result.regime]
        marker, linestyle = MARKS[result.regime]
        dot, = shape.plot([], [], linestyle="none", marker=marker, color=color, markersize=6)
        trail, = trace.plot([], [], linestyle=linestyle, marker=marker, color=color,
                            linewidth=1.4, markersize=4)
        if result.regime == "oscillatory_convergent":
            dot.set_markerfacecolor("white")
            trail.set_markerfacecolor("white")
        samples.append((result.records, dot, trail))
    legend = [
        Line2D([], [], color=COLORS[result.regime], marker=MARKS[result.regime][0],
               linestyle=MARKS[result.regime][1], markersize=4,
               label=rf"{LABELS[result.regime]} ($\eta={trial.eta:g}$)")
        for trial, result in trials
    ]
    trace.legend(handles=legend, loc="upper right")
    palette = None
    frames = []
    for index in range(len(trials[0][1].records)):
        for records, dot, trail in samples:
            this = records[index]
            dot.set_data([this.x], [this.loss])
            trail.set_data([step.k for step in records[: index + 1]],
                           [step.x for step in records[: index + 1]])
        fig.canvas.draw()
        rgb = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
        if palette is None:
            palette = rgb.quantize(colors=128)
        frames.append(rgb.quantize(palette=palette, dither=Image.Dither.NONE))
    frames[0].save(directory / "gradient_descent.gif", save_all=True,
                   append_images=frames[1:], optimize=True, loop=0,
                   duration=[650] + [420] * (len(frames) - 2) + [1050])
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE, help="parent folder for results and figures")
    directory = parser.parse_args().output_dir
    results, figures = directory / "results", directory / "figures"
    results.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    studies = collect()
    write_results(results, studies)
    with mpl.rc_context(STYLE):
        dynamic_figure(figures, studies["dynamic_behaviors"])
        same_loss_figure(figures, studies["same_loss"])
        contraction_figure(figures, studies["learning_rate_and_convergence"])
        stability_figure(figures, studies["curvature_and_stability"])
        animation(figures, studies["same_loss"])
    print(f"Wrote experiment records and figures to {directory.resolve()}")


if __name__ == "__main__":
    main()
