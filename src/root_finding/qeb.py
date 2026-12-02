"""QEB V1.0 in binary64 with outward bounds on its quadratic model.

The enclosure computations treat the reported function and derivative values
as exact inputs to the model. The caller must supply a valid Lipschitz bound.
Rounding of black-box function evaluations is outside the model, so the
returned brackets are numerical results, not certified root enclosures.
"""

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from math import inf, isfinite, isqrt, nextafter
from time import perf_counter_ns

from .solvers import ScalarFunction, _finite

LipschitzProvider = Callable[[float, float], float | None]
FloatInterval = tuple[float, float]
RationalInterval = tuple[Fraction, Fraction]
_CALLBACK_ERRORS = (ArithmeticError, ValueError, TypeError, NotImplementedError)


@dataclass(frozen=True)
class QEBCosts:
    """Cumulative callback counts and time spent obtaining Lipschitz bounds."""

    n_f: int = 0
    n_df: int = 0
    n_lipschitz: int = 0
    n_endpoint_f: int = 0
    n_accelerated: int = 0
    n_fallback: int = 0
    n_lipschitz_ns: int = 0


@dataclass(frozen=True)
class QEBStep:
    """The retained bracket, bisection half and any zero-rejected proposal."""

    iteration: int
    interval: FloatInterval
    half_interval: FloatInterval | None
    used_acceleration: bool
    reason: str
    costs: QEBCosts
    trial_interval: FloatInterval | None = None


@dataclass(frozen=True)
class QEBResult:
    """Numerical root estimate, final bracket, stopping reason, and trace.

    An interval-width stop gives a geometric bound measured from the rounded
    midpoint, assuming the bracket contains a root. A computed zero has no
    reported error bound. The history begins with the input bracket.
    """

    root: float
    interval: FloatInterval
    error_bound: float | None
    converged: bool
    reason: str
    history: tuple[QEBStep, ...]
    costs: QEBCosts

    @property
    def iterations(self) -> int:
        """Number of attempted outer iterations."""
        return self.history[-1].iteration


