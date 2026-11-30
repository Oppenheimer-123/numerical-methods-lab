"""Reproduce the convergence comparison for the positive root of x² − 2."""

import argparse
import csv
import math
from decimal import Decimal, localcontext
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # The example also runs without a display.

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from root_finding import RootResult, bisection, newton

FIGURE_NAME = "root_finding_comparison"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[1] / "figures"
STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 10,
    "axes.labelsize": 10,
    "axes.titlesize": 10,
    "axes.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 9,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "none",
    "legend.framealpha": 1,
    "figure.facecolor": "white",
    "svg.fonttype": "none",
    "svg.hashsalt": FIGURE_NAME,
    "pdf.fonttype": 42,
    "savefig.dpi": 600,
    "savefig.bbox": None,
}
BISECTION_COLOR = "#40648A"
NEWTON_COLOR = "#A54313"
REFERENCE_COLOR = "#626774"


def equation(x: float) -> float:
    return x * x - 2.0


def derivative(x: float) -> float:
    return 2.0 * x


def absolute_errors(result: RootResult) -> list[float]:
    """Measure each binary64 iterate against an 80-digit reference."""
    with localcontext() as context:
        context.prec = 80
        reference = Decimal(2).sqrt()
        return [
            float(abs(Decimal.from_float(step.x) - reference))
            for step in result.history
        ]


def write_history(
    path: Path, results: dict[str, RootResult], errors: dict[str, list[float]]
) -> None:
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file, lineterminator="\n")
        writer.writerow(
            ["method", "iteration", "x", "f_x", "absolute_error", "error_bound"]
        )
        for method, result in results.items():
            for step, error in zip(result.history, errors[method], strict=True):
                writer.writerow(
                    [method, step.iteration, step.x, step.fx, error, step.error_bound]
                )


def plot_comparison(
    output_dir: Path, results: dict[str, RootResult], errors: dict[str, list[float]]
) -> None:
    with matplotlib.rc_context(STYLE):
        fig, (forward, local) = plt.subplots(
            ncols=2, figsize=(183 / 25.4, 85 / 25.4), layout="constrained"
        )

        bisect_steps = results["Bisection"].history
        forward.semilogy(
            [step.iteration for step in bisect_steps],
            [step.error_bound for step in bisect_steps],
            linestyle="--", linewidth=1, color=REFERENCE_COLOR,
            label="Bisection bound",
        )
        for method, color, marker in [
            ("Bisection", BISECTION_COLOR, "o"),
            ("Newton", NEWTON_COLOR, "D"),
        ]:
            forward.semilogy(
                [step.iteration for step in results[method].history],
                errors[method], marker=marker, markersize=3.3,
                markeredgewidth=0, color=color, linewidth=1.4, label=method,
            )
        forward.set_title(r"$\mathbf{a}$  Forward error by iteration", loc="left", pad=8)
        forward.set(xlabel=r"Iteration $k$", ylabel=r"Absolute error $|x_k-\sqrt{2}|$")
        forward.xaxis.set_major_locator(MaxNLocator(integer=True))
        forward.legend(loc="upper right")

        newton_errors = errors["Newton"]
        half_ulp = math.ulp(math.sqrt(2)) / 2
        # Limit the comparison guide to where its prediction is above rounding scale.
        coefficient = 1 / (2 * math.sqrt(2))
        model_domain = [
            error for error in newton_errors[:-1]
            if coefficient * error**2 >= 16 * half_ulp
        ]
        guide = [min(model_domain), max(model_domain)]
        local.loglog(
            guide, [coefficient * error**2 for error in guide],
            linestyle="--", linewidth=1.2, color=REFERENCE_COLOR,
            label=r"$e_k^2/(2\sqrt{2})$ guide",
        )
        local.axhline(
            half_ulp, linestyle=":", linewidth=1, color=REFERENCE_COLOR,
            label=r"Half an ulp at $\sqrt{2}$",
        )
        local.loglog(
            newton_errors[:-1], newton_errors[1:], linestyle="none",
            marker="D", markersize=4.5, markeredgewidth=0,
            color=NEWTON_COLOR, label="Newton updates",
        )
        local.set_title(r"$\mathbf{b}$  Newton's local error map", loc="left", pad=8)
        local.set(xlabel=r"Error before update $e_k$", ylabel=r"Error after update $e_{k+1}$")
        local.legend(loc="upper left")

        for ax in (forward, local):
            ax.grid(axis="y", color="#E4E8ED", linewidth=0.65)
            ax.set_axisbelow(True)
            ax.margins(x=0.06, y=0.07)

        fig.savefig(output_dir / f"{FIGURE_NAME}.png", dpi=600)
        fig.savefig(output_dir / f"{FIGURE_NAME}.pdf", metadata={"CreationDate": None})
        fig.savefig(output_dir / f"{FIGURE_NAME}.svg", metadata={"Date": None})
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    results = {
        "Bisection": bisection(equation, 1.0, 2.0, atol=1e-12, rtol=0.0, max_iter=100),
        "Newton": newton(
            equation, derivative, 1.5, atol=1e-12, rtol=0.0, ftol=1e-12, max_iter=100
        ),
    }
    if not all(result.converged for result in results.values()):
        raise RuntimeError("Both methods must converge before exporting this comparison.")
    errors = {method: absolute_errors(result) for method, result in results.items()}

    print(f"{'Method':<10} {'Iterations':>10} {'Root estimate':>19} {'Error':>11} {'Residual':>11}")
    for method, result in results.items():
        residual = abs(result.history[-1].fx)
        print(
            f"{method:<10} {result.iterations:>10} {result.root:>19.16f}"
            f" {errors[method][-1]:>11.3e} {residual:>11.3e}"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_history(args.output_dir / "root_finding_history.csv", results, errors)
    plot_comparison(args.output_dir, results, errors)


if __name__ == "__main__":
    main()
