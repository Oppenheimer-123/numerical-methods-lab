"""Run the QEB benchmark and retain data for every method and case."""

import argparse
import csv
from fractions import Fraction
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
from random import Random
from statistics import median, quantiles
from time import perf_counter_ns

import mpmath as mp

from baselines import BASELINES, compare_method
from cases import CERTIFIED, PRIMARY, STRESS, Case, outward
from root_finding.qeb import qeb
from root_finding.qeb_certified import qeb_polynomial

SEED = 20261201
MAX_ITER = 100
FACTORS = (1, 2, 5, 10, 50, 100)
EXPERIMENT_METHODS = (*BASELINES, "qeb")
COUNTS = ("n_f", "n_df", "n_lipschitz", "n_derivative_range")
EXTRA_COSTS = (
    "n_endpoint_f", "n_accelerated", "n_fallback",
    "n_lipschitz_ns", "n_derivative_range_ns",
)


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def costs_of(costs: object | None) -> dict:
    return {name: getattr(costs, name, 0) for name in (*COUNTS, *EXTRA_COSTS)}


def invoke(case: Case, method: str, lipschitz):
    """Count actual callbacks even if a method rejects the input."""
    totals = dict.fromkeys(COUNTS, 0)

    def counted(callback, key):
        if callback is None:
            return None

        def measure(*args):
            totals[key] += 1
            return callback(*args)

        return measure

    f = counted(case.f, "n_f")
    df = counted(case.df, "n_df")
    bound = counted(lipschitz, "n_lipschitz")
    rng = counted(case.derivative_range, "n_derivative_range")
    start = perf_counter_ns()
    try:
        if method == "qeb":
            result = qeb(f, *case.interval, df=df, lipschitz=bound,
                         atol=case.atol, max_iter=MAX_ITER)
        else:
            result = compare_method(
                method, f, *case.interval, df=df, lipschitz=bound,
                derivative_range=rng, x0=case.newton_start, atol=case.atol, max_iter=MAX_ITER,
            )
    except (ValueError, ArithmeticError) as error:
        return None, totals, perf_counter_ns() - start, f"{type(error).__name__}: {error}"
    return result, totals, perf_counter_ns() - start, ""


def scaled_bound(case: Case, factor: int):
    if case.lipschitz is None or factor == 1:
        return case.lipschitz

    def bound(u: float, v: float) -> float | None:
        base = case.lipschitz(u, v)
        return None if base is None else outward(Fraction(base) * factor)

    return bound


def error_at(point: float | None, refs: tuple) -> float | None:
    if point is None or not math.isfinite(point) or not refs:
        return None
    return float(min(abs(mp.mpf(point) - reference) for reference in refs))


def interval_stats(interval, refs) -> dict:
    if interval is None:
        return dict(left=None, right=None, width=None, reference_in_interval=None)
    low, high = interval
    return dict(
        left=low, right=high, width=high-low,
        reference_in_interval=(
            any(mp.mpf(low) <= reference <= mp.mpf(high) for reference in refs)
            if refs else None
        ),
    )


def width_exact(interval) -> Fraction:
    return Fraction(interval[1]) - Fraction(interval[0])


def inspect_step(interval, half, prior, refs, check_half: bool) -> dict:
    metrics = dict(nested=None, half_rule_exact=None, half_rule_with_roundoff=None,
                   all_retained_reference_roots=None)
    if interval is None or prior is None:
        return metrics
    a, b = interval
    u, v = prior
    metrics["nested"] = u <= a <= b <= v
    if check_half and half is not None:
        width = width_exact(interval)
        limit = width_exact(prior) / 2
        slack = max(Fraction(math.ulp(x)) for x in prior) / 2
        metrics["half_rule_exact"] = width <= limit
        metrics["half_rule_with_roundoff"] = width <= limit + slack
        in_half = [r for r in refs if mp.mpf(half[0]) <= r <= mp.mpf(half[1])]
        if in_half:
            metrics["all_retained_reference_roots"] = all(mp.mpf(a) <= r <= mp.mpf(b) for r in in_half)
    return metrics


