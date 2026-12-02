"""Command-line report for the expression-driven QEB interface."""

import argparse
from dataclasses import asdict
from fractions import Fraction
import json
from math import isfinite
from pathlib import Path
import sys

from . import IntelligentResult, solve


def _serializable(value):
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, float) and not isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _serializable(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_serializable(item) for item in value]
    return value


def result_record(result: IntelligentResult) -> dict:
    """Represent exact rational values in JSON as strings."""
    analysis = result.analysis
    return _serializable({
        "source": result.source,
        "variable": str(result.variable),
        "expression": str(result.expression),
        "first_derivative": str(result.first_derivative),
        "second_derivative": str(result.second_derivative) if result.second_derivative is not None else None,
        "interval": analysis.interval,
        "tolerance": result.tolerance,
        "domain_conditions": analysis.domain_conditions,
        "proofs": {name: asdict(getattr(analysis, name)) for name in (
            "domain", "continuity", "differentiability", "opposite_signs", "monotonicity", "unique_root",
        )},
        "endpoints": [
            dict(x=endpoint.x, approximate=endpoint.approximate, sign=endpoint.sign,
                 enclosure=endpoint.enclosure) for endpoint in analysis.endpoints
        ],
        "lipschitz": asdict(analysis.lipschitz),
        "mode": result.mode,
        "decision": result.decision,
        "reason": result.reason,
        "analysis_ns": result.analysis_ns,
        "runs": [asdict(run) for run in result.runs],
        "envelopes": [asdict(item) for item in result.envelopes],
        "skipped": result.skipped,
    })


def _human_text(report: dict) -> str:
    d2 = report["second_derivative"] or "not defined as a classical derivative throughout the interval"
    lines = [
        f"Input {report['source']}",
        f"f({report['variable']}) = {report['expression']}",
        f"f' = {report['first_derivative']}",
        f"f'' = {d2}",
        "Domain conditions  " + ", ".join(report["domain_conditions"]),
        "Analyzed interval  " + ", ".join(report["interval"]),
    ]
    for name, proof in report["proofs"].items():
        lines.append(f"{name}  {proof['status']}  {proof['basis']}")
    for end in report["endpoints"]:
        lines.append(f"endpoint {end['x']}  value {end['approximate']}  sign {end['sign']}")
    bound = report["lipschitz"]
    lines.extend((
        f"Lipschitz  {bound['status']}  L = {bound['value']}",
        f"Bound basis  {bound['basis']}",
        f"Decision  {report['decision']}",
        f"Primary reason  {report['reason']}",
        f"Analysis time  {report['analysis_ns']/1e6:.3f} ms",
    ))
    for run in report["runs"]:
        lines.extend((
            "",
            f"{run['algorithm']}  converged={run['converged']}  reason={run['reason']}",
            f"root={run['root']}  interval={run['interval']}  error_bound={run['error_bound']}  certified={run['certified']}",
            f"f calls={run['n_f']}  derivative calls={run['n_df']}  bound requests={run['n_lipschitz']}  iterations={run['iterations']}",
            f"solver time  {run['elapsed_ns']/1e6:.3f} ms",
        ))
        if run["detail"]:
            lines.append(run["detail"])
    lines.extend("Skipped  " + item for item in report["skipped"])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expression", help="A quoted formula, e.g. 'cos(x) - x'")
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--tol", default="1e-8")
    parser.add_argument("--mode", choices=("auto", "qeb", "certified", "compare"), default="auto")
    parser.add_argument("--max-iter", type=int, default=100)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--plot-dir", type=Path)
    args = parser.parse_args()
    try:
        result = solve(args.expression, (args.left, args.right), args.tol, args.mode, max_iter=args.max_iter)
    except ValueError as error:
        parser.error(str(error))
    record = result_record(result)
    if args.plot_dir is not None:
        from .plotting import plot_result

        record["plots"] = [str(path) for path in plot_result(result, args.plot_dir)]
    if args.json:
        print(json.dumps(record, ensure_ascii=True, allow_nan=False, indent=2))
    else:
        lines = [_human_text(record), *record.get("plots", ())]
        encoding = sys.stdout.encoding or "utf-8"
        text = "\n".join(lines).encode(encoding, errors="backslashreplace").decode(encoding)
        print(text)


if __name__ == "__main__":
    main()
