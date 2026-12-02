import math

import pytest


sp = pytest.importorskip("sympy")

from root_finding.intelligent._expression import ExpressionError, numeric_function, parse_expression


@pytest.mark.parametrize(
    ("source", "first", "second"),
    [
        ("x**2 - 2", lambda x: 2 * x, lambda x: sp.Integer(2)),
        ("cos(x) - x", lambda x: -sp.sin(x) - 1, lambda x: -sp.cos(x)),
        ("exp(t) - 2", sp.exp, sp.exp),
        ("x**3 - 2*x + 2", lambda x: 3*x**2 - 2, lambda x: 6*x),
        ("log(x) - 1", lambda x: 1/x, lambda x: -1/x**2),
    ],
)
def test_derivatives(source, first, second):
    parsed = parse_expression(source)
    x = parsed.variable
    assert parsed.first_derivative == first(x)
    assert parsed.second_derivative == second(x)


def test_decimal_literals_are_exact_and_signed_exponent_works():
    parsed = parse_expression("0.100000000000000001 * t**-2 + 2.5e-3")
    x = parsed.variable
    assert x.name == "t" and x.is_real
    assert parsed.expression == sp.Rational(100000000000000001, 10**18)/x**2 + sp.Rational(1, 400)
    assert [(rule.kind, rule.expression) for rule in parsed.constraints] == [("nonzero", x)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("x/x", lambda x: [("nonzero", x)]),
        ("0/log(x)", lambda x: [("positive", x), ("nonzero", sp.log(x, evaluate=False))]),
        ("1/(x - x)", lambda x: [("nonzero", sp.Integer(0))]),
        ("log(x) - log(x)", lambda x: [("positive", x)]),
        ("(x**-2)**0", lambda x: [("nonzero", x)]),
    ],
)
def test_source_domain_is_retained_after_symbolic_cancellation(source, expected):
    parsed = parse_expression(source)
    assert [(rule.kind, rule.expression) for rule in parsed.constraints] == expected(parsed.variable)


def test_abs_remains_visible_and_first_derivative_can_be_evaluated():
    parsed = parse_expression("abs(x) - 1")
    x = parsed.variable
    assert parsed.expression.atoms(sp.Abs) == {sp.Abs(x)}
    assert numeric_function(parsed.expression, x)(-2) == 1
    df = numeric_function(parsed.first_derivative, x)
    assert df(-1) == -1 and df(1) == 1
    with pytest.raises(ExpressionError, match="symbolic node"):
        numeric_function(parsed.second_derivative, x)


def test_numeric_function_for_constant_and_mixed_expression():
    parsed = parse_expression("1.25")
    assert parsed.variable.name == "x"
    assert numeric_function(parsed.expression, parsed.variable)(9.0) == 1.25
    parsed = parse_expression("exp(t) - log(t) + cos(t) / (1+t**2)")
    result = numeric_function(parsed.expression, parsed.variable)(2.0)
    assert result == pytest.approx(math.exp(2) - math.log(2) + math.cos(2)/5)


@pytest.mark.parametrize(
    "invalid",
    [
        None, "", "x+y", "x[0]", "x.real", "tan(x)", "sin(x, x)", "log(x, base=2)",
        "[x]", "(x, x)", "x == 0", "x % 2", "x ^ 2", "x ** x", "x ** 1.5",
        "x ** 33", "x // 2", "0xff", "1_000", "True", "1j", "1e900", "1e-900",
        "λ + 1", "((x**16)**16) + 1", "x" + " " * 520 + "+ 2",
        "pi", "E", "e", "1e" + "9" * 48, "(1e80*x)**32",
    ],
)
def test_rejects_non_whitelisted_input_and_limits(invalid):
    with pytest.raises(ExpressionError):
        parse_expression(invalid)


def test_numeric_function_accepts_trusted_symbolic_constants():
    x = sp.Symbol("x", real=True)
    assert numeric_function(sp.pi + sp.E * x, x)(2) == pytest.approx(math.pi + 2 * math.e)


@pytest.mark.parametrize(
    ("source", "message"),
    [("(1e-80)**5", "rounds to zero"), ("(1e80)**5", "floating-point range")],
)
def test_nonrepresentable_coefficients_are_rejected_for_float_evaluation(source, message):
    parsed = parse_expression(source)
    with pytest.raises(ExpressionError, match=message):
        numeric_function(parsed.expression, parsed.variable)