def trace(result, ids: dict, refs: tuple) -> list[dict]:
    rows = []
    prior = None
    for step in result.history:
        interval = step.interval
        half = getattr(step, "half_interval", None)
        trial = getattr(step, "trial_interval", None)
        point = getattr(step, "root", None)
        if point is None and interval is not None:
            point = interval[0] + (interval[1] - interval[0]) / 2
        if ids["method"] == "qeb" and step.iteration == result.iterations:
            point = result.root
        checked = inspect_step(
            interval, half, prior, refs,
            ids["method"] == "qeb" and step.reason != "computed_zero",
        )
        rows.append({
            **ids, "iteration": step.iteration,
            "kind": getattr(step, "kind", "iteration"),
            "estimate": point, "absolute_error": error_at(point, refs),
            **interval_stats(interval, refs), "step_reason": step.reason,
            "accelerated": step.used_acceleration,
            "half_left": None if half is None else half[0],
            "half_right": None if half is None else half[1],
            "trial_left": None if trial is None else trial[0],
            "trial_right": None if trial is None else trial[1],
            "trial_contains_reference": interval_stats(trial, refs)["reference_in_interval"],
            **checked, **costs_of(step.costs),
        })
        if interval is not None:
            prior = interval
    return rows


def sample(case: Case, method: str, suite: str, factor: int, repeats: int, refs: tuple):
    ids = dict(suite=suite, case=case.key, group=case.group, method=method, multiplier=factor)
    bound = scaled_bound(case, factor)
    # A warm-up also supplies the deterministic result for trace and cost export.
    result, counts, _, exception = invoke(case, method, bound)
    timed = [invoke(case, method, bound) for _ in range(repeats)]
    elapsed = [run[2] for run in timed]
    phase_times = [
        costs_of(run[0].costs if run[0] is not None else None) for run in timed
    ]
    quartiles = quantiles(elapsed, n=4, method="inclusive")

    if result is not None:
        root, interval = result.root, result.interval
        full_costs = costs_of(result.costs)
        if any(full_costs[key] != counts[key] for key in COUNTS):
            raise AssertionError(f"Callback accounting mismatch for {case.key}/{method}.")
    else:
        root, interval = None, None
        full_costs = costs_of(None)
    full_costs.update(counts)

    error = error_at(root, refs)
    verified_accuracy = error is not None and error <= case.atol
    initial_member = root is not None and case.interval[0] <= root <= case.interval[1]
    reason = result.reason if result is not None else (
        "invalid_bracket" if not case.valid_bracket and method != "newton" else "exception"
    )
    records = trace(result, ids, refs) if result is not None else []
    return ({
        **ids, "target_atol": case.atol,
        "initial_left": case.interval[0], "initial_right": case.interval[1],
        "supplied_x0": case.newton_start,
        "converged": result.converged if result is not None else False,
        "meets_reference_target": verified_accuracy and initial_member,
        "estimate_in_initial_interval": initial_member,
        "reason": reason, "exception": exception,
        "iterations": result.iterations if result is not None else None,
        "estimate": root, "absolute_error": error,
        "residual": abs(case.f(root)) if root is not None and math.isfinite(root) else None,
        "reported_error_bound": result.error_bound if result is not None else None,
        **interval_stats(interval, refs), **full_costs,
        "nested_violations": sum(row["nested"] is False for row in records),
        "strict_half_violations": sum(row["half_rule_exact"] is False for row in records),
        "half_violations_beyond_roundoff": sum(row["half_rule_with_roundoff"] is False for row in records),
        "retained_reference_violations": sum(row["all_retained_reference_roots"] is False for row in records),
        "rejected_trial_reference_misses": sum(row["trial_contains_reference"] is False for row in records),
        "runtime_median_ns": median(elapsed), "runtime_q1_ns": quartiles[0],
        "runtime_q3_ns": quartiles[2],
        "lipschitz_runtime_median_ns": median(row["n_lipschitz_ns"] for row in phase_times),
        "derivative_range_runtime_median_ns": median(row["n_derivative_range_ns"] for row in phase_times),
    }, records, [
        {**ids, "repeat": i, "runtime_ns": ns, "lipschitz_ns": phase["n_lipschitz_ns"],
         "derivative_range_ns": phase["n_derivative_range_ns"]}
        for i, (ns, phase) in enumerate(zip(elapsed, phase_times, strict=True), start=1)
    ])


