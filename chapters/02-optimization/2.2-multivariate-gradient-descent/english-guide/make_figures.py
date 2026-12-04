"""Regenerate the English teaching figures for Section 2.2."""

import argparse
from pathlib import Path
import runpy

import matplotlib
matplotlib.use("pgf")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from calibration_demo import X, y, history

BLUE = "#275675"
GOLD = "#9C6026"
GRAY = "#4A5963"
SLATE = "#4D718C"
LIGHT = "#AABBC5"
BLUE_TINT = "#EAF1F5"

DIAGONAL = np.diag([2., 8.])
COUPLED = np.array([[5., -3.], [-3., 5.]])
Q = np.array([[1., -1.], [1., 1.]]) / np.sqrt(2)
RATES = (0.05, 0.125, 0.2, 0.25, 0.3)
GAINS = (1, 7, 9, 10)
STYLES = (
    (BLUE, "-", "o"),
    (GRAY, ":", "s"),
    (GOLD, "--", "^"),
    (SLATE, "-.", "D"),
    ("#754921", (0, (4, 2, 1, 2)), "x"),
)


def set_style(kernel=None):
    if kernel:
        runpy.run_path(kernel)["apply_figure_style"](sizes=(11, 10, 9), frame="open")
    plt.rcParams.update({
        "pgf.texsystem": "xelatex",
        "pgf.rcfonts": False,
        "pgf.preamble": r"\usepackage{amsmath}",
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "lines.linewidth": 1.4,
        "lines.markersize": 3.5,
        "legend.fontsize": 9,
        "legend.frameon": False,
        "legend.columnspacing": 0.9,
        "savefig.dpi": 300,
    })


def canvas(columns, height):
    return plt.subplots(1, columns, figsize=(7.10, height), layout="constrained")


def save(fig, folder, name):
    fig.savefig(folder / f"{name}.pdf")
    plt.close(fig)


def ellipse(ax, eigenvalues, level, basis=None, **kwargs):
    """Draw the exact positive level of the centered quadratic."""
    angles = np.linspace(0, 2*np.pi, 361)
    unit_circle = np.vstack([np.cos(angles), np.sin(angles)])
    radii = np.sqrt(2*level / np.asarray(eigenvalues))
    points = radii[:, None] * unit_circle
    if basis is not None:
        points = basis @ points
    ax.plot(*points, **kwargs)


def limits(ax, radius, ticks):
    ax.set(aspect="equal", xlim=(-radius, radius), ylim=(-radius, radius),
           xticks=ticks, yticks=ticks)


def axes_at_origin(ax):
    ax.axhline(0, color=LIGHT, linewidth=0.7, zorder=0)
    ax.axvline(0, color=LIGHT, linewidth=0.7, zorder=0)


def steps_on_quadratic(H, initial, step, steps):
    """Direct gradient updates in the original coordinates."""
    x = np.asarray(initial, dtype=float)
    states = [x]
    for _ in range(steps):
        x = x - step * (H @ x)
        states.append(x)
    return np.array(states)


def speed_response(gain, steps, target=0.5, initial=0.7):
    """Update the plant with feedback, then return relative signed errors."""
    speed = initial
    values = [speed - target]
    for _ in range(steps):
        control = target + gain * (target - speed)
        speed = 0.8*speed + 0.2*control
        values.append(speed - target)
    return np.array(values)/values[0]


def curve(ax, x, y, style, *, label=None, **kwargs):
    color, linestyle, marker = style
    ax.plot(x, y, color=color, linestyle=linestyle, marker=marker, label=label, **kwargs)


