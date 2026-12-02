"""Research exports retain measured data and its verification context."""

import csv
from fractions import Fraction
from io import BytesIO, StringIO
import json
from zipfile import ZipFile

import pytest

pytest.importorskip("sympy")

from numerical_lab.reporting import export_csv, export_figures, export_json
from numerical_lab.root_finding import RootProblem, run_root_experiment


@pytest.fixture(scope="module")
def comparison():
    return run_root_experiment(
        RootProblem("x**2 - 2", "1", "2"), mode="compare",
        methods=("bisection", "newton", "qeb"), repeats=3,
    )


def test_json_preserves_actual_comparison_metadata(comparison):
    report = json.loads(export_json(comparison))
    assert report["schema_version"] == 1
    assert report["app_version"] == "1.0"
    assert report["configuration"]["repeats"] == 3
    assert report["configuration"]["problem"]["expression"] == "x**2 - 2"
    assert report["analysis"]["existence"]["status"] == "proved"
    assert report["analysis"]["tolerance"] == "1/100000000"
    assert len(report["timings_ns"]["analysis_samples"]) == 3
    assert set(report["timings_ns"]["solver_samples_by_algorithm"]) == {"bisection", "newton", "qeb"}
    qeb = next(run for run in report["runs"] if run["algorithm_id"] == "qeb")
    assert qeb["verification_status"] == "checked_float"
    assert qeb["n_f"] == 9
    assert qeb["interval"][1] - qeb["interval"][0] == qeb["bracket_width"]
    assert report["envelopes"]


def test_csv_distinguishes_unsupported_metrics_from_measured_zero(comparison):
    rows = list(csv.DictReader(StringIO(export_csv(comparison).decode("utf-8"))))
    newton = next(r for r in rows if r["row_type"] == "run" and r["algorithm_id"] == "newton")
    assert newton["bracket_lower"] == newton["bracket_width"] == newton["error_bound"] == ""
    assert float(newton["residual"]) >= 0
    bisection = next(r for r in rows if r["row_type"] == "run" and r["algorithm_id"] == "bisection")
    assert bisection["n_df"] == "0"
    assert len([r for r in rows if r["row_type"] == "solver_sample"]) == 9
    assert len([r for r in rows if r["row_type"] == "analysis_sample"]) == 3
    assert rows[-1]["row_type"] == "experiment"
    assert int(rows[-1]["elapsed_ns"]) == comparison.elapsed_ns


def test_certified_fields_survive_json_without_float_conversion():
    experiment = run_root_experiment(RootProblem("x**2 - 2", "1", "2", "1e-24"), mode="certified")
    report = json.loads(export_json(experiment))
    run = report["runs"][0]
    a, b = map(Fraction, run["interval"])
    assert run["verification_status"] == "certified"
    assert Fraction(run["root"]) == (a + b) / 2
    assert Fraction(run["bracket_width"]) == b - a
    assert Fraction(run["error_bound"]) <= Fraction("1e-24")
    assert a**2 <= 2 <= b**2
    assert run["residual"] is None


def test_rejected_problem_keeps_reason_without_inventing_iterations():
    experiment = run_root_experiment(RootProblem("1/x", "-1", "1"))
    report = json.loads(export_json(experiment))
    assert report["analysis"]["reason"] == "continuity_disproved"
    assert report["runs"] == []
    rows = list(csv.DictReader(StringIO(export_csv(experiment).decode("utf-8"))))
    assert rows[0]["row_type"] == "outcome"
    assert rows[0]["reason"] == "continuity_disproved"
    assert rows[0]["iterations"] == ""
    assert export_figures(experiment) is None


def test_non_verified_result_exports_without_position_bound():
    experiment = run_root_experiment(RootProblem("exp(x)-1-0.5*x", -1e-8, 1.00000001e-8, "1e-20"))
    run = json.loads(export_json(experiment))["runs"][0]
    assert run["verification_status"] == "unverified"
    assert run["interval"] is not None  # Preserved as diagnostic numerical data.
    assert run["converged"] is False
    assert run["error_bound"] is None


def test_scientific_figure_archive_is_generated_from_actual_results(comparison):
    pytest.importorskip("matplotlib")
    payload = export_figures(comparison)
    assert payload is not None
    with ZipFile(BytesIO(payload)) as archive:
        assert archive.testzip() is None
        assert archive.read("function_and_enclosure.pdf").startswith(b"%PDF-")
        assert b"<svg" in archive.read("convergence_and_cost.svg")
        assert archive.read("function_and_enclosure.png").startswith(b"\x89PNG\r\n\x1a\n")
        assert all("/" not in p and "\\" not in p for p in archive.namelist())


def test_figures_can_be_limited_to_selected_formats(comparison):
    pytest.importorskip("matplotlib")
    payload = export_figures(comparison, formats=("svg",))
    assert payload is not None
    with ZipFile(BytesIO(payload)) as archive:
        assert sorted(archive.namelist()) == ["convergence_and_cost.svg", "function_and_enclosure.svg"]
    with pytest.raises(ValueError, match="PDF, SVG, and PNG"):
        export_figures(comparison, formats=())
