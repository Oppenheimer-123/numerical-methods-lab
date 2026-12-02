"""Machine-readable reports and publication figures for root-finding experiments."""

from __future__ import annotations

import csv
from dataclasses import asdict
from fractions import Fraction
from io import BytesIO, StringIO
import json
from math import isfinite
from tempfile import TemporaryDirectory
from threading import Lock
from typing import TYPE_CHECKING
from zipfile import ZIP_DEFLATED, ZipFile

from root_finding.intelligent.__main__ import result_record

from . import APP_VERSION
from .root_finding import ROOT_METHODS

if TYPE_CHECKING:
    from root_finding.intelligent import SolverRun

    from .root_finding import RootExperiment

_SCHEMA = "numerical-methods-lab.root-finding"
_FORMATS = ("pdf", "svg", "png")
_FIGURE_LOCK = Lock()
_RUN_FIELDS = (
    "converged", "reason", "verification_status", "iterations", "elapsed_ns",
    "n_f", "n_df", "n_lipschitz", "root", "error_bound", "detail",
)
_CSV_FIELDS = (
    "row_type", "algorithm_id", "algorithm_version", *_RUN_FIELDS,
    "iteration", "estimate", "bracket_lower", "bracket_upper", "bracket_width",
    "residual", "sample",
)


def verification_status(run: SolverRun) -> str:
    """Describe the available evidence separately from numerical convergence."""
    if run.certified:
        return "certified"
    if run.reason in ("computed_zero_unverified", "numeric_interval_unverified"):
        return "unverified"
    if run.error_bound is not None or run.reason == "computed_zero":
        return "checked_float"
    return "floating_point"


def _number(value):
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, float) and not isfinite(value):
        return None
    return value


def _width(interval):
    if interval is None:
        return None
    lower, upper = interval
    return _number(upper - lower)


def _record(experiment: RootExperiment) -> dict:
    result = experiment.result
    report = result_record(result)
    runs = report.pop("runs")
    envelopes = report.pop("envelopes")
    report["existence"] = asdict(experiment.existence)
    for run, record in zip(result.runs, runs, strict=True):
        method_id = "certified" if run.algorithm == "qeb_certified" else run.algorithm
        spec = ROOT_METHODS.get(method_id)
        record.update(
            algorithm_id=run.algorithm,
            algorithm_version=spec.version if spec else None,
            verification_status=verification_status(run),
            bracket_width=_width(run.interval),
        )
        for point, row in zip(run.history, record["history"], strict=True):
            row["residual"] = _number(point.residual)
            row["bracket_width"] = _width(point.interval)
        last = run.history[-1] if run.history else None
        record["residual"] = _number(last.residual) if last and last.estimate == run.root else None
    return {
        "schema": _SCHEMA,
        "schema_version": 1,
        "app_version": APP_VERSION,
        "problem_type": "root_finding",
        "configuration": {
            "problem": {key: _number(value) for key, value in asdict(experiment.problem).items()},
            "mode": experiment.mode,
            "methods": experiment.methods,
            "repeats": experiment.repeats,
        },
        "analysis": report,
        "reference_root": _number(experiment.reference_root),
        "reference_note": experiment.reference_note,
        "timings_ns": {
            "whole_experiment": experiment.elapsed_ns,
            "analysis_samples": experiment.analysis_samples_ns,
            "solver_samples_by_algorithm": dict(experiment.timing_samples_ns),
        },
        "runs": runs,
        "envelopes": envelopes,
    }


def export_json(experiment: RootExperiment) -> bytes:
    """Export configuration, mathematical evidence, timings and iteration data."""
    return (json.dumps(_record(experiment), ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def _bracket_columns(row: dict) -> dict:
    left, right = row["interval"] or (None, None)
    return {
        "bracket_lower": left,
        "bracket_upper": right,
        "bracket_width": row["bracket_width"],
        "residual": row["residual"],
    }


def export_csv(experiment: RootExperiment) -> bytes:
    """Export algorithm summaries, iteration traces and individual timing samples."""
    record = _record(experiment)
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    if not record["runs"]:
        writer.writerow({"row_type": "outcome", "reason": experiment.result.reason})
    for run in record["runs"]:
        identity = {key: run[key] for key in ("algorithm_id", "algorithm_version")}
        writer.writerow({
            **identity, **_bracket_columns(run), "row_type": "run",
            **{key: run[key] for key in _RUN_FIELDS},
        })
        for point in run["history"]:
            writer.writerow({
                **identity, **_bracket_columns(point), "row_type": "iteration",
                "iteration": point["iteration"], "estimate": point["estimate"],
            })
        samples = experiment.timing_samples_ns.get(run["algorithm_id"], ())
        for i, elapsed in enumerate(samples, start=1):
            writer.writerow({**identity, "row_type": "solver_sample", "sample": i, "elapsed_ns": elapsed})
    for i, elapsed in enumerate(experiment.analysis_samples_ns, start=1):
        writer.writerow({"row_type": "analysis_sample", "sample": i, "elapsed_ns": elapsed})
    writer.writerow({"row_type": "experiment", "elapsed_ns": experiment.elapsed_ns})
    return output.getvalue().encode("utf-8")


def export_figures(
    experiment: RootExperiment, *, formats: tuple[str, ...] = _FORMATS,
) -> bytes | None:
    """Package applicable Matplotlib PDF, SVG and 600-dpi PNG plots in memory."""
    if not formats or any(extension not in _FORMATS for extension in formats):
        raise ValueError("Choose one or more of PDF, SVG, and PNG.")
    from root_finding.intelligent.plotting import plot_result

    output = BytesIO()
    with TemporaryDirectory(prefix="numerical-lab-figures-") as directory:
        with _FIGURE_LOCK:  # Matplotlib's rc_context changes interpreter-global style.
            paths = plot_result(experiment.result, directory)
        if not paths:
            return None
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
            for path in paths:
                if path.suffix[1:] in formats:
                    archive.write(path, arcname=path.name)
    return output.getvalue()
