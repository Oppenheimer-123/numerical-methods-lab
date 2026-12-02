"""Generate publication-style figures from the QEB run's CSV files."""

import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, ScalarFormatter
import numpy as np

HERE = Path(__file__).resolve().parent
METHODS = {
    "bisection": ("Bisection", "#416685", "o"),
    "newton": ("Newton", "#695481", "v"),
    "safeguarded_newton": ("Safeguarded Newton", "#356B61", "P"),
    "brent": ("Brent", "#74767E", "x"),
    "interval_newton": ("Interval Newton", "#98712C", "^"),
    "average_slope": ("Average slope", "#497E9E", "s"),
    "qeb": ("QEB", "#932948", "D"),
}
CASES = {
    "sqrt2": (r"$x^2-2$", "#4B6B8C", "o"),
    "cos_x": (r"$\cos x-x$", "#767383", "P"),
    "exp2": (r"$e^x-2$", "#B56B35", "s"),
    "newton_cycle": (r"$x^3-2x+2$", "#4E7460", "^"),
    "odd_multiple": (r"$x^3$", "#932948", "D"),
    "non_lipschitz": (r"$x+x\sqrt{|x|}$", "#686E7E", "x"),
    "fifth": (r"$x^5-x-1$", "#785E91", "v"),
    "sin_half": (r"$\sin x-0.5$", "#447F8F", "X"),
}
STYLE = {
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
    "lines.linewidth": 1.25,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "svg.hashsalt": "qeb-v1",
    "savefig.dpi": 600,
    "savefig.bbox": None,
}
THRESHOLD = "#777A83"


