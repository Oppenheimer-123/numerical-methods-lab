"""Fixed-step gradient descent on the scalar quadratic f(x) = a*x**2/2."""

from dataclasses import dataclass
from decimal import Decimal, DecimalException, ROUND_CEILING, localcontext
from fractions import Fraction
import math

MAX_ITERATIONS = 10_000


@dataclass(frozen=True)
class Iteration:
    """A finite state and diagnostics, with its outgoing update when attempted."""

    k: int
    x: float
    gradient: float | None
    delta: float | None
    loss: float | None
    error: float


@dataclass(frozen=True)
class Simulation:
    """A finite-horizon run and the theoretical first tolerance hit."""

    a: float
    eta: float
    x0: float
    iterations: int
    tolerance: float
    records: tuple[Iteration, ...]
    regime: str
    stability: str
    exact_multiplier: Fraction
    multiplier: float | None
    contraction: float | None
    actual_iterations: int | None
    theoretical_iterations: int | None
    stop_reason: str


def _as_finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number.")
    try:
        value = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be a finite real number.") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite real number.")
    return value


def _parameters(a: float, eta: float) -> tuple[float, float]:
    a, eta = _as_finite("a", a), _as_finite("eta", eta)
    if a <= 0 or eta < 0:
        raise ValueError("a must be positive and eta must be nonnegative.")
    return a, eta


def _iteration_count(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_ITERATIONS:
        raise ValueError(f"The iteration count must be an integer from 0 to {MAX_ITERATIONS}.")


def _multiplier(a: float, eta: float) -> Fraction:
    # The exact dyadic product distinguishes adjacent binary64 values at a boundary.
    return 1 - Fraction(a) * Fraction(eta)


def _regime(r: Fraction) -> str:
    if r == 1:
        return "stationary"
    if r > 0:
        return "monotone"
    if r == 0:
        return "one_step"
    if r > -1:
        return "oscillatory_convergent"
    if r == -1:
        return "persistent_oscillation"
    return "oscillatory_divergent"


def classify(a: float, eta: float) -> str:
    """Classify the coefficient's behavior for a nonzero initial state."""
    return _regime(_multiplier(*_parameters(a, eta)))


def _finite_result(value: float | Fraction | Decimal) -> float | None:
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def _decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


def theoretical_state(a: float, eta: float, x0: float, k: int) -> float | None:
    """Evaluate r**k*x0 independently, or return None if it exceeds binary64 range."""
    r = _multiplier(*_parameters(a, eta))
    x0 = _as_finite("x0", x0)
    _iteration_count(k)
    if k == 0 or x0 == 0:
        return x0
    with localcontext() as context:
        context.prec = 64
        try:
            value = _decimal(r) ** k * Decimal.from_float(x0)
        except DecimalException:
            return None
    return _finite_result(value)


def symmetric_steps(a: float, alpha: float) -> tuple[float, float]:
    """Round (1-alpha)/a and (1+alpha)/a to usable binary64 step sizes."""
    a, _ = _parameters(a, 0.0)
    alpha = _as_finite("alpha", alpha)
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between zero and one.")
    lower = _finite_result((1 - Fraction(alpha)) / Fraction(a))
    upper = _finite_result((1 + Fraction(alpha)) / Fraction(a))
    if (lower is None or upper is None
            or not 0 < _multiplier(a, lower) < 1
            or not -1 < _multiplier(a, upper) < 0):
        raise ValueError("These two distinct convergent steps cannot be represented in binary64.")
    return lower, upper


def _target_count(q: Fraction, error: float, tolerance: float) -> int | None:
    if error <= tolerance:
        return 0
    if q == 0:
        return 1
    if q >= 1:
        return None

    gap = 1 - q
    # Near q=1, enough digits are needed both to resolve the gap and to round
    # the potentially very large iteration count without losing integer digits.
    gap_bits = gap.denominator.bit_length() - gap.numerator.bit_length()
    with localcontext() as context:
        context.prec = 64 + math.ceil(2 * gap_bits * math.log10(2))
        ratio = Decimal.from_float(tolerance) / Decimal.from_float(error)
        count = int((ratio.ln() / _decimal(q).ln()).to_integral_value(rounding=ROUND_CEILING))

    # Check the threshold exactly whenever the rational power is manageable.
    if count * q.denominator.bit_length() <= 200_000:
        target = Fraction(tolerance)
        preceding = Fraction(error) * q ** (count - 1)
        if preceding <= target:
            return count - 1
        if preceding * q > target:
            return count + 1
    return count


def _objective(a: float, x: float) -> float | None:
    """Evaluate a*x**2/2 without avoidable intermediate overflow or underflow."""
    a_part, a_exponent = math.frexp(a)
    x_part, x_exponent = math.frexp(x)
    try:
        return math.ldexp(0.5 * a_part * x_part * x_part, a_exponent + 2 * x_exponent)
    except OverflowError:
        return None


def simulate(
    a: float,
    eta: float,
    x0: float,
    iterations: int = 20,
    tolerance: float = 1e-8,
) -> Simulation:
    """Run the actual gradient/update recurrence through the requested horizon.

    The zero-based index of the first state within tolerance is reported
    independently. Nonfinite diagnostics or updates stop the run and are
    represented as unavailable. The final horizon row has no outgoing update.
    """
    a, eta = _parameters(a, eta)
    x0 = _as_finite("x0", x0)
    tolerance = _as_finite("tolerance", tolerance)
    if tolerance <= 0:
        raise ValueError("tolerance must be positive.")
    _iteration_count(iterations)

    r = _multiplier(a, eta)
    q = abs(r)
    stability = "asymptotically_stable" if q < 1 else "stable" if q == 1 else "unstable"
    planned_hit = _target_count(q, abs(x0), tolerance)
    records = []
    first_hit = None
    stop = "iteration_limit"
    x = x0
    for k in range(iterations + 1):
        error = abs(x)
        if first_hit is None and error <= tolerance:
            first_hit = k
        gradient = _finite_result(a * x)
        loss = _objective(a, x)
        update = None
        x_next = None
        if gradient is not None and loss is not None and k < iterations:
            update = _finite_result(-eta * gradient)
            if update is not None:
                x_next = _finite_result(x + update)
        records.append(Iteration(k, x, gradient, update, loss, error))
        if gradient is None or loss is None or (k < iterations and x_next is None):
            stop = "nonfinite"
            break
        if x_next is not None:
            x = x_next

    return Simulation(
        a, eta, x0, iterations, tolerance, tuple(records), _regime(r), stability,
        r, _finite_result(r), _finite_result(q), first_hit, planned_hit, stop,
    )
