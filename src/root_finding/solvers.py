"""Scalar root-finding algorithms with inspectable iteration histories."""

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite

ScalarFunction = Callable[[float], float]


@dataclass(frozen=True)
class Iteration:
    """One evaluated estimate and its function value.

    Bisection supplies the maximum distance to the endpoints of the bracket
    used for this step. Newton's method leaves the bound as None.
    """

    iteration: int
    x: float
    fx: float
    error_bound: float | None = None


@dataclass(frozen=True)
class RootResult:
    """The last estimate, stopping reason, and complete iteration history."""

    root: float
    converged: bool
    reason: str
    history: tuple[Iteration, ...]

    @property
    def iterations(self) -> int:
        """The last iteration index, which is zero for an initial root."""
        return self.history[-1].iteration


def _finite(value: float, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{name} must be a finite real number.") from error
    if not isfinite(number):
        raise ValueError(f"{name} must be a finite real number.")
    return number


def _nonnegative(value: float, name: str) -> float:
    number = _finite(value, name)
    if number < 0.0:
        raise ValueError(f"{name} must be nonnegative.")
    return number


def _validate_options(atol: float, rtol: float, max_iter: int) -> tuple[float, float]:
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer.")
    return _nonnegative(atol, "atol"), _nonnegative(rtol, "rtol")


def _result(
    history: list[Iteration], converged: bool, reason: str
) -> RootResult:
    return RootResult(history[-1].x, converged, reason, tuple(history))


def bisection(
    f: ScalarFunction,
    a: float,
    b: float,
    *,
    atol: float = 1e-12,
    rtol: float = 0.0,
    max_iter: int = 100,
) -> RootResult:
    """Find a zero of a continuous function on a bracket [a, b].

    The endpoints must be strictly ordered and either have opposite function
    signs or include a computed zero. The method stops when it evaluates a
    computed zero or the bracket bounds the error by atol + rtol * abs(x).
    The first midpoint is iteration 1. An endpoint root is iteration 0.
    Invalid parameters, brackets, and nonfinite evaluations raise ValueError.
    """
    atol, rtol = _validate_options(atol, rtol, max_iter)
    a, b = _finite(a, "a"), _finite(b, "b")
    if a >= b:
        raise ValueError("The bracket must satisfy a < b.")

    fa = _finite(f(a), "f(a)")
    if fa == 0.0:
        return _result([Iteration(0, a, fa, 0.0)], True, "exact_root")
    fb = _finite(f(b), "f(b)")
    if fb == 0.0:
        return _result([Iteration(0, b, fb, 0.0)], True, "exact_root")
    if (fa < 0.0) == (fb < 0.0):
        raise ValueError("The bracket endpoints must have opposite signs.")

    history: list[Iteration] = []
    for k in range(1, max_iter + 1):
        # Halving the endpoints first avoids overflow on very wide brackets.
        width = b - a
        x = a + width / 2.0 if isfinite(width) else a / 2.0 + b / 2.0
        if x == a:
            fx = fa
        elif x == b:
            fx = fb
        else:
            fx = _finite(f(x), "f(x)")
        # This is the usual half-width in exact arithmetic. The larger
        # distance also covers a midpoint rounded towards one endpoint.
        bound = max(x - a, b - x)
        history.append(Iteration(k, x, fx, bound))

        if fx == 0.0:
            return _result(history, True, "exact_root")
        if bound <= atol + rtol * abs(x):
            return _result(history, True, "interval_tolerance")
        if x == a or x == b:
            return _result(history, False, "stagnation")

        if (fa < 0.0) == (fx < 0.0):
            a, fa = x, fx
        else:
            b, fb = x, fx

    return _result(history, False, "max_iterations")


def newton(
    f: ScalarFunction,
    df: ScalarFunction,
    x0: float,
    *,
    atol: float = 1e-12,
    rtol: float = 0.0,
    ftol: float = 1e-12,
    max_iter: int = 100,
) -> RootResult:
    """Find a zero locally using Newton's method and a supplied derivative.

    Iteration 0 is the initial guess. After a representable update, both
    abs(x_new - x) <= atol + rtol * abs(x_new) and abs(f(x_new)) <= ftol
    must hold to stop, unless a computed zero is found first. A zero derivative,
    a nonfinite step, stagnation, and the iteration cap are reported in the
    result. Invalid parameters and nonfinite evaluations raise ValueError.
    """
    atol, rtol = _validate_options(atol, rtol, max_iter)
    ftol = _nonnegative(ftol, "ftol")
    x = _finite(x0, "x0")
    fx = _finite(f(x), "f(x)")
    history = [Iteration(0, x, fx)]
    if fx == 0.0:
        return _result(history, True, "exact_root")

    for k in range(1, max_iter + 1):
        slope = _finite(df(x), "df(x)")
        if slope == 0.0:
            return _result(history, False, "zero_derivative")

        candidate = x - fx / slope
        if not isfinite(candidate):
            return _result(history, False, "nonfinite_step")
        if candidate == x:
            return _result(history, False, "stagnation")

        step = abs(candidate - x)
        x = candidate
        fx = _finite(f(x), "f(x)")
        history.append(Iteration(k, x, fx))

        if fx == 0.0:
            return _result(history, True, "exact_root")
        if step <= atol + rtol * abs(x) and abs(fx) <= ftol:
            return _result(history, True, "step_and_residual_tolerance")

    return _result(history, False, "max_iterations")
