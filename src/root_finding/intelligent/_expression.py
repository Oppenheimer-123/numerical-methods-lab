"""Whitelist arithmetic syntax and build real SymPy expressions without evaluation."""

import ast
import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Literal

import sympy as sp


_MAX_SOURCE_LENGTH = 512
_MAX_NODES = 100
_MAX_DEPTH = 20
_MAX_POWER = 32
_MAX_ARITHMETIC_SIZE = 96
_MAX_LITERAL_DIGITS = 32
_MAX_DECIMAL_SCALE = 80
_MAX_RATIONAL_BITS = 4096
_MAX_SYMBOLIC_NODES = 2800
_DECIMAL = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")
_INTEGER = re.compile(r"[0-9]+")
_FUNCTIONS = {"sin": sp.sin, "cos": sp.cos, "exp": sp.exp, "log": sp.log, "abs": sp.Abs}
_CONSTANT_NAMES = {"pi", "E", "e"}
_NUMERIC_FUNCTIONS = {
    sp.sin: math.sin,
    sp.cos: math.cos,
    sp.exp: math.exp,
    sp.log: math.log,
    sp.Abs: abs,
}


class ExpressionError(ValueError):
    """Invalid or unsupported input in the mathematical expression grammar."""


@dataclass(frozen=True)
class DomainConstraint:
    """Condition imposed by an operation in the user's original formula."""

    kind: Literal["nonzero", "positive"]
    expression: sp.Expr


@dataclass(frozen=True)
class ParsedExpression:
    """Canonical expression and the domain restrictions from its source syntax."""

    source: str
    variable: sp.Symbol
    expression: sp.Expr
    first_derivative: sp.Expr
    second_derivative: sp.Expr
    constraints: tuple[DomainConstraint, ...]


class _ExpressionBuilder:
    def __init__(self, source: str) -> None:
        self.source = source
        self.variable: sp.Symbol | None = None
        self.constraints: list[DomainConstraint] = []

    def _number(self, node: ast.Constant) -> sp.Rational:
        token = ast.get_source_segment(self.source, node)
        if type(node.value) not in (int, float) or token is None or not _DECIMAL.fullmatch(token):
            raise ExpressionError("Use decimal real-number literals.")
        try:
            decimal = Decimal(token)
        except InvalidOperation as error:
            raise ExpressionError("Invalid or too large numeric literal.") from error
        digits = decimal.as_tuple()
        if len(digits.digits) > _MAX_LITERAL_DIGITS or abs(digits.exponent) > _MAX_DECIMAL_SCALE:
            raise ExpressionError("Numeric literal exceeds the precision or scale limit.")
        numerator, denominator = decimal.as_integer_ratio()
        return sp.Rational(numerator, denominator)

    def _exponent(self, node: ast.expr) -> int:
        sign = 1
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            sign = -1 if isinstance(node.op, ast.USub) else 1
            node = node.operand
        if not isinstance(node, ast.Constant) or type(node.value) is not int:
            raise ExpressionError("The exponent must be a signed integer literal.")
        token = ast.get_source_segment(self.source, node)
        if token is None or not _INTEGER.fullmatch(token) or abs(node.value) > _MAX_POWER:
            raise ExpressionError(f"Use a decimal integer exponent between {-_MAX_POWER} and {_MAX_POWER}.")
        return sign * node.value

    def build(self, node: ast.expr, depth: int = 0) -> tuple[sp.Expr, int]:
        if depth > _MAX_DEPTH:
            raise ExpressionError("The expression is nested too deeply.")
        if isinstance(node, ast.Constant):
            return self._number(node), 1
        if isinstance(node, ast.Name):
            if not _IDENTIFIER.fullmatch(node.id) or node.id in _FUNCTIONS:
                raise ExpressionError("Use one ASCII variable and call functions with parentheses.")
            if node.id in _CONSTANT_NAMES:
                raise ExpressionError("Use exp(1) or a decimal literal for mathematical constants.")
            if self.variable is None:
                self.variable = sp.Symbol(node.id, real=True)
            elif self.variable.name != node.id:
                raise ExpressionError("The expression contains more than one variable.")
            return self.variable, 1
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            argument, size = self.build(node.operand, depth + 1)
            return (-argument if isinstance(node.op, ast.USub) else argument), size
        if isinstance(node, ast.Call):
            if (
                not isinstance(node.func, ast.Name)
                or node.func.id not in _FUNCTIONS
                or len(node.args) != 1
                or node.keywords
            ):
                raise ExpressionError("Only sin, cos, exp, log and abs with one argument are allowed.")
            argument, size = self.build(node.args[0], depth + 1)
            if node.func.id == "log":
                self.constraints.append(DomainConstraint("positive", argument))
            function = _FUNCTIONS[node.func.id]
            if function is sp.Abs:
                return function(argument), size
            return function(argument, evaluate=False), size
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            return self._binary(node, depth)
        raise ExpressionError(f"Unsupported expression syntax: {type(node).__name__}.")

    def _binary(self, node: ast.BinOp, depth: int) -> tuple[sp.Expr, int]:
        left, left_size = self.build(node.left, depth + 1)
        op = node.op
        if isinstance(op, ast.Pow):
            exponent = self._exponent(node.right)
            if exponent < 0:
                self.constraints.append(DomainConstraint("nonzero", left))
            size = left_size * max(1, abs(exponent))
            args = (left, sp.Integer(exponent))
            operation = sp.Pow
        else:
            right, right_size = self.build(node.right, depth + 1)
            size = (max(left_size, right_size) if isinstance(op, (ast.Add, ast.Sub))
                    else left_size + right_size)
            if isinstance(op, ast.Div):
                self.constraints.append(DomainConstraint("nonzero", right))
                inverse = sp.Pow(right, -1, evaluate=right != 0)
                args = (left, inverse)
                operation = sp.Mul
            elif isinstance(op, ast.Mult):
                args = (left, right)
                operation = sp.Mul
            else:
                args = (left, -right if isinstance(op, ast.Sub) else right)
                operation = sp.Add
        if size > _MAX_ARITHMETIC_SIZE:
            raise ExpressionError("The expression exceeds the arithmetic size limit.")
        if operation is sp.Pow:
            base, exponent = args
            if isinstance(base, sp.Rational) and exponent:
                bits = _rational_bits(base)
                if bits * abs(exponent) > _MAX_RATIONAL_BITS:
                    raise ExpressionError("A numeric power exceeds the exact-integer size limit.")
            # A reciprocal of literal zero stays symbolic so its domain can be diagnosed.
            result = operation(*args, evaluate=not (base == 0 and exponent < 0))
        elif isinstance(op, ast.Div) and right == 0:
            result = operation(*args, evaluate=False)
        else:
            result = operation(*args)
        if isinstance(result, sp.Rational):
            if _rational_bits(result) > _MAX_RATIONAL_BITS:
                raise ExpressionError("A numeric operation exceeds the exact-integer size limit.")
        return result, size



