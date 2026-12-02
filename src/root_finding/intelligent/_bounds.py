"""Conservative real interval extensions built with exact rational arithmetic.

Elementary transcendental values are enclosed by rational series and explicit
remainder bounds. A failed enclosure is inconclusive.
"""

from fractions import Fraction
from math import inf, isfinite, nextafter

from sympy import Abs, Add, E, Expr, Integer, Mul, Pow, Rational, Symbol, cos, exp, log, sign, sin


Interval = tuple[Fraction, Fraction]
_ZERO = Fraction(0)
_ONE = Fraction(1)
_UNIT = (-_ONE, _ONE)
_GRID = 1 << 96
_MAX_BITS = 4096
_MAX_NODES = 512
_MAX_DEPTH = 64
_MAX_POWER = 128
_MAX_EXP_ARGUMENT = 1024
_MAX_TRIG_ARGUMENT = 1 << 40


class BoundUnavailable(ValueError):
    """No reliable enclosure was obtained within the supported operations."""


def _checked(interval: Interval) -> Interval:
    for value in interval:
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > _MAX_BITS:
            raise BoundUnavailable("Rational arithmetic exceeded its size budget.")
    return interval


def _outward(interval: Interval) -> Interval:
    """Outward rounding to a fixed rational grid, with no float conversion."""
    lower, upper = interval
    return (
        Fraction((lower.numerator * _GRID) // lower.denominator, _GRID),
        Fraction(-((-upper.numerator * _GRID) // upper.denominator), _GRID),
    )


def _multiply(left: Interval, right: Interval) -> Interval:
    products = (
        left[0] * right[0],
        left[0] * right[1],
        left[1] * right[0],
        left[1] * right[1],
    )
    return min(products), max(products)


def _square(interval: Interval) -> Interval:
    lower, upper = interval
    extremes = lower * lower, upper * upper
    return (_ZERO if lower <= 0 <= upper else min(extremes)), max(extremes)


def _reciprocal(interval: Interval) -> Interval:
    lower, upper = interval
    if lower <= 0 <= upper:
        raise BoundUnavailable("A denominator enclosure contains zero.")
    return _ONE / upper, _ONE / lower


def _integer_power(interval: Interval, exponent: int) -> Interval:
    if not exponent:
        return _ONE, _ONE
    if exponent < 0:
        return _integer_power(_reciprocal(interval), -exponent)
    if exponent > _MAX_POWER or any(
        max(value.numerator.bit_length(), value.denominator.bit_length()) * exponent > 2 * _MAX_BITS
        for value in interval
    ):
        raise BoundUnavailable("Integer power exceeded the rational arithmetic budget.")
    lower, upper = interval
    if exponent % 2:
        return lower**exponent, upper**exponent
    near = _ZERO if lower <= 0 <= upper else min(abs(lower), abs(upper))
    return near**exponent, max(abs(lower), abs(upper))**exponent


def _unit_clip(interval: Interval) -> Interval:
    return max(-_ONE, interval[0]), min(_ONE, interval[1])


def _small_trig(x: Fraction, cosine: bool) -> Interval:
    """Alternating Taylor bounds at an exact point with 0 <= x <= 1."""
    term = _ONE if cosine else x
    power = 0 if cosine else 1
    total = term
    for _ in range(15):
        term *= -x * x / ((power + 1) * (power + 2))
        power += 2
        total += term
    next_total = total - term * x * x / ((power + 1) * (power + 2))
    return min(total, next_total), max(total, next_total)


def _trig_point(x: Fraction, cosine: bool) -> Interval:
    if abs(x) > _MAX_TRIG_ARGUMENT:
        return _UNIT
    reduced = abs(x)
    halvings = 0
    while reduced > 1:
        reduced /= 2
        halvings += 1
    lower, upper = _outward((reduced, reduced))
    input_slack = upper - lower
    def reduced_enclosure(use_cosine: bool) -> Interval:
        lo, hi = _small_trig(lower, use_cosine)
        # Both functions are globally 1-Lipschitz on the real line.
        return _unit_clip(_outward((lo - input_slack, hi + input_slack)))

    if not halvings:
        enclosure = reduced_enclosure(cosine)
        return (-enclosure[1], -enclosure[0]) if x < 0 and not cosine else enclosure
    sine, cosine_interval = reduced_enclosure(False), reduced_enclosure(True)
    for _ in range(halvings):
        product_lo, product_hi = _multiply(sine, cosine_interval)
        square_lo, square_hi = _square(cosine_interval)
        sine = _unit_clip(_outward((2 * product_lo, 2 * product_hi)))
        cosine_interval = _unit_clip(_outward((2 * square_lo - 1, 2 * square_hi - 1)))
    if cosine:
        return cosine_interval
    return (-sine[1], -sine[0]) if x < 0 else sine


def _trig_range(interval: Interval, cosine: bool) -> Interval:
    lower, upper = interval
    if lower == upper:
        return _trig_point(lower, cosine)
    if -1 <= lower <= upper <= 1:
        # cos(x) >= 1 - x^2/2 on this range, so sin is increasing.
        # Cosine is even and decreases as |x| increases.
        if cosine:
            far = max(abs(lower), abs(upper))
            near = _ZERO if lower <= 0 <= upper else min(abs(lower), abs(upper))
            return _trig_point(far, True)[0], _trig_point(near, True)[1]
        return _trig_point(lower, False)[0], _trig_point(upper, False)[1]
    center = (lower + upper) / 2
    radius = (upper - lower) / 2
    if radius >= 1:
        return _UNIT
    point_lo, point_hi = _trig_point(center, cosine)
    return _unit_clip((point_lo - radius, point_hi + radius))


def _exp_series(x: Fraction) -> Interval:
    """Enclose exp(x) at an exact point with 0 <= x <= 1."""
    term = total = _ONE
    for index in range(1, 27):
        term *= x / index
        total += term
    # After the first omitted term, every ratio is at most x/28.
    tail = term * x / 27 / (1 - x / 28)
    return total, total + tail


def _exp_point(x: Fraction) -> Interval:
    if abs(x) > _MAX_EXP_ARGUMENT:
        raise BoundUnavailable("The exponential argument exceeds the supported range.")
    reduced = abs(x)
    halvings = 0
    while reduced > 1:
        reduced /= 2
        halvings += 1
    lower, upper = _outward((reduced, reduced))
    series_lo, series_hi = _exp_series(lower)
    if lower != upper:
        series_hi = _exp_series(upper)[1]
    enclosure = _outward((series_lo, series_hi))
    for _ in range(halvings):
        enclosure = _outward(_square(enclosure))
    return _reciprocal(enclosure) if x < 0 else enclosure


def _log_series(z: Fraction) -> Interval:
    """Bound 2 atanh(z) for 0 <= z < 1 using a geometric remainder."""
    power = z
    square = z * z
    total = _ZERO
    for index in range(32):
        total += power / (2 * index + 1)
        power *= square
    tail = power / (65 * (1 - square))
    return 2 * total, 2 * (total + tail)


def _log_unit(x: Fraction) -> Interval:
    z = (x - 1) / (x + 1)
    lower, upper = _outward((z, z))
    series_lo, series_hi = _log_series(lower)
    if lower != upper:
        series_hi = _log_series(upper)[1]
    return _outward((series_lo, series_hi))


_LOG_TWO = _log_unit(Fraction(2))


def _log_point(x: Fraction) -> Interval:
    if x <= 0:
        raise BoundUnavailable("A logarithm argument is not certified positive.")
    exponent = x.numerator.bit_length() - x.denominator.bit_length()
    scale = Fraction(1 << exponent) if exponent >= 0 else Fraction(1, 1 << -exponent)
    reduced = x / scale
    if reduced < 1:
        exponent -= 1
        reduced *= 2
    # reduced is in [1, 2), so the atanh series argument is at most 1/3.
    lower, upper = _log_unit(reduced)
    offset_lo, offset_hi = sorted((exponent * _LOG_TWO[0], exponent * _LOG_TWO[1]))
    return lower + offset_lo, upper + offset_hi


def evaluate_interval(expr: Expr, variable: Symbol, interval: Interval) -> Interval:
    """Enclose a trusted symbolic expression on a closed rational interval.

    The caller checks constraints from the original syntax separately when
    symbolic simplification may have removed a domain restriction.
    """
    try:
        lower, upper = (Fraction(value) for value in interval)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError) as error:
        raise BoundUnavailable("Expected two finite rational interval endpoints.") from error
    if lower > upper:
        raise BoundUnavailable("Expected ordered interval endpoints.")
    domain = _checked((lower, upper))
    nodes = 0
    cache: dict[Expr, Interval] = {}

    def visit(node: Expr, depth: int) -> Interval:
        nonlocal nodes
        if depth > _MAX_DEPTH or nodes >= _MAX_NODES:
            raise BoundUnavailable("The expression exceeds the interval evaluation budget.")
        if node in cache:
            return cache[node]
        nodes += 1
        value = _checked(enclose(node, depth))
        cache[node] = value
        return value

    def enclose(node: Expr, depth: int) -> Interval:
        if node == variable:
            return domain
        if isinstance(node, Rational):
            value = Fraction(int(node.p), int(node.q))
            return value, value
        if node == E:
            return _exp_point(_ONE)
        if node.func in (Add, Mul):
            result = (_ZERO, _ZERO) if node.func == Add else (_ONE, _ONE)
            for child in node.args:
                a, b = visit(child, depth + 1)
                result = _checked(
                    (result[0] + a, result[1] + b) if node.func == Add
                    else _multiply(result, (a, b))
                )
            return result
        if node.func == Pow and isinstance(node.exp, Integer):
            return _integer_power(visit(node.base, depth + 1), int(node.exp))
        if node.func in (Abs, sign, sin, cos, exp, log):
            a, b = visit(node.args[0], depth + 1)
            if node.func == Abs:
                near = _ZERO if a <= 0 <= b else min(abs(a), abs(b))
                return near, max(abs(a), abs(b))
            if node.func == sign:
                return Fraction((a > 0) - (a < 0)), Fraction((b > 0) - (b < 0))
            if node.func in (sin, cos):
                return _trig_range((a, b), cosine=node.func == cos)
            monotone = _exp_point if node.func == exp else _log_point
            return monotone(a) if a == b else (monotone(a)[0], monotone(b)[1])
        raise BoundUnavailable(f"No supported interval rule for {node.func.__name__}.")

    return visit(expr, 0)


def upper_float(value: Fraction) -> float:
    """Convert a rational upper bound to finite binary64, rounding outwards."""
    try:
        result = float(value)
    except OverflowError as error:
        raise BoundUnavailable("The upper bound exceeds finite binary64 range.") from error
    if isfinite(result) and Fraction(result) < value:
        result = nextafter(result, inf)
    if not isfinite(result):
        raise BoundUnavailable("The upper bound exceeds finite binary64 range.")
    return result

