"""Proof-oriented analysis of expressions built by the restricted parser."""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

import sympy as sp

from ._bounds import BoundUnavailable, evaluate_interval, upper_float
from ._expression import ParsedExpression

RationalInterval = tuple[Fraction, Fraction]


class Status(StrEnum):
    """A result can be proved, disproved, or unresolved by this procedure."""

    PROVED = "proved"
    DISPROVED = "disproved"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Proof:
    status: Status
    basis: str


@dataclass(frozen=True)
class Endpoint:
    x: Fraction
    enclosure: RationalInterval | None

    @property
    def sign(self) -> int | None:
        if self.enclosure is None:
            return None
        lo, hi = self.enclosure
        if lo == hi == 0:
            return 0
        if lo > 0:
            return 1
        if hi < 0:
            return -1
        return None

    @property
    def approximate(self) -> float | None:
        if self.enclosure is None:
            return None
        try:
            return float(sum(self.enclosure) / 2)
        except OverflowError:
            return None


@dataclass(frozen=True)
class LipschitzBound:
    status: Status
    interval: RationalInterval
    basis: str
    exact_upper: Fraction | None = None
    value: float | None = None


@dataclass(frozen=True)
class Analysis:
    interval: RationalInterval
    domain_conditions: tuple[str, ...]
    domain: Proof
    continuity: Proof
    differentiability: Proof
    endpoints: tuple[Endpoint, Endpoint]
    opposite_signs: Proof
    monotonicity: Proof
    unique_root: Proof
    lipschitz: LipschitzBound
    derivative_range: RationalInterval | None
    derivatives: tuple[sp.Expr, sp.Expr] | None = None


def _try_interval(expr: sp.Expr, variable: sp.Symbol, domain: RationalInterval):
    try:
        return evaluate_interval(expr, variable, domain)
    except BoundUnavailable:
        return None


def _degree(expr: sp.Expr, variable: sp.Symbol) -> int:
    """Structural degree cap before asking SymPy to normalize a polynomial."""
    if expr == variable:
        return 1
    if expr.is_Rational:
        return 0
    if expr.func in (sp.Add, sp.Mul):
        degrees = [_degree(arg, variable) for arg in expr.args]
        return max(degrees) if expr.func == sp.Add else sum(degrees)
    if expr.func == sp.Pow and expr.exp.is_Integer and 0 <= expr.exp <= 32:
        return _degree(expr.base, variable) * int(expr.exp)
    return 33


def rational_polynomial(expr: sp.Expr, variable: sp.Symbol) -> sp.Poly | None:
    if _degree(expr, variable) > 32:
        return None
    return sp.Poly(expr, variable, domain=sp.QQ)


def _sym(value: Fraction) -> sp.Rational:
    return sp.Rational(value.numerator, value.denominator)


def _root_count(poly: sp.Poly | None, interval: RationalInterval) -> int | None:
    if poly is None or poly.is_zero:
        return None
    if poly.degree() < 1:
        return 0
    return int(poly.sqf_part().count_roots(*map(_sym, interval)))


def _satisfies(kind: str, bounds: RationalInterval | None) -> bool:
    if bounds is None:
        return False
    lo, hi = bounds
    return lo > 0 if kind == "positive" else lo > 0 or hi < 0


def _violates(kind: str, bounds: RationalInterval | None) -> bool:
    if bounds is None:
        return False
    lo, hi = bounds
    return hi <= 0 if kind == "positive" else lo == hi == 0