def width_order(rows: list[dict]) -> list[dict]:
    """Keep only nonzero, well-resolved widths for consecutive accelerated steps."""
    out = []
    sequences: dict[tuple, list[dict]] = {}
    for row in rows:
        if row["method"] == "qeb" and row["suite"] == "comparison" and row["group"] == "primary":
            sequences.setdefault((row["case"], row["method"]), []).append(row)
    for (case, _), seq in sequences.items():
        for prev, current, following in zip(seq, seq[1:], seq[2:]):
            if not (current["accelerated"] and following["accelerated"]):
                continue
            states = (prev, current, following)
            if any(row["width"] is None or row["width"] <= 128 * max(
                math.ulp(row["left"]), math.ulp(row["right"])
            ) for row in states):
                continue
            w0, w1, w2 = (row["width"] for row in states)
            if not w0 > w1 > w2 > 0:
                continue
            out.append(dict(
                case=case, iteration=current["iteration"], width_before=w0,
                width=w1, width_after=w2,
                empirical_order=math.log(w2/w1)/math.log(w1/w0),
                quadratic_ratio=w2/(w1*w1),
                simple_root=case not in {"odd_multiple"},
            ))
    return out


def certified_rows() -> list[dict]:
    rows = []
    tolerance = Fraction(1, 10**24)
    for case, coeff, lo, hi in CERTIFIED:
        result = qeb_polynomial(coeff, lo, hi, atol=tolerance)
        for step in result.history:
            left, right = step.interval
            rows.append(dict(case=case, iteration=step.iteration, left=left, right=right,
                             width=str(right-left), width_float=float(right-left),
                             step_reason=step.reason, final=step.iteration == result.iterations,
                             converged=result.converged, tolerance=tolerance))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--repeats", type=int, default=15)
    args = parser.parse_args()
    if args.repeats < 3:
        parser.error("--repeats must be at least 3")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    with mp.workdps(100):
        references = {case.key: case.references() for case in (*PRIMARY, *STRESS)}
        jobs = [(case, name, "comparison", 1)
                for case in (*PRIMARY, *STRESS) for name in EXPERIMENT_METHODS]
        jobs += [(case, "qeb", "sensitivity", factor)
                 for case in PRIMARY if case.lipschitz is not None for factor in FACTORS]
        Random(SEED).shuffle(jobs)
        summaries, history, timings = [], [], []
        for case, method, suite, factor in jobs:
            summary, records, times = sample(case, method, suite, factor, args.repeats, references[case.key])
            summaries.append(summary)
            history.extend(records)
            timings.extend(times)
        cases = [
            dict(case=case.key, label=case.label, group=case.group, a=case.interval[0],
                 b=case.interval[1], atol=case.atol, x0=case.newton_start,
                 valid_sign_bracket=case.valid_bracket, lipschitz_supplied=case.lipschitz is not None,
                 reference_method=case.source,
                 reference_roots=";".join(mp.nstr(value, 95) for value in references[case.key]))
            for case in (*PRIMARY, *STRESS)
        ]
    keys = lambda row: (row["suite"], row["group"], row["case"], row["method"], row["multiplier"])
    summaries.sort(key=keys)
    history.sort(key=lambda row: (*keys(row), row["iteration"]))
    timings.sort(key=lambda row: (*keys(row), row["repeat"]))
    write_csv(output / "cases.csv", cases)
    write_csv(output / "summary.csv", summaries)
    write_csv(output / "history.csv", history)
    write_csv(output / "timings.csv", timings)
    write_csv(output / "width_order.csv", width_order(history))
    write_csv(output / "certified.csv", certified_rows())
    configuration = dict(
        python=platform.python_version(), system=platform.system(), machine=platform.machine(),
        versions={key: version(key) for key in ("scipy", "numpy", "mpmath", "matplotlib", "pytest")},
        random_seed=SEED, timing_repetitions=args.repeats, timing_warmup=1,
        max_iter=MAX_ITER, reference_decimal_digits=100,
        method_ids=EXPERIMENT_METHODS, sensitivity_multipliers=FACTORS,
        certified_atol="1/1000000000000000000000000", certified_coordinate_grid_bits=160, model_radical_relative_bits=80,
    )
    (output / "configuration.json").write_text(json.dumps(configuration, indent=2)+"\n", encoding="utf-8")
    print(f"Recorded {len(summaries)} method/case runs and {len(timings)} repeated timings.")


if __name__ == "__main__":
    main()
