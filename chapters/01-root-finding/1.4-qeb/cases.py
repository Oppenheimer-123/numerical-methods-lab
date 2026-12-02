"""Benchmarks with analytic derivative information and independent reference roots."""

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
import math

import mpmath as mp

Scalar = Callable[[float], float]
Bound = Callable[[float, float], float | None]
Range = Callable[[float, float], tuple[float, float] | None]


@dataclass(frozen=True)
class Case:
    key: str
    group: str
    label: str
    f: Scalar
    df: Scalar
    interval: tuple[float, float]
    lipschitz: Bound | None
    derivative_range: Range
    references: Callable[[], tuple[mp.mpf, ...]]
    source: str
    atol: float = 1e-12
    x0: float | None = None
    valid_bracket: bool = True

    @property
    def newton_start(self) -> float:
        a, b = self.interval
        return self.x0 if self.x0 is not None else a + (b - a) / 2


def outward(q: Fraction, direction: float = math.inf) -> float:
    r = float(q)
    if (r < q and direction > 0) or (r > q and direction < 0):
        return math.nextafter(r, direction)
    return r


def exact_power_bound(factor: int, power: int) -> Bound:
    def bound(u: float, v: float) -> float:
        return outward(factor * Fraction(max(abs(u), abs(v)))**power)
    return bound


def exp_bounds(x: float) -> tuple[float, float]:
    """For x in [0, 1], bound exp(x) by an exact series and geometric tail."""
    t = Fraction(x)
    if not 0 <= t <= 1:
        raise ValueError("The exponential bound is defined on [0, 1].")
    term = total = Fraction(1)
    for k in range(1, 18):
        term *= t / k
        total += term
    tail = term * t / 18 / (1 - t / 19)
    return outward(total, -math.inf), outward(total + tail)


def scale_bound(u: float, v: float, *, scale: float = 1.0) -> float:
    return outward(2 * Fraction(abs(scale)))


def square_range(u: float, v: float, *, scale: float = 1.0) -> tuple[float, float]:
    lo, hi = sorted((2 * Fraction(scale) * Fraction(u), 2 * Fraction(scale) * Fraction(v)))
    return outward(lo, -math.inf), outward(hi)


def square_extrema(u: float, v: float) -> tuple[float, float]:
    return (0.0 if u <= 0 <= v else min(abs(u), abs(v))), max(abs(u), abs(v))


def cubic_range(u: float, v: float, offset: int = 0) -> tuple[float, float]:
    near, far = square_extrema(u, v)
    return (
        outward(3 * Fraction(near)**2 + offset, -math.inf),
        outward(3 * Fraction(far)**2 + offset),
    )


def fifth_range(u: float, v: float) -> tuple[float, float]:
    near, far = square_extrema(u, v)
    return (
        outward(5 * Fraction(near)**4 - 1, -math.inf),
        outward(5 * Fraction(far)**4 - 1),
    )


def cubic_reference() -> tuple[mp.mpf, ...]:
    return (mp.findroot(lambda x: x**3 - 2*x + 2, (-2, -1)),)


def sqrt_two() -> tuple[mp.mpf, ...]:
    return (mp.sqrt(2),)


def rounded_range(lo: float, hi: float) -> tuple[float, float]:
    """Pad ordinary libm evaluations. This is a float comparator, not a proof."""
    return math.nextafter(lo, -math.inf), math.nextafter(hi, math.inf)


def scaled_square(key: str, coefficient: float, bounds: Bound | None = None) -> Case:
    return Case(
        key, "stress", f"{coefficient:g} × (x²−2)",
        lambda x: coefficient * (x*x - 2), lambda x: coefficient * (2*x),
        (1.0, 2.0), bounds or (lambda u, v: scale_bound(u, v, scale=coefficient)),
        lambda u, v: square_range(u, v, scale=coefficient),
        sqrt_two, "Analytic sqrt(2), 100-digit arithmetic",
    )


SQRT2 = Case(
    "sqrt2", "primary", "x² − 2", lambda x: x*x - 2, lambda x: 2*x,
    (1.0, 2.0), scale_bound, square_range, sqrt_two, "Analytic sqrt(2), 100 digits",
)

