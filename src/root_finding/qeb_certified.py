"""Exact-rational QEB for polynomials with rational coefficients.

All sign evaluations, bracket endpoints and stopping tests use Fraction.
Irrational envelope boundaries are enclosed by rational inequalities.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from .qeb import _envelope_hull

Pair = tuple[Fraction, Fraction]


@dataclass(frozen=True)
class CertifiedStep:
    iteration: int
    interval: Pair
    half_interval: Pair | None
    reason: str


@dataclass(frozen=True)
class CertifiedResult:
    root: Fraction
    interval: Pair
    error_bound: Fraction
    converged: bool
    reason: str
    history: tuple[CertifiedStep, ...]

    @property
    def iterations(self) -> int:
        return self.history[-1].iteration


def _rational(value: int | Fraction) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise ValueError("Certified polynomial input must be an integer or a Fraction.")
    return Fraction(value)


def _horner(coefficients: tuple[Fraction, ...], x: Fraction) -> Fraction:
    value = Fraction(0)
    for coefficient in coefficients:
        value = value * x + coefficient
    return value


def _differentiate(coefficients: tuple[Fraction, ...]) -> tuple[Fraction, ...]:
    return tuple(c * (len(coefficients) - i - 1) for i, c in enumerate(coefficients[:-1]))


def _enclosure(
    c: Fraction, fc: Fraction, df: Fraction, bound: Fraction, half: Pair, denominator: int
) -> Pair | None:
    proposed = _envelope_hull(fc, df, bound, c, half)
    if proposed is None or proposed[0] == proposed[1]:
        return proposed
    left, right = proposed
    u, v = half
    # Round outwards on an exact grid to bound denominator growth.
    return (
        max(u, Fraction((left * denominator).__floor__(), denominator)),
        min(v, Fraction((right * denominator).__ceil__(), denominator)),
    )


def qeb_polynomial(
    coefficients: Sequence[int | Fraction],
    a: int | Fraction,
    b: int | Fraction,
    *,
    atol: int | Fraction = Fraction(1, 10**12),
    max_iter: int = 100,
    grid_bits: int = 160,
) -> CertifiedResult:
    """Certify a root of a polynomial, with coefficients in descending order.

    A nonconverged result at the iteration cap still carries an exact enclosure.
    Supply rational inputs explicitly. grid_bits sets the endpoint grid precision.
    """
    coeff = tuple(_rational(value) for value in coefficients)
    left, right, tolerance = _rational(a), _rational(b), _rational(atol)
    if not coeff or left >= right or tolerance <= 0:
        raise ValueError("Supply coefficients, a < b, and a positive tolerance.")
    for name, value in (("max_iter", max_iter), ("grid_bits", grid_bits)):
        if type(value) is not int or value < 1:
            raise ValueError(f"{name} must be a positive integer.")
    derivative = _differentiate(coeff)
    curvature = tuple(abs(value) for value in _differentiate(derivative))
    denominator = 1 << grid_bits
    f_left, f_right = _horner(coeff, left), _horner(coeff, right)
    history = [CertifiedStep(0, (left, right), None, "initial")]

    def finish(a_end: Fraction, b_end: Fraction, done: bool, reason: str) -> CertifiedResult:
        return CertifiedResult(
            (a_end + b_end) / 2, (a_end, b_end), (b_end - a_end) / 2,
            done, reason, tuple(history),
        )

    if not f_left or not f_right:
        exact = left if not f_left else right
        history[-1] = CertifiedStep(0, (exact, exact), None, "exact_rational_root")
        return finish(exact, exact, True, "exact_rational_root")
    if (f_left < 0) == (f_right < 0):
        raise ValueError("Polynomial endpoint values must have opposite signs.")

    for k in range(1, max_iter + 1):
        if right - left <= 2 * tolerance:
            return finish(left, right, True, "width_tolerance")
        midpoint = (left + right) / 2
        f_mid = _horner(coeff, midpoint)
        if not f_mid:
            history.append(CertifiedStep(k, (midpoint, midpoint), None, "exact_rational_root"))
            return finish(midpoint, midpoint, True, "exact_rational_root")
        if (f_left < 0) == (f_mid < 0):
            u, v, fu, fv = midpoint, right, f_mid, f_right
        else:
            u, v, fu, fv = left, midpoint, f_left, f_mid
        half = (u, v)

        bound = _horner(curvature, max(abs(u), abs(v)))
        proposed = _enclosure(midpoint, f_mid, _horner(derivative, midpoint), bound, half, denominator)
        reason = "bisection"
        if proposed is not None and proposed != half:
            p, q = proposed
            fp, fq = (fu if p == u else _horner(coeff, p)), (fv if q == v else _horner(coeff, q))
            if not fp or not fq:
                exact = p if not fp else q
                history.append(CertifiedStep(k, (exact, exact), half, "exact_rational_root"))
                return finish(exact, exact, True, "exact_rational_root")
            if p < q and (fp < 0) != (fq < 0):
                u, v, fu, fv, reason = p, q, fp, fq, "quadratic_hull"
        left, right, f_left, f_right = u, v, fu, fv
        history.append(CertifiedStep(k, (left, right), half, reason))

    done = right - left <= 2 * tolerance
    return finish(left, right, done, "width_tolerance" if done else "max_iterations")
