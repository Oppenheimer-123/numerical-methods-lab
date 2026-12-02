"""Application service for the existing scalar root-finding study."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from functools import partial
from time import perf_counter_ns

from root_finding.intelligent import COMPARISON_METHODS, IntelligentResult, Status, _rational, solve
from root_finding.intelligent._analysis import Proof, _root_count, evaluate_point, rational_polynomial
from root_finding.intelligent._expression import parse_expression

from .registry import AlgorithmRegistry, AlgorithmSpec

NumericInput = int | float | str | Fraction
ROOT_CHAPTER = "chapters/01-root-finding"
_COMMON_PARAMETERS = ("expression", "lower", "upper", "tolerance", "max_iter")
_COMMON_OUTPUTS = ("root", "stop_reason", "iteration_history", "residual")
_COMMON_METRICS = ("iterations", "function_calls", "elapsed_ns")
_BRACKET_CONDITIONS = ("Proved continuity on the interval.", "Proved sign change or exact endpoint zero.")


def _build_registry() -> Mapping[str, AlgorithmSpec]:
    registry = AlgorithmRegistry()
    for algorithm_id, name, version, path, conditions, settings in (
        ("auto", "Automatic selection", "1.1", "1.5-qeb-intelligent/README.md",
         _BRACKET_CONDITIONS, {"supports_bracket": True}),
        ("qeb", "Quadratic Enclosure-Bisection", "1.0", "1.4-qeb/README.md",
         _BRACKET_CONDITIONS + ("Acceleration requires a derivative and a verified Lipschitz bound. Bisection remains available.",),
         {"derivative_for_acceleration": True, "supports_bracket": True}),
        ("bisection", "Bisection", "1.0", "README.md#11-bisection-method",
         _BRACKET_CONDITIONS, {"supports_bracket": True}),
        ("newton", "Newton", "1.0", "README.md#12-newtons-method",
         _BRACKET_CONDITIONS + ("The adapter requires proved differentiability and keeps iterates inside the analyzed interval.",),
         {"requires_derivative": True}),
        ("compare", "Method comparison", "1.1", "1.5-qeb-intelligent/README.md",
         _BRACKET_CONDITIONS, {"supports_bracket": True}),
        ("certified", "Exact rational polynomial QEB", "1.0", "1.4-qeb/README.md",
         _BRACKET_CONDITIONS + ("Exact arithmetic is implemented for rational-coefficient polynomials.",),
         {"supports_bracket": True, "supports_certification": True}),
    ):
        bracket = settings.get("supports_bracket", False)
        derivative_metrics = ("derivative_calls",) if algorithm_id != "bisection" else ()
        curvature_metrics = ("lipschitz_calls",) if algorithm_id in ("auto", "qeb", "compare", "certified") else ()
        registry.register(AlgorithmSpec(
            id=algorithm_id,
            name=name,
            problem_type="root_finding",
            version=version,
            solver=partial(solve, mode=algorithm_id),
            parameters=_COMMON_PARAMETERS + (("initial_guess",) if algorithm_id == "newton" else ()),
            conditions=conditions,
            outputs=_COMMON_OUTPUTS + (("final_bracket", "bracket_width", "error_bound") if bracket else ()),
            metrics=_COMMON_METRICS + derivative_metrics + curvature_metrics,
            visualizations=("function", "convergence") + (("qeb_envelope",) if algorithm_id in ("auto", "qeb", "compare") else ()),
            theory_path=f"{ROOT_CHAPTER}/{path}",
            **settings,
        ))
    return registry.specs


ROOT_METHODS = _build_registry()


@dataclass(frozen=True)
class RootProblem:
    """One expression and its exact input values before binary64 conversion."""

    expression: str
    lower: NumericInput
    upper: NumericInput
    tolerance: NumericInput = "1e-8"
    max_iter: int = 100
    initial_guess: NumericInput | None = None
    reference_root: NumericInput | None = None


@dataclass(frozen=True)
class RootExperiment:
    """First-run diagnostics and timing samples from each actual execution."""

    problem: RootProblem
    mode: str
    methods: tuple[str, ...]
    repeats: int
    result: IntelligentResult
    timing_samples_ns: dict[str, tuple[int, ...]]
    analysis_samples_ns: tuple[int, ...]
    elapsed_ns: int
    existence: Proof
    reference_root: Fraction | None
    reference_note: str


def _reference(result: IntelligentResult, reference: Fraction | None) -> tuple[Fraction | None, str]:
    if reference is None:
        return None, ""
    lower, upper = result.analysis.interval
    if not lower <= reference <= upper:
        return None, "The reference point is outside the analyzed interval."
    point = evaluate_point(parse_expression(result.source), reference)
    if point.sign == 0:
        return reference, "The reference point is an exact zero by interval evaluation."
    if point.sign is not None:
        return None, "The reference value is proved nonzero. Reference errors are unavailable."
    return None, "The reference value could not be proved zero. Reference errors are unavailable."


def _existence(result: IntelligentResult, reference: Fraction | None) -> Proof:
    analysis = result.analysis
    if reference is not None or any(point.sign == 0 for point in analysis.endpoints):
        return Proof(Status.PROVED, "An exact root is known in the analyzed interval.")
    if analysis.continuity.status != Status.PROVED:
        return Proof(Status.UNKNOWN, "Continuity was not established and no exact point root was verified.")
    if analysis.opposite_signs.status == Status.PROVED:
        return Proof(Status.PROVED, "The intermediate value theorem applies to the proved sign change.")
    if analysis.unique_root.status == Status.PROVED:
        return Proof(Status.PROVED, analysis.unique_root.basis)
    if result.expression.is_zero is True:
        return Proof(Status.PROVED, "The function is identically zero throughout the interval.")
    count = _root_count(rational_polynomial(result.expression, result.variable), analysis.interval)
    if count is not None:
        return Proof(Status.PROVED if count else Status.DISPROVED,
                     f"Exact polynomial root counting finds {count} distinct roots.")
    return Proof(Status.UNKNOWN, "The available proofs do not determine whether there is a root.")


def run_root_experiment(
    problem: RootProblem,
    mode: str = "auto",
    methods: tuple[str, ...] = (),
    repeats: int = 1,
) -> RootExperiment:
    """Execute one or more real trials using the registered, proof-gated adapter."""
    start = perf_counter_ns()
    spec = ROOT_METHODS.get(mode)
    if spec is None:
        raise ValueError("Select a supported root-finding mode.")
    if type(repeats) is not int or not 1 <= repeats <= 20:
        raise ValueError("Choose an integer number of timing trials from 1 to 20.")
    if mode == "compare":
        methods = tuple(methods) if methods else COMPARISON_METHODS
        if (len(methods) < 2 or any(method not in COMPARISON_METHODS for method in methods)
                or len(set(methods)) != len(methods)):
            raise ValueError("Choose at least two different methods from Bisection, Newton, and QEB.")
    elif methods:
        raise ValueError("Choose individual methods only in Compare mode.")

    exact_reference = _rational(problem.reference_root) if problem.reference_root is not None else None
    solver_timings: dict[str, list[int]] = defaultdict(list)
    analysis_timings = []
    result = None
    for _ in range(repeats):
        trial = spec.solver(
            problem.expression,
            (problem.lower, problem.upper),
            problem.tolerance,
            max_iter=problem.max_iter,
            initial_guess=problem.initial_guess,
            comparison_methods=methods if mode == "compare" else None,
        )
        if result is None:
            result = trial
        analysis_timings.append(trial.analysis_ns)
        for run in trial.runs:
            solver_timings[run.algorithm].append(run.elapsed_ns)
    reference, note = _reference(result, exact_reference)
    existence = _existence(result, reference)
    return RootExperiment(
        problem=problem, mode=mode, methods=methods, repeats=repeats, result=result,
        timing_samples_ns={name: tuple(times) for name, times in solver_timings.items()},
        analysis_samples_ns=tuple(analysis_timings),
        elapsed_ns=perf_counter_ns() - start,
        existence=existence, reference_root=reference, reference_note=note,
    )