def directions(folder):
    fig, (scalar, plane, slices) = canvas(3, 2.45)
    t = np.linspace(-1.35, 1.35, 250)
    scalar.plot(t, t**2, color=BLUE)
    scalar.plot([0], [0], "+", color=GOLD, zorder=4)
    scalar.set(title="Scalar curve", xlabel="$t$", ylabel=r"$f(t)=t^2$",
               xticks=[-1, 0, 1], ylim=(-0.10, 2.0))

    for level in (0.5, 1., 2., 4.):
        ellipse(plane, (2, 8), level, color=BLUE if level == 2 else LIGHT,
                linewidth=1.1 if level == 2 else 0.7)
    point = np.array([1., 0.5])
    tangent = np.array([2., -1.]) / np.sqrt(5.)
    endpoint = point + np.array([[-0.4], [0.4]]) * tangent
    plane.plot(*endpoint.T, color=GRAY, linestyle=":", linewidth=1.1)
    plane.plot(*point, ".", color=GRAY, zorder=4)
    gradient = np.array([2., 4.]) / np.sqrt(20.)
    for sign, color, label, offset in (
        (1, BLUE, r"$\nabla f$", (1, 3)),
        (-1, GOLD, r"$-\nabla f$", (-24, -9)),
    ):
        goal = point + sign * 0.51 * gradient
        plane.annotate("", goal, point, arrowprops={"arrowstyle": "->", "color": color, "lw": 1.35})
        plane.annotate(label, goal, xytext=offset, textcoords="offset points", color=color)
    limits(plane, 1.65, [-1, 0, 1])
    plane.set(title="Contours", xlabel="$x$", ylabel="$y$")

    slices.plot(t, t**2, color=BLUE, label=r"Along the $x$ axis")
    slices.plot(t, 4*t**2, color=GOLD, linestyle="--", label=r"Along the $y$ axis")
    slices.set(title="Axis slices", xlabel="Signed distance $t$", ylabel="Function value",
               xticks=[-1, 0, 1], ylim=(-0.30, 8.2))
    slices.legend(loc="upper center", handlelength=1.25)
    save(fig, folder, "directions")


def principal_axes(folder):
    fig, (before, after, geometry) = canvas(3, 2.43)
    for ax, basis, title, names in (
        (before, Q, "Original coordinates", ("$e_1$", "$e_2$")),
        (after, None, "Principal coordinates", ("$z_1$", "$z_2$")),
    ):
        axes_at_origin(ax)
        if basis is not None:
            for direction in basis.T:
                ax.plot(*np.outer(direction, [-1.65, 1.65]), linestyle=":",
                        color=GRAY, linewidth=0.85, zorder=0)
        for level in (0.5, 1, 2):
            ellipse(ax, (2, 8), level, basis, color=BLUE if level == 2 else LIGHT)
        ax.plot(0., 0., "+", color=GOLD, zorder=4)
        limits(ax, 1.72, [-1, 0, 1])
        ax.set(title=title, xlabel=names[0], ylabel=names[1])

    axes_at_origin(geometry)
    ellipse(geometry, (2, 2), 2, color=BLUE, linestyle="--")
    ellipse(geometry, (2, 32), 2, color=GOLD)
    limits(geometry, 1.72, [-1, 0, 1])
    geometry.set(title="Conditioning", xlabel="$z_1$", ylabel="$z_2$")
    geometry.text(-1.55, 1.49, r"Circle, $\kappa=1$", color=BLUE, fontsize=9)
    geometry.text(-0.88, -0.64, r"Ellipse, $\kappa=16$", color=GOLD, fontsize=9)
    save(fig, folder, "axes")


def learning_rates(folder):
    fig, (left, right) = canvas(2, 2.66)
    for level in (0.25, 0.75, 2, 4, 7):
        ellipse(left, (2, 8), level, color=LIGHT, linewidth=0.72)
    update_numbers = np.arange(7)
    for j, rate in enumerate(RATES):
        trace = steps_on_quadratic(DIAGONAL, (2, 1), rate, 6)
        label = fr"$\eta={rate:g}$"
        if j < 3:
            curve(left, trace[:, 0], trace[:, 1], STYLES[j])
        curve(right, update_numbers, trace[:, 1], STYLES[j], label=label)
    axes_at_origin(left)
    left.scatter(2., 1., color=GRAY, s=14, zorder=5)
    left.set(title="Stable parameter paths", xlabel="$x_k$", ylabel="$y_k$",
             xlim=(-0.32, 2.25), ylim=(-1.18, 1.22), aspect="equal",
             xticks=[0, 1, 2], yticks=[-1, 0, 1])
    right.axhline(0, color=LIGHT, linewidth=0.75)
    right.set(title="Signed steep-direction error", xlabel="Update $k$", ylabel="$y_k$",
              xticks=update_numbers)
    right.legend(loc="upper left", ncols=2, handlelength=1.4)
    save(fig, folder, "rates")


