"""A fail-closed expression interface for the existing root-finding solvers."""

from dataclasses import dataclass, field, replace
from fractions import Fraction
from math import inf, isfinite, nextafter
import sys
from time import perf_counter_ns
from typing import Callable

import sympy as sp

from .. import qeb_certified as _certified
from ..qeb import QEBStep, _midpoint, qeb
from ..solvers import bisection, newton
from ._analysis import Analysis, Status, analyze_parsed, evaluate_point, lipschitz_on, rational_polynomial
from ._expression import ParsedExpression, numeric_function, parse_expression

__all__ = ["IntelligentResult", "Status", "solve"]
Number = float | Fraction
NumericInterval = tuple[Number, Number]
Scalar = Callable[[float], float]
COMPARISON_METHODS = ("bisection", "newton", "qeb")


@dataclass(frozen=True)
class TracePoint:
    iteration: int
    estimate: Number
    interval: NumericInterval | None
    residual: float | None


@dataclass(frozen=True)
class Envelope:
    center: float
    value: float
    derivative: float
    lipschitz: float
    half: tuple[float, float]
    interval: tuple[float, float]
    iteration: int
    algorithm: str = "qeb"


@dataclass(frozen=True)
class SolverRun:
    algorithm: str
    root: Number | None
    interval: NumericInterval | None
    error_bound: Number | None
    certified: bool
    converged: bool
    reason: str
    n_f: int | None
    n_df: int | None
    n_lipschitz: int | None
    iterations: int
    elapsed_ns: int
    history: tuple[TracePoint, ...] = ()
    detail: str = ""


@dataclass(frozen=True)
class IntelligentResult:
    source: str
    expression: sp.Expr
    variable: sp.Symbol
    first_derivative: sp.Expr
    second_derivative: sp.Expr | None
    analysis: Analysis
    tolerance: Fraction
    mode: str
    decision: str
    reason: str
    analysis_ns: int
    runs: tuple[SolverRun, ...] = ()
    envelopes: tuple[Envelope, ...] = ()
    skipped: tuple[str, ...] = ()
    function: Scalar | None = field(default=None, repr=False, compare=False)

    @property
    def selected(self) -> SolverRun | None:
        """First and primary run. Further runs are comparison methods."""
        return self.runs[0] if self.runs else None

    @property
    def root(self) -> Number | None:
        return self.selected.root if self.selected else None

    @property
    def converged(self) -> bool:
        return self.selected.converged if self.selected else False


def _rational(value: int | float | str | Fraction) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction, str)):
        raise ValueError("Use a finite integer, float, fraction, or decimal string.")
    if isinstance(value, str) and len(value) > 80:
        raise ValueError("The numerical input is too long.")
    # Bound an exponent before Fraction constructs the corresponding power of ten.
    if isinstance(value, str) and "e" in value.lower():
        exponent = value.lower().split("e")[-1]
        if not exponent.lstrip("+-").isdigit() or abs(int(exponent)) > 1000:
            raise ValueError("The decimal exponent is outside the supported range.")
    try:
        exact = Fraction(value)
    except (ValueError, ArithmeticError) as error:
        raise ValueError("Use a finite integer, float, fraction, or decimal string.") from error
    if max(abs(exact.numerator).bit_length(), exact.denominator.bit_length()) > 4096:
        raise ValueError("The numerical input exceeds the rational-size budget.")
    return exact


def _inward(x: Fraction, lower: bool) -> float:
    try:
        rounded = float(x)
    except OverflowError as error:
        raise ValueError("The requested value exceeds binary64 range.") from error
    if lower and Fraction(rounded) < x:
        return nextafter(rounded, inf)
    if not lower and Fraction(rounded) > x:
        return nextafter(rounded, -inf)
    return rounded


def _residual(f: Scalar, x: Number) -> float | None:
    """Report-only function evaluation, excluded from solver call totals."""
    try:
        return abs(f(float(x)))
    except (ValueError, ArithmeticError):
        return None


