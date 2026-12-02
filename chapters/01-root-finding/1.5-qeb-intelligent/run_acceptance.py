"""Run the V1.1 acceptance cases, write JSON, and render two live examples."""

import argparse
import json
from pathlib import Path

from root_finding.intelligent import solve
from root_finding.intelligent.__main__ import result_record
from root_finding.intelligent.plotting import plot_result

HERE = Path(__file__).resolve().parent
CASES = (
    ("sqrt2", "x**2 - 2", (1, 2), "auto", "1e-8"),
    ("exponential", "exp(x) - 2", (0, 1), "auto", "1e-8"),
    ("cosine", "cos(x) - x", (0, 1), "auto", "1e-8"),
    ("logarithm", "log(x) - 1", (1, 4), "auto", "1e-8"),
    ("odd_multiple", "x**3", (-1, 2), "auto", "1e-8"),
    ("absolute", "abs(x) - 1", (0, 2), "auto", "1e-8"),
    ("pole", "1/x", (-1, 1), "auto", "1e-8"),
    ("sqrt2_compare", "x**2 - 2", (1, 2), "compare", "1e-8"),
    ("logarithm_qeb", "log(x) - 1", (1, 4), "qeb", "1e-8"),
    ("sqrt2_certified", "x**2 - 2", (1, 2), "certified", "1e-24"),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    results_dir = output / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for name, formula, interval, mode, tolerance in CASES:
        result = solve(formula, interval, tolerance, mode)
        record = result_record(result)
        record["case"] = name
        if name in ("sqrt2_compare", "logarithm_qeb"):
            record["plots"] = [
                path.resolve().relative_to(output).as_posix()
                for path in plot_result(result, output / "figures" / name)
            ]
        elif name == "pole":
            record["plots"] = [str(p) for p in plot_result(result, output / "figures" / name)]
        records.append(record)
        run = result.selected
        selected = run.algorithm if run else "-"
        estimate = float(run.root) if run and run.root is not None else "-"
        print(f"{name:18} {selected:16} {str(estimate):22} {result.reason}")
    (results_dir / "acceptance.json").write_text(
        json.dumps(records, ensure_ascii=True, allow_nan=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


if __name__ == "__main__":
    main()