def calibration(folder):
    fig, (left, right) = canvas(2, 2.74)
    fitted = np.asarray(history)
    reference = np.linalg.lstsq(X, y, rcond=None)[0]
    u = np.linspace(-0.12, 2.12, 160)
    colors = {0: LIGHT, 1: BLUE, 2: SLATE, 80: GOLD}
    left.scatter(X[:, 0], y, s=24, color=GRAY, label="Synthetic data", zorder=6)
    for k, linestyle in ((0, ":"), (1, "-"), (2, "-."), (80, "--")):
        w, b = fitted[k]
        left.plot(u, w*u + b, color=colors[k], linestyle=linestyle,
                  label=fr"$k={k}$")
    left.set(title="Fitted lines", xlabel="Voltage $U$ / V",
             ylabel="Displacement $Y$ / mm", ylim=(-0.25, 4.3), xticks=[0, 1, 2])
    left.legend(loc="upper left", ncols=2, handlelength=1.4)

    w, b = np.meshgrid(np.linspace(-0.20, 2.25, 221), np.linspace(-0.20, 1.90, 221))
    delta = np.stack([w, b], axis=-1) - reference
    gap = 0.5 * np.mean((delta @ X.T)**2, axis=-1)
    right.contour(w, b, gap, levels=[0.02, 0.07, 0.25, 0.8, 1.8],
                  colors=LIGHT, linewidths=0.75)
    right.plot(*fitted.T, color=GOLD, zorder=3)
    for k, text_offset in ((0, (0, -14)), (1, (-15, 5)), (2, (5, 8)), (80, (10, -14))):
        point = fitted[k]
        right.scatter(*point, color=GRAY if k == 0 else colors[k], s=20, zorder=5)
        right.annotate(fr"$k={k}$", point, xytext=text_offset, textcoords="offset points",
                       fontsize=9, color=GRAY)
    right.set(title="Path on loss contours", xlabel="Gain $w$", ylabel="Offset $b$",
              xlim=(-0.27, 2.25), ylim=(-0.28, 1.85), xticks=[0, 1, 2], yticks=[0, 0.5, 1, 1.5])
    save(fig, folder, "calibration")


def feedback(folder):
    fig, (left, right) = canvas(2, 2.62)
    styles = (STYLES[0], STYLES[2], STYLES[1], STYLES[4])
    k = np.arange(9)
    left.axhline(0, color=LIGHT, linewidth=0.75)
    for gain, style in zip(GAINS, styles):
        curve(left, k, speed_response(gain, 8), style, label=fr"$K_p={gain}$")
    left.set(title="Speed-error response", xlabel="Sample $k$", ylabel="Signed error ratio $e_k/e_0$")
    left.xaxis.set_major_locator(MaxNLocator(integer=True))
    left.legend(loc="upper left", ncols=2, handlelength=1.4)

    gains = np.linspace(0, 10.55, 180)
    right.axhspan(-1, 1, color=BLUE_TINT, zorder=0)
    for boundary in (-1, 1):
        right.axhline(boundary, color=GRAY, linewidth=0.8, linestyle=":")
    right.axhline(0, color=LIGHT, linewidth=0.7)
    right.plot(gains, 0.8-0.2*gains, color=GRAY, linewidth=1.3)
    for gain, (color, _, marker) in zip(GAINS, styles):
        right.plot(gain, 0.8-0.2*gain, marker, color=color, zorder=4)
    right.set(title="Multiplier versus gain", xlabel="Feedback gain $K_p$", ylabel="Multiplier $0.8-0.2K_p$",
              xlim=(-0.25, 10.6), ylim=(-1.40, 1.15),
              xticks=[0, 1, 4, 7, 9, 10], yticks=[-1, 0, 1])
    right.text(0.55, -0.54, r"Stable band $|0.8-0.2K_p|<1$", color=BLUE, fontsize=8)
    save(fig, folder, "feedback")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "figures")
    parser.add_argument("--style-kernel", type=Path, help="optional host figure-style helper")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    set_style(args.style_kernel)
    for plot in (directions, principal_axes, learning_rates, calibration, feedback):
        plot(args.output)


if __name__ == "__main__":
    main()
