"""Generate shared gradient descent checks from Python runs and recorded experiments."""

import argparse
from dataclasses import asdict
from fractions import Fraction
import json
import math
from pathlib import Path

from numerical_lab.gradient_descent import simulate, symmetric_steps

WEBSITE = Path(__file__).resolve().parents[1]
SECTION = WEBSITE.parent / "chapters/02-optimization/2.1-gradient-descent"
OUTPUT = WEBSITE / "src/data/gradient-benchmarks.json"


def sample(name, a, eta, x0=2, iterations=4, tolerance=1e-8):
    run = simulate(a, eta, x0, iterations, tolerance)
    return {
        "name": name,
        "inputs": {
            "a": a, "eta": eta, "x0": x0,
            "iterations": iterations, "tolerance": tolerance,
        },
        "expected": {
            "r": run.multiplier,
            "q": run.contraction,
            "regime": run.regime,
            "stability": run.stability,
            "actualIterations": run.actual_iterations,
            "stopReason": run.stop_reason,
            "records": [asdict(point) for point in run.records],
        },
    }


def check_thresholds(rows):
    """Check the reported first hits using exact dyadic inequalities."""
    for row in rows:
        a, eta, start, tolerance = (row[key] for key in ("a", "eta", "x0", "tolerance"))
        curvature, step, x0, target = map(Fraction, (a, eta, start, tolerance))
        q = abs(1 - curvature * step)
        n = row["theoretical_first_hit"]
        if not abs(x0) * q**n <= target < abs(x0) * q**(n - 1):
            raise ValueError(f"Invalid theoretical count for eta={eta}.")
        run = simulate(a, eta, start, row["horizon"], tolerance)
        if not run.actual_iterations == row["actual_first_hit"] == n:
            raise ValueError(f"Observed first hit changed for eta={eta}. Rerun the experiment.")


def build():
    report = json.loads((SECTION / "results/summary.json").read_text(encoding="utf-8"))
    check_thresholds(report["recommended_thresholds"])
    cases = [
        sample("monotone", 2, 0.25),
        sample("one-step", 2, 0.5),
        sample("oscillatory convergence", 2, 0.75),
        sample("sustained oscillation", 2, 1),
        sample("oscillatory divergence", 2, 1.1),
        sample("zero step", 2, 0),
        sample("zero initial point in an unstable system", 2, 1.1, x0=0),
        sample("negative initial point", 2.5, 0.18, x0=-1.3),
        sample("zero-step horizon", 2, 0.5, iterations=0),
        sample("initial state already within tolerance", 2, 0, tolerance=2),
        sample("target before final row", 2, 0.25, tolerance=0.5),
        sample("iteration budget before target", 2, 0.25, iterations=1, tolerance=0.5),
        sample("below the one-step boundary", 2, math.nextafter(0.5, 0)),
        sample("above the one-step boundary", 2, math.nextafter(0.5, 1)),
        sample("below the sustained boundary", 2, math.nextafter(1, 0)),
        sample("above the sustained boundary", 2, math.nextafter(1, 2)),
        sample("rounded product looks like the one-step boundary", 3, 1 / 3),
        sample("rounded product looks like the sustained boundary", 3, 2 / 3),
        sample("below the rounded tolerance", 1, 0.3, tolerance=math.nextafter(1.4, 0)),
        sample("at the rounded tolerance", 1, 0.3, tolerance=1.4),
        sample("above the rounded tolerance", 1, 0.3, tolerance=math.nextafter(1.4, math.inf)),
        sample("step too small for observable motion", 1, math.ulp(0), x0=1, tolerance=0.5),
        sample("nonfinite gradient and objective", 1e308, 1e308, x0=10),
        sample("nonfinite update", 2, 1e308),
        sample("finite objective after an overflowing naive square", 1e-308, 1, x0=1e200, iterations=0),
        sample("finite objective after an underflowing naive square", 1e300, 0, x0=1e-200, iterations=0),
    ]
    symmetric = [
        {"a": a, "alpha": alpha, "etas": symmetric_steps(a, alpha)}
        for a, alpha in ((2, 0.5), (4, 0.75), (2.5, 0.32), (0.7, 0.1))
    ]
    experiments = {key: value for key, value in report.items() if key != "theory_versus_numerical"}
    experiments["thresholds"] = report["theory_versus_numerical"]
    return {
        "schema_version": 1,
        "experiments": experiments,
        "cases": cases,
        "symmetric_steps": symmetric,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify that the stored fixture is current")
    args = parser.parse_args()
    data = build()
    text = json.dumps(data, allow_nan=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != text:
            parser.exit(1, "The gradient benchmark fixture is stale. Regenerate it before testing.\n")
        print(f"Verified the stored fixture with {len(data['cases'])} Python trajectories.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {len(data['cases'])} Python trajectories to {OUTPUT}.")


if __name__ == "__main__":
    main()