def _domain_on(parsed: ParsedExpression, interval: RationalInterval) -> Proof:
    x = parsed.variable
    a, b = interval
    # A small exact partition can prove a sign hidden by interval dependency.
    cuts = tuple(a + i * (b - a) / 8 for i in range(9))
    unresolved = []
    for constraint in parsed.constraints:
        expr, kind = constraint.expression, constraint.kind
        box = _try_interval(expr, x, interval)
        if _satisfies(kind, box):
            continue
        description = f"{expr} {'> 0' if kind == 'positive' else '!= 0'}"
        samples = [_try_interval(expr, x, (t, t)) for t in cuts]
        if any(_violates(kind, value) for value in samples):
            return Proof(Status.DISPROVED, f"The condition {description} fails at a sampled rational witness.")
        count = _root_count(rational_polynomial(expr, x), interval)
        if count:
            return Proof(Status.DISPROVED, f"Exact polynomial root counting finds a zero of {expr} in the interval.")
        if count == 0 and _satisfies(kind, samples[0]):
            continue
        # If the earlier restrictions hold everywhere, this operand is continuous.
        if kind == "nonzero" and not unresolved and all(value is not None for value in (samples[0], samples[-1])):
            left, right = samples[0], samples[-1]
            if (left[1] < 0 < right[0]) or (right[1] < 0 < left[0]):
                return Proof(Status.DISPROVED, f"The continuous denominator {expr} changes sign and vanishes inside.")
        if not all(_satisfies(kind, _try_interval(expr, x, segment))
                   for segment in zip(cuts, cuts[1:])):
            unresolved.append(description)
    if unresolved:
        return Proof(Status.UNKNOWN, "Unproved throughout the interval: " + ", ".join(unresolved))
    return Proof(Status.PROVED, "Every original denominator and logarithm restriction holds on the interval.")


def evaluate_point(parsed: ParsedExpression, x: Fraction) -> Endpoint:
    point = (x, x)
    if not all(_satisfies(c.kind, _try_interval(c.expression, parsed.variable, point))
               for c in parsed.constraints):
        return Endpoint(x, None)
    return Endpoint(x, _try_interval(parsed.expression, parsed.variable, point))


def _abs_replacements(expr: sp.Expr, variable: sp.Symbol, interval: RationalInterval, *, weak: bool):
    replacements = {}
    for term in expr.atoms(sp.Abs):
        arg = term.args[0]
        bounds = _try_interval(arg, variable, interval)
        if bounds is None:
            continue
        lo, hi = bounds
        if lo > 0 or (weak and lo == 0):
            replacements[term] = arg
        elif hi < 0 or (weak and hi == 0):
            replacements[term] = -arg
    return replacements


def _have_cusp(expr: sp.Expr, variable: sp.Symbol, interval: RationalInterval) -> bool:
    """Prove a simple absolute-value cusp with a smooth nonzero coefficient."""
    atoms = expr.atoms(sp.Abs)
    if len(atoms) != 1:
        return False
    term = next(iter(atoms))
    coefficient = expr.coeff(term)
    if coefficient == 0 or coefficient.has(sp.Abs) or (expr - coefficient * term).has(sp.Abs):
        return False
    arg = term.args[0]
    poly = rational_polynomial(arg, variable)
    a, b = interval
    points = [a, (a+b)/2, b]
    if poly is not None and poly.degree() == 1:
        p, q = poly.all_coeffs()
        root = Fraction(-q/p)
        if a <= root <= b:
            points.append(root)
    for point in points:
        domain = (point, point)
        if _try_interval(arg, variable, domain) != (0, 0):
            continue
        slope = _try_interval(sp.diff(arg, variable), variable, domain)
        multiplier = _try_interval(coefficient, variable, domain)
        if _satisfies("nonzero", slope) and _satisfies("nonzero", multiplier):
            return True
    return False


def lipschitz_on(second: sp.Expr, variable: sp.Symbol, interval: RationalInterval) -> LipschitzBound:
    """Bound the conditional C^2 expression's curvature on the given interval."""
    try:
        lo, hi = evaluate_interval(second, variable, interval)
        exact = max(abs(lo), abs(hi))
        upper = upper_float(exact)
    except BoundUnavailable as error:
        return LipschitzBound(Status.UNKNOWN, interval, f"A rigorous curvature bound was unavailable: {error}")
    except OverflowError:
        return LipschitzBound(Status.UNKNOWN, interval, "The curvature bound exceeds binary64 range.")
    return LipschitzBound(
        Status.PROVED, interval,
        "C^2 on this interval. An exact rational enclosure of f'' gives max(|lower|, |upper|); its float is rounded upwards.",
        exact, upper,
    )