def _record_qeb(
    trace: tuple[QEBStep, ...],
    values: dict[float, float],
    derivatives: dict[float, float],
    bounds: dict[tuple[float, float], float],
) -> tuple[Envelope, ...]:
    records = []
    for previous, current in zip(trace, trace[1:]):
        if not current.used_acceleration or current.half_interval is None:
            continue
        center = _midpoint(*previous.interval)
        half = current.half_interval
        if center in values and center in derivatives and half in bounds:
            records.append(Envelope(
                center, values[center], derivatives[center], bounds[half],
                half, current.interval, current.iteration,
            ))
    return tuple(records)


def _float_run(
    algorithm: str, f: Scalar, df: Scalar | None, interval: tuple[float, float],
    tolerance: float, max_iter: int, analysis: Analysis, bound_expression: sp.Expr,
    variable: sp.Symbol, initial_guess: float | None = None,
) -> tuple[SolverRun, tuple[Envelope, ...]]:
    a, b = interval
    values: dict[float, float] = {}
    derivatives: dict[float, float] = {}
    bounds: dict[tuple[float, float], float] = {}
    n_f = n_df = n_lipschitz = 0
    newton_points: list[tuple[float, float]] = []
    verified_signs = dict(zip((a, b), (point.sign for point in analysis.endpoints)))

    class EndpointSignMismatch(ValueError):
        """A binary64 endpoint evaluation disagrees with the exact sign proof."""

    class OutsideInterval(ValueError):
        """The Newton step left the authorized mathematical interval."""

    def ff(x: float) -> float:
        nonlocal n_f
        if algorithm == "newton" and not a <= x <= b:
            raise OutsideInterval("Classical Newton proposed a point outside the proved interval.")
        n_f += 1
        result = f(x)
        if x in verified_signs and (
            not isfinite(result) or (result > 0) - (result < 0) != verified_signs[x]
        ):
            raise EndpointSignMismatch("A binary64 endpoint disagrees with its mathematically proved sign.")
        if x == a or algorithm == "qeb":
            values[x] = result
        if algorithm == "newton" and isfinite(result):
            newton_points.append((x, result))
        return result

    def dd(x: float) -> float:
        nonlocal n_df
        n_df += 1
        if df is None:
            raise ValueError("A numeric derivative is unavailable.")
        result = df(x)
        if algorithm == "qeb":
            derivatives[x] = result
        return result

    def upper(u: float, v: float) -> float | None:
        nonlocal n_lipschitz
        n_lipschitz += 1
        local = lipschitz_on(bound_expression, variable, (Fraction(u), Fraction(v)))
        valid = [value for value in (local.value, analysis.lipschitz.value) if value is not None]
        if not valid:
            return None
        chosen = min(valid)
        bounds[u, v] = chosen
        return chosen

    start = perf_counter_ns()
    try:
        if algorithm == "qeb":
            raw = qeb(ff, a, b, df=dd, lipschitz=upper, atol=tolerance, max_iter=max_iter)
        elif algorithm == "bisection":
            raw = bisection(ff, a, b, atol=tolerance, max_iter=max_iter)
        else:
            start_point = _midpoint(a, b) if initial_guess is None else initial_guess
            raw = newton(ff, dd, start_point, atol=tolerance, ftol=tolerance, max_iter=max_iter)
    except (ValueError, ArithmeticError) as error:
        if isinstance(error, OutsideInterval):
            reason = "newton_left_proved_interval"
        elif isinstance(error, EndpointSignMismatch):
            reason = "endpoint_numeric_sign_mismatch"
        else:
            reason = "numerical_error"
        points = tuple(TracePoint(i, x, None, abs(fx)) for i, (x, fx) in enumerate(newton_points))
        return SolverRun(
            algorithm, points[-1].estimate if points else None, None, None, False, False, reason,
            n_f, n_df, n_lipschitz, points[-1].iteration if points else 0,
            perf_counter_ns() - start, points, str(error),
        ), ()
    reason = "computed_zero" if raw.reason == "exact_root" else raw.reason
    elapsed = perf_counter_ns() - start

    if algorithm == "qeb":
        trace = []
        for step in raw.history:
            estimate = raw.root if step is raw.history[-1] else _midpoint(*step.interval)
            trace.append(TracePoint(step.iteration, estimate, step.interval, _residual(f, estimate)))
        history = tuple(trace)
        run = SolverRun(algorithm, raw.root, raw.interval, raw.error_bound, False, raw.converged,
                        reason, n_f, n_df, n_lipschitz, raw.iterations, elapsed, history)
        return run, _record_qeb(raw.history, values, derivatives, bounds)

    if algorithm == "newton":
        points = tuple(TracePoint(step.iteration, step.x, None, abs(step.fx)) for step in raw.history)
        bound = None
        final = None
    else:
        left, right = a, b
        points_list = []
        # The frozen routine evaluates left first. A zero exits before any contraction.
        f_left = values[left]
        for step in raw.history:
            points_list.append(TracePoint(step.iteration, step.x, (left, right), abs(step.fx)))
            if step is not raw.history[-1]:
                if (f_left < 0) != (step.fx < 0):
                    right = step.x
                else:
                    left, f_left = step.x, step.fx
        points = tuple(points_list)
        final = points[-1].interval
        bound = None if raw.reason == "exact_root" else raw.history[-1].error_bound
    return SolverRun(algorithm, raw.root, final, bound, False, raw.converged, reason,
                     n_f, n_df, n_lipschitz, raw.iterations, elapsed, points), ()