def read(directory: Path, name: str) -> list[dict[str, str]]:
    with (directory / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def figure(height_mm=88, **kwargs):
    return plt.subplots(
        1, 2, figsize=(183 / 25.4, height_mm / 25.4), layout="constrained", **kwargs
    )


def title(ax, panel: str, text: str) -> None:
    ax.set_title(r"$\mathbf{" + panel + "}$  " + text, loc="left", pad=8)


def grid(ax) -> None:
    ax.grid(axis="y", color="#E5E8ED", linewidth=0.55)
    ax.set_axisbelow(True)
    ax.margins(x=0.055, y=0.085)


def save(fig, directory: Path, name: str) -> None:
    fig.savefig(directory / f"{name}.png", dpi=600)
    fig.savefig(directory / f"{name}.pdf", metadata={"CreationDate": None})
    svg = directory / f"{name}.svg"
    fig.savefig(svg, metadata={"Date": None})
    # Preserve SVG geometry while making generated path lines Git-friendly.
    text = svg.read_text(encoding="utf-8")
    svg.write_text("\n".join(line.rstrip() for line in text.splitlines())+"\n",
                   encoding="utf-8", newline="\n")
    plt.close(fig)


def overview(out: Path, trace: list[dict], case_data: list[dict]) -> None:
    """Show the analytic envelopes and actual first retained intervals."""
    fig, (curves, brackets) = figure(86, gridspec_kw={"width_ratios": (1.12, 1)})
    case = next(row for row in case_data if row["case"] == "sqrt2")
    root = float(case["reference_roots"])
    first = {row["method"]: row for row in trace
             if row["suite"] == "comparison" and row["case"] == "sqrt2"
             and row["iteration"] == "1" and row["left"]}
    left, right = (float(first["qeb"][k]) for k in ("left", "right"))
    x = np.linspace(1.29, 1.5, 240)
    z = x - 1.5
    f = x*x - 2
    low = 0.25+3*z-z*z
    curves.axhline(0, color="#ACAEB5", linewidth=0.75)
    curves.axvspan(left, right, color="#F0D7E0", label="QEB interval")
    curves.fill_between(x, low, f, color="#D6E2EC", alpha=0.65)
    curves.plot(x, low, color="#50718D", linestyle="--", label=r"$Q_-$")
    curves.plot(x, f, color="#151C28", label=r"$f(x)=Q_+(x)$", linewidth=1.15)
    curves.plot(root, 0, "o", color=METHODS["qeb"][1], markersize=4, label="Reference root")
    title(curves, "a", "First quadratic envelope")
    curves.set(xlabel=r"$x$", ylabel="Function value")
    curves.legend(loc="lower right", ncols=2)
    grid(curves)

    bracket_ids = ("qeb", "average_slope", "interval_newton", "bisection")
    for i, key in enumerate(bracket_ids):
        left, right = (float(first[key][name]) for name in ("left", "right"))
        brackets.plot((left, right), (i, i), "-o", color=METHODS[key][1],
                      markersize=3.3, linewidth=1.8)
    brackets.axvline(root, color=THRESHOLD, linestyle=":", linewidth=0.9,
                      label="Reference root")
    brackets.legend(loc="lower left")
    brackets.set_yticks(range(len(bracket_ids)), [METHODS[key][0] for key in bracket_ids])
    brackets.set(xlabel="Bracket endpoints", ylim=(-0.55, 3.55), xlim=(0.97, 1.53))
    title(brackets, "b", "First retained intervals")
    save(fig, out, "01_enclosure")


def progression(out: Path, trace: list[dict]) -> None:
    fig, (width, error) = figure(105)
    handles, labels = [], []
    for method, (label, color, marker) in METHODS.items():
        rows = [r for r in trace if r["suite"] == "comparison"
                and r["case"] == "sqrt2" and r["method"] == method]
        for ax, xkey, ykey in ((width, "iteration", "width"), (error, "n_f", "absolute_error")):
            points = [(float(row[xkey]), float(row[ykey])) for row in rows
                      if row[ykey] and float(row[ykey]) > 0]
            if points:
                x, y = zip(*points)
                ax.semilogy(x, y, color=color, marker=marker, markersize=3,
                            markevery=max(1, len(x)//12), alpha=0.96,
                            linewidth=1.7 if method == "qeb" else 1.1)
        handles.append(Line2D([0], [0], color=color, marker=marker, markersize=4))
        labels.append(label)
    title(width, "a", "Width on the square-root case")
    width.set(xlabel="Outer iteration", ylabel="Retained interval width")
    width.axhline(2e-12, color=THRESHOLD, linestyle=":", linewidth=0.8)
    title(error, "b", "Accuracy by function calls")
    error.set(xlabel=r"Function calls $N_f$", ylabel="Absolute root error")
    error.axhline(1e-12, color=THRESHOLD, linestyle=":", linewidth=0.8)
    for ax in (width, error):
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        grid(ax)
    fig.legend(handles, labels, loc="outside lower center", ncols=4)
    save(fig, out, "02_convergence")


def cost_overview(out: Path, summaries: list[dict]) -> None:
    fig, (cost, matrix) = figure(109, gridspec_kw={"width_ratios": (0.85, 1.28)})
    selected = [r for r in summaries if r["suite"] == "comparison" and r["group"] == "primary"]
    index = {(r["case"], r["method"]): r for r in selected}
    ids = list(METHODS)
    counters = (
        (r"$f$", "#365B7D", "o", ("n_f",)),
        (r"$f'$", "#88679B", "^", ("n_df",)),
        ("Bound/range", "#626F72", "s", ("n_lipschitz", "n_derivative_range")),
    )
    for j, (label, color, marker, keys) in enumerate(counters):
        count = [median(sum(int(index[c, m][k]) for k in keys) for c in CASES) for m in ids]
        cost.scatter(count, np.arange(len(ids)) + (j-1)*0.16, s=23, label=label,
                     c=color, marker=marker, linewidths=0.25)
    title(cost, "a", "Median callback counts")
    cost.set(xlabel="Calls per case", ylim=(len(ids)-0.45, -0.55))
    cost.set_yticks(range(len(ids)), [METHODS[m][0] for m in ids])
    cost.grid(axis="x", color="#E5E8ED", linewidth=0.55)
    cost.set_axisbelow(True)
    cost.legend(loc="lower right")

    values = np.array([[int(index[c, m]["n_f"]) for m in ids] for c in CASES])
    heat = matrix.imshow(values, cmap="Blues", aspect="auto", vmin=0, vmax=values.max())
    for i, c in enumerate(CASES):
        for j, m in enumerate(ids):
            value = values[i, j]
            missed = "*" if index[c, m]["meets_reference_target"] == "False" else ""
            matrix.text(j, i, f"{value}{missed}", ha="center", va="center", fontsize=8,
                        color="white" if heat.norm(value) >= 0.60 else "#122936")
    title(matrix, "b", "Function calls by test problem")
    matrix.set_xticks(range(len(ids)), ("Bisec.", "Newton", "Safe N.", "Brent", "Int. N.", "Avg. S.", "QEB"),
                     rotation=35, ha="right", rotation_mode="anchor")
    matrix.set_yticks(range(len(CASES)), [label for label, _, _ in CASES.values()])
    matrix.tick_params(length=0)
    matrix.spines[["left", "bottom"]].set_visible(False)
    fig.colorbar(heat, ax=matrix, label=r"Function calls $N_f$", shrink=0.84)
    save(fig, out, "03_costs")


def sensitivity(out: Path, summaries: list[dict], trace: list[dict]) -> None:
    fig, (first_shrink, calls) = figure(103)
    one = {(r["case"], r["multiplier"]): r for r in trace if r["suite"] == "sensitivity"
           and r["iteration"] == "1"}
    for case, (label, color, marker) in CASES.items():
        rows = sorted((r for r in summaries if r["suite"] == "sensitivity" and r["case"] == case),
                      key=lambda r: int(r["multiplier"]))
        if not rows:
            continue
        factors = [int(r["multiplier"]) for r in rows]
        widths = [float(one[case, r["multiplier"]]["width"]) /
                  (float(r["initial_right"])-float(r["initial_left"])) for r in rows]
        first_shrink.semilogy(factors, widths, color=color, marker=marker, markersize=3)
        calls.plot(factors, [int(r["n_f"]) for r in rows], color=color, marker=marker,
                   markersize=3, label=label)
    first_shrink.axhline(0.5, color=THRESHOLD, linestyle=":", linewidth=0.8)
    first_shrink.set(ylabel=r"First width ratio $w_1/w_0$")
    calls.set(ylabel=r"Total function calls $N_f$")
    title(first_shrink, "a", "First-step contraction")
    title(calls, "b", "Work to termination")
    for ax in (first_shrink, calls):
        ax.set(xscale="log", xlabel=r"Lipschitz multiplier $\lambda$")
        ax.set_xticks([1, 2, 5, 10, 50, 100])
        ax.xaxis.set_major_formatter(ScalarFormatter())
        grid(ax)
    handles, labels = calls.get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=4)
    save(fig, out, "04_lipschitz")


def orders(out: Path, data: list[dict]) -> None:
    fig, (order, ratio) = figure(99)
    for case in ("sqrt2", "exp2", "odd_multiple"):
        label, color, marker = CASES[case]
        rows = [r for r in data if r["case"] == case]
        x = [float(r["width"]) for r in rows]
        order.semilogx(x, [float(r["empirical_order"]) for r in rows], "-",
                       label=label, color=color, marker=marker, markersize=3.5)
        ratio.loglog(x, [float(r["quadratic_ratio"]) for r in rows], "-",
                     color=color, marker=marker, markersize=3.5)
    order.axhline(2, color=THRESHOLD, linewidth=0.8, linestyle=":")
    order.set(ylabel=r"Empirical order $p_n$")
    ratio.set(ylabel=r"Width ratio $w_{n+1}/w_n^2$")
    title(order, "a", "Observed width order")
    title(ratio, "b", "Quadratic width ratio")
    for ax in (order, ratio):
        ax.set(xlabel=r"Current width $w_n$")
        ax.invert_xaxis()
        grid(ax)
    handles, labels = order.get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncols=3)
    save(fig, out, "05_width_order")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=HERE / "results")
    parser.add_argument("--output-dir", type=Path, default=HERE / "figures")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    history = read(args.results_dir, "history.csv")
    summary = read(args.results_dir, "summary.csv")
    with mpl.rc_context(STYLE):
        overview(args.output_dir, history, read(args.results_dir, "cases.csv"))
        progression(args.output_dir, history)
        cost_overview(args.output_dir, summary)
        sensitivity(args.output_dir, summary, history)
        orders(args.output_dir, read(args.results_dir, "width_order.csv"))


if __name__ == "__main__":
    main()