def _sqrt_bounds(value: Fraction) -> RationalInterval:
    """Enclose a positive radical in a relative 80-bit dyadic interval."""
    exponent = (value.numerator.bit_length() - value.denominator.bit_length()) // 2
    shift = 80 - exponent
    if shift >= 0:
        numerator, denominator = value.numerator << (2 * shift), value.denominator
        scale = Fraction(1, 1 << shift)
    else:
        numerator, denominator = value.numerator, value.denominator << (-2 * shift)
        scale = Fraction(1 << (-shift))
    floor = isqrt(numerator // denominator)
    lower = floor * scale
    upper = lower if floor * floor * denominator == numerator else lower + scale
    return lower, upper


def _real_root_bounds(
    a: Fraction, b: Fraction, c: Fraction, discriminant: Fraction
) -> tuple[RationalInterval, RationalInterval]:
    """Enclose both distinct roots with a cancellation-resistant formula."""
    radical_lo, radical_hi = _sqrt_bounds(discriminant)
    # q uses the sign of b to add quantities of the same sign. The other
    # root follows from the product of the two roots.
    if b >= 0:
        q_lo, q_hi = -(b + radical_hi) / 2, -(b + radical_lo) / 2
    else:
        q_lo, q_hi = (-b + radical_lo) / 2, (-b + radical_hi) / 2

    first = q_lo / a, q_hi / a
    second = c / q_lo, c / q_hi
    first_lo, first_hi = min(first), max(first)
    second_lo, second_hi = min(second), max(second)
    return (
        (min(first_lo, second_lo), min(first_hi, second_hi)),
        (max(first_lo, second_lo), max(first_hi, second_hi)),
    )


def _quadratic_nonnegative(
    a: Fraction, b: Fraction, c: Fraction, domain: RationalInterval
) -> list[RationalInterval]:
    """Enclose all closed components satisfying a*z**2 + b*z + c >= 0."""
    lo, hi = domain
    if a == 0:
        if b == 0:
            return [domain] if c >= 0 else []
        cut = -c / b
        interval = (max(lo, cut), hi) if b > 0 else (lo, min(hi, cut))
        return [interval] if interval[0] <= interval[1] else []

    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        return [domain] if a > 0 else []
    if discriminant == 0:
        if a > 0:
            return [domain]
        point = -b / (2 * a)
        return [(point, point)] if lo <= point <= hi else []

    lower_root, upper_root = _real_root_bounds(a, b, c, discriminant)
    if a > 0:
        candidates = [(lo, min(hi, lower_root[1])), (max(lo, upper_root[0]), hi)]
    else:
        candidates = [(max(lo, lower_root[0]), min(hi, upper_root[1]))]
    return [(left, right) for left, right in candidates if left <= right]


def _envelope_components(
    fc: Fraction,
    dc: Fraction,
    lipschitz: Fraction,
    center: Fraction,
    half: RationalInterval,
) -> list[RationalInterval]:
    """Return outward enclosures of all feasible components in x coordinates."""
    domain = half[0] - center, half[1] - center
    curvature = lipschitz / 2
    lower = _quadratic_nonnegative(curvature, -dc, -fc, domain)
    upper = _quadratic_nonnegative(curvature, dc, fc, domain)
    intersections = []
    for low_left, low_right in lower:
        for upp_left, upp_right in upper:
            left, right = max(low_left, upp_left), min(low_right, upp_right)
            if left <= right:
                intersections.append((center + left, center + right))
    return intersections


def _envelope_hull(
    fc: Fraction,
    dc: Fraction,
    lipschitz: Fraction,
    center: Fraction,
    half: RationalInterval,
) -> RationalInterval | None:
    """Enclose the hull of the complete feasible set, or return None if empty."""
    components = _envelope_components(fc, dc, lipschitz, center, half)
    if not components:
        return None
    return min(left for left, _ in components), max(right for _, right in components)


def _round_down(value: Fraction) -> float:
    number = float(value)
    return nextafter(number, -inf) if Fraction(number) > value else number


def _round_up(value: Fraction) -> float:
    try:
        number = float(value)
    except OverflowError:
        return inf
    return nextafter(number, inf) if Fraction(number) < value else number


def _midpoint(a: float, b: float) -> float:
    width = b - a
    return a + width / 2 if isfinite(width) else a / 2 + b / 2


def _midpoint_bound(a: float, b: float, midpoint: float) -> float:
    left, middle, right = Fraction(a), Fraction(midpoint), Fraction(b)
    return _round_up(max(middle - left, right - middle))


@dataclass(frozen=True)
class _Bracket:
    a: float
    b: float
    fa: float
    fb: float

    @property
    def interval(self) -> FloatInterval:
        return self.a, self.b

    def bisect(self, c: float, fc: float) -> "_Bracket":
        if (self.fa < 0) != (fc < 0):
            return _Bracket(self.a, c, self.fa, fc)
        return _Bracket(c, self.b, fc, self.fb)


@dataclass(frozen=True)
class _EnclosureAttempt:
    bracket: _Bracket
    reason: str
    zero: float | None = None
    trial_interval: FloatInterval | None = None


def qeb(
    f: ScalarFunction,
    a: float,
    b: float,
    *,
    df: ScalarFunction | None = None,
    lipschitz: LipschitzProvider | None = None,
    atol: float = 1e-12,
    max_iter: int = 100,
) -> QEBResult:
    """Apply QEB V1.0 to a continuous scalar function on [a, b].

    The ordered endpoints must have opposite signs or a computed zero. A
    finite positive atol is required. For acceleration, the caller supplies
    df(c) and a verified nonnegative bound on the Lipschitz constant of df on
    each retained half. Optional callbacks that cannot deliver reliable data
    may return None (bound provider) or raise an arithmetic or value error.

    Each step first bisects, then tries the hull of the quadratic feasible
    set. An invalid model, a rejected endpoint, or an uninformative enclosure
    retains the whole bisection half. A computed zero at a proposed endpoint
    keeps this sign bracket and terminates with no error bound. The result
    is not a numerical certificate.
    """
    a, b = _finite(a, "a"), _finite(b, "b")
    atol = _finite(atol, "atol")
    if a >= b:
        raise ValueError("The bracket must satisfy a < b.")
    if atol <= 0:
        raise ValueError("atol must be positive.")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer.")
    if not callable(f) or any(
        callback is not None and not callable(callback) for callback in (df, lipschitz)
    ):
        raise ValueError("f and supplied derivative and Lipschitz callbacks must be callable.")

    counts = dict(
        n_f=0, n_df=0, n_lipschitz=0, n_endpoint_f=0,
        n_accelerated=0, n_fallback=0, n_lipschitz_ns=0,
    )
    history: list[QEBStep] = []

    def evaluate(x: float, *, endpoint: bool = False) -> float:
        counts["n_f"] += 1
        if endpoint:
            counts["n_endpoint_f"] += 1
        return _finite(f(x), "f(x)")

    def record(
        k: int,
        interval: FloatInterval,
        half: FloatInterval | None,
        reason: str,
        trial_interval: FloatInterval | None = None,
    ) -> None:
        history.append(
            QEBStep(k, interval, half, reason == "accelerated", reason,
                    QEBCosts(**counts), trial_interval)
        )

    def finish(
        interval: FloatInterval, reason: str, *, zero: float | None = None
    ) -> QEBResult:
        root = _midpoint(*interval) if zero is None else zero
        bound = _midpoint_bound(*interval, root) if zero is None else None
        return QEBResult(
            root, interval, bound,
            reason in {"interval_tolerance", "computed_zero"},
            reason, tuple(history), QEBCosts(**counts),
        )

    fa = evaluate(a)
    fb = evaluate(b) if fa != 0 else None
    record(0, (a, b), None, "initial")
    if fa == 0 or fb == 0:
        return finish((a, b), "computed_zero", zero=a if fa == 0 else b)
    assert fb is not None
    if (fa < 0) == (fb < 0):
        raise ValueError("The bracket endpoints must have opposite signs.")
    bracket = _Bracket(a, b, fa, fb)

    def accelerate(half: _Bracket, c: float, fc: float) -> _EnclosureAttempt:
        if df is None or lipschitz is None:
            return _EnclosureAttempt(half, "acceleration_unavailable")
        try:
            counts["n_df"] += 1
            dc = _finite(df(c), "df(c)")
        except _CALLBACK_ERRORS:
            return _EnclosureAttempt(half, "invalid_derivative")

        counts["n_lipschitz"] += 1
        start = perf_counter_ns()
        try:
            value = lipschitz(half.a, half.b)
        except _CALLBACK_ERRORS:
            return _EnclosureAttempt(half, "invalid_lipschitz")
        finally:
            counts["n_lipschitz_ns"] += perf_counter_ns() - start
        if value is None:
            return _EnclosureAttempt(half, "lipschitz_unavailable")
        try:
            bound = _finite(value, "Lipschitz bound")
        except ValueError:
            return _EnclosureAttempt(half, "invalid_lipschitz")
        if bound < 0:
            return _EnclosureAttempt(half, "invalid_lipschitz")

        proposed = _envelope_hull(
            Fraction(fc), Fraction(dc), Fraction(bound), Fraction(c),
            (Fraction(half.a), Fraction(half.b)),
        )
        if proposed is None:
            return _EnclosureAttempt(half, "empty_envelope")
        left, right = _round_down(proposed[0]), _round_up(proposed[1])
        if not half.a <= left <= right <= half.b:
            return _EnclosureAttempt(half, "invalid_enclosure")
        if (left, right) == half.interval:
            return _EnclosureAttempt(half, "enclosure_did_not_contract")

        try:
            f_left = half.fa if left == half.a else evaluate(left, endpoint=True)
            if f_left == 0:
                return _EnclosureAttempt(half, "enclosure_computed_zero", left, (left, right))
            if left == right:
                f_right = f_left
            else:
                f_right = half.fb if right == half.b else evaluate(right, endpoint=True)
        except _CALLBACK_ERRORS:
            return _EnclosureAttempt(half, "invalid_enclosure_value")

        if f_right == 0:
            return _EnclosureAttempt(half, "enclosure_computed_zero", right, (left, right))
        if (f_left < 0) != (half.fa < 0) or (f_right < 0) != (half.fb < 0):
            return _EnclosureAttempt(half, "enclosure_sign_mismatch")
        return _EnclosureAttempt(_Bracket(left, right, f_left, f_right), "accelerated")

    for k in range(1, max_iter + 1):
        c = _midpoint(*bracket.interval)
        if _midpoint_bound(*bracket.interval, c) <= atol:
            return finish(bracket.interval, "interval_tolerance")
        if c == bracket.a or c == bracket.b:
            return finish(bracket.interval, "stagnation")
        try:
            fc = evaluate(c)
        except _CALLBACK_ERRORS:
            record(k, bracket.interval, None, "invalid_midpoint_value")
            return finish(bracket.interval, "invalid_midpoint_value")
        if fc == 0:
            record(k, bracket.interval, None, "computed_zero")
            return finish(bracket.interval, "computed_zero", zero=c)

        half = bracket.bisect(c, fc)
        attempt = accelerate(half, c, fc)
        bracket = attempt.bracket
        counts["n_accelerated" if attempt.reason == "accelerated" else "n_fallback"] += 1
        record(k, bracket.interval, half.interval, attempt.reason, attempt.trial_interval)
        if attempt.zero is not None:
            return finish(bracket.interval, "computed_zero", zero=attempt.zero)

    if _midpoint_bound(*bracket.interval, _midpoint(*bracket.interval)) <= atol:
        return finish(bracket.interval, "interval_tolerance")
    return finish(bracket.interval, "max_iterations")