def _verify_float_stop(run: SolverRun, parsed: ParsedExpression) -> SolverRun:
    """Check a binary64 solver's zero or final position bound with point enclosures."""
    start = perf_counter_ns()
    failure = None
    if run.reason == "computed_zero":
        sign = evaluate_point(parsed, Fraction(run.root)).sign
        if sign != 0:
            detail = ("The enclosed value is nonzero." if sign is not None else
                      "The point enclosure does not prove a zero.")
            failure = ("computed_zero_unverified", detail)
    elif run.error_bound is not None and run.interval is not None:
        signs = tuple(evaluate_point(parsed, Fraction(x)).sign for x in run.interval)
        if 0 not in signs and signs not in ((-1, 1), (1, -1)):
            failure = ("numeric_interval_unverified",
                       "The final interval has no proved sign change or exact endpoint zero.")
    else:
        return run

    if failure is not None:
        reason, detail = failure
        run = replace(run, converged=False, error_bound=None, reason=reason, detail=detail)
    return replace(run, elapsed_ns=run.elapsed_ns + perf_counter_ns() - start)

def _exact_run(
    coefficients: tuple[Fraction, ...],
    interval: tuple[Fraction, Fraction],
    tolerance: Fraction,
    max_iter: int,
) -> SolverRun:
    # The frozen rational solver has no ledger. Observe actual Horner calls
    # in this thread, without altering its algorithm or re-evaluating it.
    previous_hook = sys.getprofile()
    counters = dict(coeff=0, derivative=0, curvature=0)
    horner_code = _certified._horner.__code__
    solve_code = _certified.qeb_polynomial.__code__

    def count_eval(frame, event, arg):
        if event != "call" or frame.f_code is not horner_code or frame.f_back.f_code is not solve_code:
            return
        operand = frame.f_locals["coefficients"]
        owner = frame.f_back.f_locals
        for name in counters:
            if operand is owner.get(name):
                counters[name] += 1
                break

    start = perf_counter_ns()
    try:
        if previous_hook is None:
            sys.setprofile(count_eval)
        result = _certified.qeb_polynomial(coefficients, *interval, atol=tolerance, max_iter=max_iter)
    finally:
        if previous_hook is None:
            sys.setprofile(None)
    elapsed = perf_counter_ns() - start
    tracked = counters.values() if previous_hook is None else (None, None, None)
    points = tuple(TracePoint(step.iteration, sum(step.interval)/2, step.interval, None)
                   for step in result.history)
    return SolverRun("qeb_certified", result.root, result.interval, result.error_bound, True,
                     result.converged, result.reason, *tracked, result.iterations, elapsed, points)