def _monotonicity(expr: sp.Expr, variable: sp.Symbol, interval: RationalInterval):
    """Return the proof, strictness, and an enclosure of the derivative."""
    if expr.has(sp.Abs):
        return Proof(Status.UNKNOWN, "An absolute-value branch could not be resolved."), False, None
    derivative = sp.diff(expr, variable)
    bounds = _try_interval(derivative, variable, interval)
    if bounds is not None:
        lo, hi = bounds
        if lo == hi == 0:
            return Proof(Status.PROVED, "Constant on the interval."), False, bounds
        direction = "increasing" if lo >= 0 else "decreasing" if hi <= 0 else None
        if direction is not None:
            polynomial = rational_polynomial(derivative, variable)
            strict = lo > 0 or hi < 0 or (polynomial is not None and not polynomial.is_zero)
            description = f"Strictly {direction}" if strict else (
                "Nondecreasing" if lo >= 0 else "Nonincreasing"
            )
            return Proof(Status.PROVED, f"{description} by the derivative enclosure."), strict, bounds
    a, b = interval
    sampled = [_try_interval(derivative, variable, (p, p)) for p in (a, (a+b)/2, b)]
    if any(value is not None and value[0] > 0 for value in sampled) and any(
        value is not None and value[1] < 0 for value in sampled
    ):
        return Proof(Status.DISPROVED, "The derivative has both positive and negative witnesses."), False, bounds
    return Proof(Status.UNKNOWN, "The derivative enclosure does not establish one sign."), False, bounds


def analyze_parsed(parsed: ParsedExpression, interval: RationalInterval) -> Analysis:
    x, expression = parsed.variable, parsed.expression
    domain = _domain_on(parsed, interval)
    conditions = tuple(
        f"{c.expression} {'> 0' if c.kind == 'positive' else '!= 0'}"
        for c in parsed.constraints
    ) or ("all real inputs",)
    endpoints = tuple(evaluate_point(parsed, p) for p in interval)
    signs = tuple(point.sign for point in endpoints)
    opposite = (
        Proof(Status.UNKNOWN, "At least one endpoint sign is unresolved.")
        if None in signs else
        Proof(Status.PROVED, "The endpoint values have certified opposite signs.")
        if signs[0] * signs[1] < 0 else
        Proof(Status.DISPROVED, "The endpoint values are not strictly opposite.")
    )

    if domain.status != Status.PROVED:
        dependent = Proof(domain.status, "The function must be defined throughout the interval.")
        unknown = Proof(Status.UNKNOWN, "Continuity on the entire interval is required for this proof.")
        unavailable = LipschitzBound(Status.UNKNOWN, interval, dependent.basis)
        return Analysis(interval, conditions, domain, dependent, dependent, endpoints, opposite,
                        unknown, unknown, unavailable, None)

    continuous = Proof(Status.PROVED, "Continuous elementary operations with all domain restrictions proved.")
    smooth = expression.xreplace(_abs_replacements(expression, x, interval, weak=False))
    derivatives = None
    if not smooth.has(sp.Abs):
        derivatives = (sp.diff(smooth, x), sp.diff(smooth, x, 2))
        differentiable = Proof(Status.PROVED, "The expression is C^2 near every point of the interval.")
        bound = lipschitz_on(derivatives[1], x, interval)
    elif _have_cusp(smooth, x, interval):
        differentiable = Proof(Status.DISPROVED, "A verified absolute-value cusp has unequal ambient one-sided derivatives.")
        bound = LipschitzBound(Status.UNKNOWN, interval, "A C^1 neighborhood could not be established at the cusp.")
    else:
        differentiable = Proof(Status.UNKNOWN, "Some absolute-value branches meet zero.")
        bound = LipschitzBound(Status.UNKNOWN, interval, "A C^2 expression on the entire interval is unresolved.")

    restricted = expression.xreplace(_abs_replacements(expression, x, interval, weak=True))
    monotonic, strict, _ = _monotonicity(restricted, x, interval)
    slope = _try_interval(derivatives[0], x, interval) if derivatives is not None else None
    count = _root_count(rational_polynomial(restricted, x), interval)
    if count is not None:
        unique = Proof(Status.PROVED if count == 1 else Status.DISPROVED,
                       f"Exact polynomial root counting finds {count} distinct roots.")
    elif restricted == 0:
        unique = Proof(Status.DISPROVED, "Every point in the interval is a root.")
    elif strict and None not in signs:
        exists = opposite.status == Status.PROVED or 0 in signs
        unique = Proof(Status.PROVED if exists else Status.DISPROVED,
                       "Strict monotonicity together with the certified endpoint signs.")
    else:
        unique = Proof(Status.UNKNOWN, "The analysis did not establish a unique root.")

    return Analysis(interval, conditions, domain, continuous, differentiable, endpoints, opposite,
                    monotonic, unique, bound, slope, derivatives)