PRIMARY = (
    SQRT2,
    Case("cos_x", "primary", "cos(x) − x", lambda x: math.cos(x) - x,
         lambda x: -math.sin(x) - 1, (0.0, 1.0), lambda u, v: 1.0,
         lambda u, v: rounded_range(-math.sin(v)-1, -math.sin(u)-1),
         lambda: (mp.findroot(lambda x: mp.cos(x)-x, (0, 1)),), "mpmath secant, 100 digits"),
    Case("exp2", "primary", "exp(x) − 2", lambda x: math.exp(x)-2, math.exp,
         (0.0, 1.0), lambda u, v: exp_bounds(v)[1],
         lambda u, v: (exp_bounds(u)[0], exp_bounds(v)[1]),
         lambda: (mp.log(2),), "Analytic log(2), 100 digits"),
    Case("newton_cycle", "primary", "x³ − 2x + 2", lambda x: x**3-2*x+2,
         lambda x: 3*x*x-2, (-3.0, 0.0), exact_power_bound(6, 1),
         lambda u, v: cubic_range(u, v, -2), cubic_reference, "mpmath secant, 100 digits"),
    Case("odd_multiple", "primary", "x³", lambda x: x**3, lambda x: 3*x*x,
         (-1.0, 2.0), exact_power_bound(6, 1), cubic_range,
         lambda: (mp.mpf(0),), "Exact zero"),
    Case("non_lipschitz", "primary", "x + x√|x|", lambda x: x+x*math.sqrt(abs(x)),
         lambda x: 1+1.5*math.sqrt(abs(x)), (-1.0, 2.0), None,
         lambda u, v: rounded_range(*(1+1.5*math.sqrt(x) for x in square_extrema(u, v))),
         lambda: (mp.mpf(0),), "Exact zero"),
    Case("fifth", "primary", "x⁵ − x − 1", lambda x: x**5-x-1, lambda x: 5*x**4-1,
         (1.0, 2.0), exact_power_bound(20, 3), fifth_range,
         lambda: (mp.findroot(lambda x: x**5-x-1, (1, 2)),), "mpmath secant, 100 digits"),
    Case("sin_half", "primary", "sin(x) − 0.5", lambda x: math.sin(x)-0.5,
         math.cos, (0.0, 1.0), lambda u, v: 1.0,
         lambda u, v: rounded_range(math.cos(v), math.cos(u)),
         lambda: (mp.pi/6,), "Analytic pi/6, 100 digits"),
)

STRESS = (
    Case("zero_derivative", "stress", "x³ − 1/8", lambda x: x**3-0.125, lambda x: 3*x*x,
         (-1.0, 1.0), exact_power_bound(6, 1), cubic_range, lambda: (mp.mpf("0.5"),), "Exact 1/2"),
    Case("flat", "stress", "10⁻¹²(x − 3/8)", lambda x: 1e-12*(x-0.375),
         lambda x: 1e-12, (0.0, 1.0), lambda u, v: 0.0,
         lambda u, v: (1e-12, 1e-12), lambda: (mp.mpf("0.375"),), "Exact 3/8"),
    Case("multiple_roots", "stress", "(x+2)(x−¼)(x−3/2)",
         lambda x: (x+2)*(x-0.25)*(x-1.5), lambda x: 3*x*x+0.5*x-3.125,
         (-3.0, 2.0), lambda u, v: outward(max(abs(6*Fraction(u)+Fraction(1,2)),
                                               abs(6*Fraction(v)+Fraction(1,2)))),
         lambda u, v: (
             outward(min(3*t*t+t/2-Fraction(25,8) for t in
                         (*map(Fraction, (u,v)), max(Fraction(u), min(Fraction(v), Fraction(-1,12))))),
                     -math.inf),
             outward(max(3*t*t+t/2-Fraction(25,8) for t in map(Fraction, (u,v)))),
         ),
         lambda: tuple(map(mp.mpf, ("-2", "0.25", "1.5"))), "Three exact roots"),
    Case("wide", "stress", "x − 1 on a wide bracket", lambda x: x-1, lambda x: 1.0,
         (-1e150, 1e150), lambda u, v: 0.0, lambda u, v: (1.0, 1.0),
         lambda: (mp.mpf(1),), "Exact 1"),
    Case("adjacent", "stress", "sqrt(2) between adjacent floats", SQRT2.f, SQRT2.df,
         (math.nextafter(math.sqrt(2), -math.inf), math.sqrt(2)), scale_bound, square_range,
         sqrt_two, SQRT2.source, atol=1e-18),
    Case("linear", "stress", "3x − 1, L=0", lambda x: 3*x-1, lambda x: 3.0,
         (0.0, 1.0), lambda u, v: 0.0, lambda u, v: (3.0, 3.0),
         lambda: (mp.mpf(1)/3,), "Exact 1/3"),
    scaled_square("scale_small", 1e-120),
    scaled_square("scale_large", 1e120),
    scaled_square("underflow", 1e-320),
    Case("no_bound", "stress", "x² − 2 without a supplied L", SQRT2.f, SQRT2.df,
         SQRT2.interval, None, square_range, sqrt_two, SQRT2.source),
    scaled_square("loose_bound", 1.0, lambda u, v: 200.0),
    Case("even_multiple", "stress", "(x−1)², same-sign bracket", lambda x: (x-1)**2,
         lambda x: 2*(x-1), (0.0, 2.0), lambda u, v: 2.0,
         lambda u, v: (2*(u-1), 2*(v-1)), lambda: (mp.mpf(1),), "Exact 1",
         x0=0.75, valid_bracket=False),
    Case("no_root", "stress", "x² + 1, same-sign bracket", lambda x: x*x+1,
         lambda x: 2*x, (-1.0, 1.0), scale_bound, square_range,
         lambda: (), "Analytically no real root", valid_bracket=False),
    Case("cycle_start", "stress", "x³ − 2x + 2, Newton starts at zero",
         PRIMARY[3].f, PRIMARY[3].df, PRIMARY[3].interval, PRIMARY[3].lipschitz,
         PRIMARY[3].derivative_range, cubic_reference, "mpmath secant, 100 digits", x0=0.0),
)

CERTIFIED = (
    ("sqrt2", (1, 0, -2), 1, 2),
    ("odd_multiple", (1, 0, 0, 0), -1, 2),
    ("fifth", (1, 0, 0, 0, -1, -1), 1, 2),
    ("linear", (3, -1), 0, 1),
    ("newton_cycle", (1, 0, -2, 2), -3, 0),
)