def solve(
    expression: str,
    interval: tuple[int | float | str | Fraction, int | float | str | Fraction],
    tolerance: int | float | str | Fraction = 1e-8,
    mode: str = "auto",
    *,
    max_iter: int = 100,
    initial_guess: int | float | str | Fraction | None = None,
    comparison_methods: tuple[str, ...] | None = None,
) -> IntelligentResult:
    """Analyze an elementary expression, select a method, and explain the result.

    Invalid syntax or numeric arguments raise ValueError. A failed or unknown
    proof prerequisite returns a result without running a numerical solver.
    Direct bisection and Newton modes use the same proof gates as comparison.
    Newton starts at the midpoint unless an in-interval initial guess is supplied.
    """
    if mode not in ("auto", "qeb", "certified", "compare", "bisection", "newton"):
        raise ValueError("Use auto, qeb, certified, compare, bisection, or newton.")
    if type(max_iter) is not int or not 1 <= max_iter <= 1000:
        raise ValueError("max_iter must be an integer in [1, 1000].")
    methods = COMPARISON_METHODS if comparison_methods is None else comparison_methods
    if comparison_methods is not None and (
        mode != "compare" or not isinstance(methods, tuple) or not methods
        or any(method not in COMPARISON_METHODS for method in methods)
        or len(set(methods)) != len(methods)
    ):
        raise ValueError("Choose distinct comparison methods from bisection, newton, and qeb.")
    a, b = map(_rational, interval)
    target = _rational(tolerance)
    if a >= b or target <= 0:
        raise ValueError("Supply an ordered interval and a positive tolerance.")
    guess = None
    if initial_guess is not None:
        if mode != "newton" and not (mode == "compare" and "newton" in methods):
            raise ValueError("An initial guess applies only to Newton's method.")
        guess = _rational(initial_guess)
        if not a <= guess <= b:
            raise ValueError("The Newton initial guess must lie inside the requested interval.")
    start = perf_counter_ns()
    parsed = parse_expression(expression)
    requested = (a, b)
    domain = requested
    narrow = None
    if mode != "certified":
        try:
            f_a, f_b = _inward(a, True), _inward(b, False)
            numeric_tolerance = _inward(target, False)
        except ValueError:
            narrow = "binary64_range"
        else:
            if not (isfinite(f_a) and isfinite(f_b) and f_a < f_b and numeric_tolerance > 0):
                narrow = "no_binary64_interval_or_tolerance"
        if not narrow:
            domain = (Fraction(f_a), Fraction(f_b))
    analysis = analyze_parsed(parsed, requested)
    if (domain != requested and analysis.continuity.status == Status.PROVED
            and all(point.sign != 0 for point in analysis.endpoints)):
        analysis = analyze_parsed(parsed, domain)
    elapsed = perf_counter_ns() - start
    f = None
    first, second = analysis.derivatives or (parsed.first_derivative, parsed.second_derivative)
    if second.has(sp.DiracDelta):
        second = None

    def result(reason, decision, runs=(), envelopes=(), skipped=()):
        return IntelligentResult(
            parsed.source, parsed.expression, parsed.variable,
            first, second,
            analysis, target, mode, decision, reason, elapsed,
            tuple(runs), tuple(envelopes), tuple(skipped), f,
        )

    if analysis.continuity.status != Status.PROVED:
        return result("continuity_" + analysis.continuity.status.value, analysis.continuity.basis)
    endpoints = [p for p in analysis.endpoints if p.sign == 0]
    if narrow:
        return result(narrow, "The requested interval or tolerance cannot be used in binary64 mode.")
    if guess is not None and not endpoints and not domain[0] <= guess <= domain[1]:
        raise ValueError("The Newton initial guess lies outside the binary64 analysis interval.")
    if mode == "certified":
        poly = rational_polynomial(parsed.expression, parsed.variable)
        if poly is None:
            return result("unsupported_certification", "Certification is available for rational polynomials.")
        if not endpoints and analysis.opposite_signs.status != Status.PROVED:
            return result("bracket_" + analysis.opposite_signs.status.value, analysis.opposite_signs.basis)
        run = _exact_run(tuple(Fraction(c) for c in poly.all_coeffs()), domain, target, max_iter)
        try:
            f = numeric_function(parsed.expression, parsed.variable)
        except ValueError:
            pass  # A binary64 preview is optional for this rational result.
        return result(run.reason, "Use exact polynomial QEB on rational input.", (run,))
    try:
        f = numeric_function(parsed.expression, parsed.variable)
    except ValueError as error:
        if not endpoints:
            return result("numeric_expression_unavailable", str(error))
    if endpoints:
        point = endpoints[0].x
        run = SolverRun("exact_endpoint", point, (point, point), Fraction(0), True, True,
                        "exact_endpoint", 0, 0, 0, 0, 0, (TracePoint(0, point, (point, point), 0.0),))
        return result(run.reason, "An endpoint evaluation is exactly zero in the rational enclosure.", (run,))
    if analysis.opposite_signs.status != Status.PROVED:
        return result("bracket_" + analysis.opposite_signs.status.value, analysis.opposite_signs.basis)

    df = None
    differentiation_note = ""
    if analysis.differentiability.status == Status.PROVED:
        try:
            df = numeric_function(first, parsed.variable)
        except ValueError as error:
            differentiation_note = str(error)
    available = analysis.lipschitz.status == Status.PROVED and df is not None
    slope = analysis.derivative_range
    lower_slope = min(abs(slope[0]), abs(slope[1])) if slope and slope[0] * slope[1] > 0 else 0
    radius = (domain[1] - domain[0]) / 2
    promising = available and lower_slope > 0 and analysis.lipschitz.exact_upper * radius / 2 < lower_slope

    skipped = []
    newton_note = differentiation_note or "Classical Newton requires a proved differentiable expression here."
    if mode == "compare":
        algorithms = []
        for method in methods:
            if method == "newton" and df is None:
                skipped.append(newton_note)
            elif method == "qeb" and not available:
                skipped.append("QEB acceleration requires a verified Lipschitz bound.")
            else:
                algorithms.append(method)
        decision = "Compare eligible methods on the same analyzed interval and absolute tolerance."
        if not algorithms:
            return result("no_eligible_methods", decision, skipped=skipped)
    elif mode == "bisection":
        algorithms = ["bisection"]
        decision = "Use bisection on the proved sign-changing and continuous interval."
    elif mode == "newton":
        if df is None:
            return result("newton_unavailable", newton_note)
        algorithms = ["newton"]
        decision = "Use classical Newton on the proved differentiable interval."
    elif available and (mode == "qeb" or promising):
        algorithms = ["qeb"]
        decision = ("QEB was requested and its analysis prerequisites are proved." if mode == "qeb"
                    else "Derivative separation exceeds the maximum average-slope correction.")
    else:
        algorithms = ["bisection"]
        decision = ((differentiation_note or analysis.lipschitz.basis) if not available else
                    "A zero-separated average-slope range was not established by the selection rule.")
        decision += " Use the proved continuity and opposite signs for bisection."

    runs, envelopes = [], []
    start_point = float(guess) if guess is not None else None
    for algorithm in algorithms:
        run, pictures = _float_run(algorithm, f, df, (f_a, f_b), numeric_tolerance, max_iter,
                                   analysis, second, parsed.variable, start_point)
        runs.append(_verify_float_stop(run, parsed))
        envelopes.extend(pictures)
    return result(runs[0].reason, decision, runs, envelopes, skipped)