def _rational_bits(value: sp.Rational) -> int:
    return max(int(value.p).bit_length(), int(value.q).bit_length())


def _check_representation(expression: sp.Expr) -> None:
    # Simplified coefficients and derivatives may be larger than their input tokens.
    for size, node in enumerate(sp.preorder_traversal(expression), 1):
        if size > _MAX_SYMBOLIC_NODES:
            raise ExpressionError("The symbolic expression exceeds the size limit.")
        if isinstance(node, sp.Rational) and _rational_bits(node) > _MAX_RATIONAL_BITS:
            raise ExpressionError("An exact coefficient exceeds the size limit.")


def parse_expression(source: str) -> ParsedExpression:
    """Build an expression from small, real, single-variable arithmetic syntax."""
    if not isinstance(source, str):
        raise ExpressionError("The expression must be a string.")
    source = source.strip()
    if not source or len(source) > _MAX_SOURCE_LENGTH or not source.isascii():
        raise ExpressionError("Supply a nonempty ASCII formula of at most 512 characters.")
    try:
        tree = ast.parse(source, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as error:
        raise ExpressionError("Invalid arithmetic expression.") from error
    if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
        raise ExpressionError("The expression contains too many operations.")

    builder = _ExpressionBuilder(source)
    expression, _ = builder.build(tree.body)
    variable = builder.variable if builder.variable is not None else sp.Symbol("x", real=True)
    for term in (expression, *(rule.expression for rule in builder.constraints)):
        _check_representation(term)
    first = sp.diff(expression, variable)
    _check_representation(first)
    second = sp.diff(first, variable)
    _check_representation(second)
    return ParsedExpression(source, variable, expression, first, second, tuple(dict.fromkeys(builder.constraints)))


def numeric_function(expression: sp.Expr, variable: sp.Symbol) -> Callable[[float], float]:
    """Convert supported symbolic nodes to real-number operations using a closed set of callbacks."""
    if expression == variable:
        return float
    if expression is sp.E:
        return lambda x: math.e
    if expression is sp.pi:
        return lambda x: math.pi
    if isinstance(expression, sp.Rational):
        try:
            scalar = float(expression)
        except OverflowError as error:
            raise ExpressionError("A constant exceeds the floating-point range.") from error
        if not math.isfinite(scalar):
            raise ExpressionError("A constant exceeds the floating-point range.")
        if scalar == 0 and expression != 0:
            raise ExpressionError("A nonzero constant rounds to zero in floating point.")
        return lambda x: scalar
    if expression.func in (sp.Add, sp.Mul):
        args = tuple(numeric_function(child, variable) for child in expression.args)
        combine = math.fsum if expression.func is sp.Add else math.prod
        return lambda x: combine(arg(x) for arg in args)
    if expression.func is sp.Pow and isinstance(expression.exp, sp.Integer):
        base = numeric_function(expression.base, variable)
        exponent = int(expression.exp)
        return lambda x: base(x) ** exponent
    if expression.func in _NUMERIC_FUNCTIONS:
        operation = _NUMERIC_FUNCTIONS[expression.func]
        argument = numeric_function(expression.args[0], variable)
        return lambda x: operation(argument(x))
    if expression.func is sp.sign:
        argument = numeric_function(expression.args[0], variable)

        def sign(x: float) -> float:
            value = argument(x)
            if not math.isfinite(value):
                raise ValueError("Cannot evaluate the sign of a nonfinite value.")
            return float((value > 0) - (value < 0))

        return sign
    raise ExpressionError(f"Cannot numerically evaluate the symbolic node {expression.func}.")
