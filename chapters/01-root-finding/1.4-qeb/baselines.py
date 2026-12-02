"""Binary64 comparators for the QEB experiments.

Bracketing methods enforce their width target using the actual rounded midpoint.
A returned interval depends on ordinary floating-point sign evaluations. Brent
and classical Newton return points, so their histories carry no interval bounds.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from math import inf, isfinite, nextafter, ulp
from time import perf_counter_ns

from root_finding import newton

ScalarFunction = Callable[[float], float]
Interval = tuple[float, float]
LipschitzBound = Callable[[float, float], float | None]
DerivativeRange = Callable[[float, float], Interval | None]


@dataclass(frozen=True)
class Costs:
    n_f: int = 0
    n_df: int = 0
    n_lipschitz: int = 0
    n_endpoint_f: int = 0
    n_accelerated: int = 0
    n_fallback: int = 0
    n_lipschitz_ns: int = 0
    n_derivative_range: int = 0
    n_derivative_range_ns: int = 0


@dataclass(frozen=True)
class Step:
    iteration: int
    root: float
    interval: Interval | None
    error_bound: float | None
    used_acceleration: bool
    reason: str
    costs: Costs
    half_interval: Interval | None = None
    kind: str = "iteration"

    @property
    def x(self) -> float:
        return self.root


@dataclass(frozen=True)
class Comparison:
    root: float
    interval: Interval | None
    error_bound: float | None
    converged: bool
    reason: str
    iterations: int
    history: tuple[Step, ...]
    costs: Costs


@dataclass
class _Ledger:
    f: ScalarFunction
    df: ScalarFunction | None
    lipschitz: LipschitzBound | None
    derivative_range: DerivativeRange | None
    n_f: int = 0
    n_df: int = 0
    n_lipschitz: int = 0
    n_endpoint_f: int = 0
    n_accelerated: int = 0
    n_fallback: int = 0
    n_lipschitz_ns: int = 0
    n_derivative_range: int = 0
    n_derivative_range_ns: int = 0

    def sample(self, x: float, *, extra_endpoint: bool = False) -> float:
        self.n_f += 1
        if extra_endpoint:
            self.n_endpoint_f += 1
        value = float(self.f(x))
        if not isfinite(value):
            raise ValueError(f"Nonfinite function value at {x!r}")
        return value

    def slope(self, x: float) -> float:
        if self.df is None:
            raise ValueError("A derivative is required")
        self.n_df += 1
        return float(self.df(x))

    def bound(self, a: float, b: float) -> float | None:
        if self.lipschitz is None:
            return None
        self.n_lipschitz += 1
        start = perf_counter_ns()
        try:
            return self.lipschitz(a, b)
        finally:
            self.n_lipschitz_ns += perf_counter_ns() - start

    def range(self, a: float, b: float) -> Interval | None:
        if self.derivative_range is None:
            return None
        self.n_derivative_range += 1
        start = perf_counter_ns()
        try:
            return self.derivative_range(a, b)
        finally:
            self.n_derivative_range_ns += perf_counter_ns() - start

    def snapshot(self) -> Costs:
        return Costs(
            self.n_f, self.n_df, self.n_lipschitz, self.n_endpoint_f,
            self.n_accelerated, self.n_fallback, self.n_lipschitz_ns,
            self.n_derivative_range, self.n_derivative_range_ns,
        )


@dataclass(frozen=True)
class _Bracket:
    a: float
    b: float
    fa: float
    fb: float

    @property
    def interval(self) -> Interval:
        return self.a, self.b

    @property
    def midpoint(self) -> float:
        return _midpoint(self.a, self.b)

    def sample_at(self, x: float, fx: float) -> "_Bracket":
        if fx == 0.0:
            return _Bracket(x, x, fx, fx)
        if _opposite(self.fa, fx):
            return _Bracket(self.a, x, self.fa, fx)
        return _Bracket(x, self.b, fx, self.fb)


def _midpoint(a: float, b: float) -> float:
    width = b - a
    return a + width / 2 if isfinite(width) else a / 2 + b / 2


def _opposite(fa: float, fb: float) -> bool:
    return (fa < 0) != (fb < 0)


def _initial_bracket(ledger: _Ledger, a: float, b: float) -> _Bracket:
    fa = ledger.sample(a)
    if fa == 0:
        return _Bracket(a, a, fa, fa)
    fb = ledger.sample(b)
    if fb == 0:
        return _Bracket(b, b, fb, fb)
    if not _opposite(fa, fb):
        raise ValueError("Initial endpoints must have opposite signs")
    return _Bracket(a, b, fa, fb)


def _record(
    history: list[Step], bracket: _Bracket, reason: str, ledger: _Ledger,
    *, accelerated: bool = False, half: Interval | None = None,
) -> None:
    x = bracket.midpoint
    bound = max(x - bracket.a, bracket.b - x)
    history.append(
        Step(
            len(history), x, bracket.interval, bound, accelerated,
            reason, ledger.snapshot(), half,
        )
    )


def _result(
    history: list[Step], converged: bool, reason: str, ledger: _Ledger,
) -> Comparison:
    last = history[-1]
    return Comparison(
        last.root, last.interval, last.error_bound, converged,
        reason, last.iteration, tuple(history), ledger.snapshot(),
    )


def _try_safeguarded(
    bracket: _Bracket, ledger: _Ledger, slopes: dict[float, float], midpoint: float,
) -> float | None:
    """Try Newton at the endpoint with the smaller absolute residual.

    A trial in the central half permits either resulting sign bracket to
    contract by at least one quarter. Other trials give way to bisection.
    """
    if ledger.df is None:
        return None
    if abs(bracket.fa) <= abs(bracket.fb):
        x, fx = bracket.a, bracket.fa
    else:
        x, fx = bracket.b, bracket.fb
    try:
        if x not in slopes:
            slopes[x] = ledger.slope(x)
        slope = slopes[x]
        if isfinite(slope) and slope != 0:
            trial = x - fx / slope
            q1 = _midpoint(bracket.a, midpoint)
            q3 = _midpoint(midpoint, bracket.b)
            if bracket.a < trial < bracket.b and q1 <= trial <= q3:
                return trial
    except (ArithmeticError, TypeError, ValueError):
        return None
    return None


def _slope_interval(
    method: str, bracket: _Bracket, midpoint: float, ledger: _Ledger,
) -> Interval | None:
    if method == "interval_newton":
        return ledger.range(bracket.a, bracket.b)
    if ledger.df is None or ledger.lipschitz is None:
        return None
    Lipschitz = ledger.bound(bracket.a, bracket.b)
    if Lipschitz is None or not isfinite(Lipschitz) or Lipschitz < 0:
        return None
    slope = ledger.slope(midpoint)
    if Lipschitz == 0:
        return slope, slope

    # For every x in the bracket, the secant slope from midpoint to x is
    # within L*|x-midpoint|/2 of f'(midpoint), by integrating the derivative.
    radius = nextafter(max(midpoint - bracket.a, bracket.b - midpoint), inf)
    spread = nextafter(Lipschitz * nextafter(radius / 2, inf), inf)
    return nextafter(slope - spread, -inf), nextafter(slope + spread, inf)


def _try_enclosure(
    method: str, bracket: _Bracket, midpoint: float, fc: float, ledger: _Ledger,
) -> tuple[_Bracket | None, str]:
    """Intersect I with c-f(c)/D using an outward-padded quotient.

    D is a derivative range for interval Newton and a mean secant-slope range
    for average slope. Both providers refer to I, the current full bracket.
    """
    try:
        slopes = _slope_interval(method, bracket, midpoint, ledger)
        if slopes is None:
            return None, "slope_unavailable"
        lower, upper = slopes
        if not (isfinite(lower) and isfinite(upper) and lower <= upper):
            return None, "invalid_slope_range"
        if lower <= 0.0 <= upper:
            return None, "slope_includes_zero"
        q1, q2 = fc / lower, fc / upper
        if not (isfinite(q1) and isfinite(q2)):
            return None, "nonfinite_quotient"
        q_low = nextafter(min(q1, q2), -inf)
        q_high = nextafter(max(q1, q2), inf)
        a = max(bracket.a, nextafter(midpoint - q_high, -inf))
        b = min(bracket.b, nextafter(midpoint - q_low, inf))
        if b < a or (a == bracket.a and b == bracket.b):
            return None, "empty_or_unchanged_intersection"

        # Cache all samples available for this step, including the fallback.
        samples = {bracket.a: bracket.fa, bracket.b: bracket.fb, midpoint: fc}
        fa = samples[a] if a in samples else ledger.sample(a, extra_endpoint=True)
        if fa == 0:
            return _Bracket(a, a, fa, fa), "computed_enclosure_endpoint_zero"
        if a == b:
            return None, "collapsed_intersection_without_zero"
        fb = samples[b] if b in samples else ledger.sample(b, extra_endpoint=True)
        if fb == 0:
            return _Bracket(b, b, fb, fb), "computed_enclosure_endpoint_zero"
        if _opposite(fa, fb):
            return _Bracket(a, b, fa, fb), "enclosure"
        return None, "enclosure_signs_unavailable"
    except (ArithmeticError, TypeError, ValueError):
        return None, "unsafe_enclosure"


def _bracketed(
    method: str, ledger: _Ledger, a: float, b: float, atol: float, max_iter: int,
) -> Comparison:
    bracket = _initial_bracket(ledger, a, b)
    history: list[Step] = []
    _record(history, bracket, "initial", ledger)
    slopes: dict[float, float] = {}

    for _ in range(max_iter):
        if bracket.a == bracket.b:
            return _result(history, True, "computed_zero", ledger)
        if history[-1].error_bound <= atol:
            return _result(history, True, "interval_tolerance", ledger)
        c = bracket.midpoint
        if c == bracket.a or c == bracket.b:
            return _result(history, False, "floating_point_stagnation", ledger)

        if method == "safeguarded_newton":
            trial = _try_safeguarded(bracket, ledger, slopes, c)
            if trial is not None:
                try:
                    ft = ledger.sample(trial)
                except (ArithmeticError, TypeError, ValueError):
                    ft = None
                if ft is not None:
                    bracket = bracket.sample_at(trial, ft)
                    ledger.n_accelerated += 1
                    _record(history, bracket, "newton_step", ledger, accelerated=True)
                    continue
            ledger.n_fallback += 1

        fc = ledger.sample(c)
        half = bracket.sample_at(c, fc)
        if fc == 0.0:
            bracket = half
            _record(history, bracket, "computed_midpoint_zero", ledger, half=half.interval)
            continue

        if method in {"interval_newton", "average_slope"}:
            updated, reason = _try_enclosure(method, bracket, c, fc, ledger)
        else:
            updated = None
            reason = "bisection" if method == "bisection" else "newton_trial_rejected"
        if updated is not None:
            bracket = updated
            ledger.n_accelerated += 1
            _record(
                history, bracket, reason, ledger, accelerated=True, half=half.interval,
            )
        else:
            bracket = half
            if method in {"interval_newton", "average_slope"}:
                ledger.n_fallback += 1
            _record(history, bracket, reason, ledger, half=half.interval)

    if bracket.a == bracket.b:
        return _result(history, True, "computed_zero", ledger)
    if history[-1].error_bound <= atol:
        return _result(history, True, "interval_tolerance", ledger)
    return _result(history, False, "max_iterations", ledger)


def _classical_newton(
    ledger: _Ledger, x0: float, atol: float, max_iter: int,
) -> Comparison:
    history: list[Step] = []
    if ledger.df is None:
        return Comparison(
            x0, None, None, False, "missing_derivative", 0, (), ledger.snapshot(),
        )

    def sample(x: float) -> float:
        fx = ledger.sample(x)
        history.append(
            Step(len(history), x, None, None, False, "estimate", ledger.snapshot())
        )
        return fx

    result = newton(sample, ledger.slope, x0, atol=atol, ftol=atol, max_iter=max_iter)
    reason = "computed_zero" if result.reason == "exact_root" else result.reason
    return _result(history, result.converged, reason, ledger)


def _brent(ledger: _Ledger, a: float, b: float, atol: float, max_iter: int) -> Comparison:
    from scipy.optimize import brentq

    history: list[Step] = []

    def observe(x: float) -> float:
        fx = ledger.sample(x)
        history.append(
            Step(
                len(history), x, None, None, False, "function_evaluation",
                ledger.snapshot(), kind="evaluation",
            )
        )
        return fx

    fa = observe(a)
    if fa == 0:
        return Comparison(a, None, None, True, "computed_zero", 0, tuple(history), ledger.snapshot())
    fb = observe(b)
    if fb == 0:
        return Comparison(b, None, None, True, "computed_zero", 0, tuple(history), ledger.snapshot())
    if not _opposite(fa, fb):
        raise ValueError("Initial endpoints must have opposite signs")

    # SciPy checks both endpoints internally. Those values are already known.
    endpoints = {a: fa, b: fb}

    def sample(x: float) -> float:
        return endpoints[x] if x in endpoints else observe(x)

    root, info = brentq(
        sample, a, b, xtol=max(atol, ulp(0.0)), rtol=4 * ulp(1.0),
        maxiter=max_iter, full_output=True, disp=False,
    )
    return Comparison(
        root, None, None, info.converged, "scipy_" + str(info.flag).replace(" ", "_"),
        info.iterations, tuple(history), ledger.snapshot(),
    )


BASELINES = {
    "bisection": partial(_bracketed, "bisection"),
    "newton": _classical_newton,
    "safeguarded_newton": partial(_bracketed, "safeguarded_newton"),
    "brent": _brent,
    "interval_newton": partial(_bracketed, "interval_newton"),
    "average_slope": partial(_bracketed, "average_slope"),
}


def compare_method(
    method: str,
    f: ScalarFunction,
    a: float,
    b: float,
    *,
    df: ScalarFunction | None = None,
    lipschitz: LipschitzBound | None = None,
    derivative_range: DerivativeRange | None = None,
    x0: float | None = None,
    atol: float = 1e-12,
    max_iter: int = 100,
) -> Comparison:
    """Run a named comparison method, counting actual callback invocations.

    The symmetric average-slope comparator is explicitly defined here as
    f'(c) ± L*radius/2 followed by interval Newton division. The historical
    average-slope implementation is unavailable. Its quoted first-step width
    agrees with the explicit construction used here.
    """
    a, b, atol = float(a), float(b), float(atol)
    if not (isfinite(a) and isfinite(b) and a < b):
        raise ValueError("Require finite endpoints a < b")
    if not (isfinite(atol) and atol >= 0):
        raise ValueError("Absolute tolerance must be finite and nonnegative")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer")
    if method not in BASELINES:
        raise ValueError(f"Unknown comparison method {method!r}")
    ledger = _Ledger(f, df, lipschitz, derivative_range)
    if method == "newton":
        initial = _midpoint(a, b) if x0 is None else float(x0)
        if not isfinite(initial):
            raise ValueError("Newton's starting point must be finite")
        return _classical_newton(ledger, initial, atol, max_iter)
    return BASELINES[method](ledger, a, b, atol, max_iter)
