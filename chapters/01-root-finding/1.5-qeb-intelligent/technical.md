# Expression Parsing, Mathematical Proofs, and Bounds

[Section 1.5](README.md)

## Input grammar and domain ledger

The parser walks an explicitly allowed arithmetic abstract syntax tree. It
builds SymPy nodes with constructors, then uses SymPy to differentiate those
nodes. Its numerical evaluator uses a closed table of mathematical
operations. Input text is never passed to a Python evaluator, SymPy
`parse_expr`, or dynamic code generation. The grammar has a syntax,
symbolic-tree, integer-size and interval arithmetic budget. SymPy documents
its own parser's use of Python evaluation. [SymPy parser documentation](https://docs.sympy.org/latest/modules/parsing.html)

One ASCII identifier is inferred as the variable, with `x` used for
constant formulas. The arithmetic operators are `+`, `-`, `*`, `/`, `**`,
unary signs and parentheses. Powers require a signed integer literal in
the implementation's bounded range. The allowed functions are `sin`,
`cos`, `exp`, `log` and `abs`. Literals entered as decimals or scientific
notation are treated as exact rational constants on the analysis side.
Explicit named constants, multiple variables, noninteger powers, square
roots written as functions, tangent, conditionals and user-defined
callables are outside this input grammar.

Before simplification can remove restrictions, the parser records that
denominators and bases of negative powers must be nonzero, and arguments
to logarithms must be positive. For example, the canonical expression
of `x/x` is `1` and its original domain still excludes zero. These
symbolic conditions describe the real domain of supported operations.
No solver runs until the conditions are proved throughout the
analyzed interval.

A condition can be proved with a full interval enclosure, a finite
cover of exact rational subintervals, or exact root counting for a
rational polynomial with a known sign between its roots. A rational
point enclosure can disprove a universal condition by furnishing a
counterexample. Finite point evaluations alone never prove a uniform
upper bound. If a valid conclusion is unavailable the status is
`unknown`. An endpoint sign is proved only if its enclosure lies strictly
on one side of zero, or equals the singleton zero.

## Automatic Lipschitz upper bounds

For an elementary composition that is twice continuously differentiable
on a neighborhood of the interval, suppose interval evaluation gives
$f''(I)\subseteq[\ell,u]$. The mean value theorem yields

$$
|f'(x)-f'(y)|\le \max\{|\ell|,|u|\}|x-y|,\qquad x,y\in I.
$$

The reported bound is $L=\max(|\ell|,|u|)$. The exact upper bound is kept
as a rational number in the result. A conversion to a finite binary64
bound rounds upward. In QEB mode the procedure can tighten the bound on
each retained half. The previously proved whole-interval bound remains
valid on all its subintervals and is available if the local evaluator is
inconclusive.

The evaluator builds enclosures with exact rational arithmetic. For
multiplication it uses the minimum and maximum of the four endpoint
products. The integer power rule accounts for parity and a possible
zero inside the base interval. A reciprocal requires a denominator
enclosure separated from zero.

For elementary transcendental values, endpoint enclosures use the
following analytic bounds. A rational grid with 96 fractional bits is
used for outward rounding of elementary approximations and selected
range-reduction operations.

- **Exponential.** Halve a nonnegative argument until $z$ lies in
  $[0,1]$. The series through order 26 is a lower bound for $e^z$.
  The first omitted term $z^{27}/27!$ divided by $1-z/28$ bounds
  the tail. Squaring reverses argument halving. Negative arguments
  use the reciprocal, and exponential monotonicity bounds the range.
- **Sine and cosine.** For reduced arguments in $[0,1]$, alternating Taylor
  partial sums enclose the values. Double-angle formulas and exact
  rational interval operations undo argument halving. Over $[-1,1]$,
  sine is increasing and cosine is even and decreasing with $|x|$.
  On other short intervals the center enclosure is expanded by the
  radius using the derivative bound 1, then intersected with $[-1,1]$.
  Very wide or large-argument intervals may use the global range.
- **Logarithm.** A positive argument is written as $x=2^k y$ with
  $1\le y<2$. Set $z=(y-1)/(y+1)$. The identity
  $\log y=2\sum_{j\ge0}z^{2j+1}/(2j+1)$ gives a positive series with
  $0\le z\le1/3$. The remainder after 32 terms is at most
  $2z^{65}/(65(1-z^2))$. Add the signed enclosure of $k\log 2$.
  Monotonicity gives the log range on a positive interval.

These rules automatically obtain $L=2$ for $x^2-2$ on $[1,2]$,
$L=1$ for $\cos x-x$ on $[0,1]$, and $L=1$ for
$\log x-1$ on $[1,4]$. The exponential case uses an outward
upper bound on $e$. Repeated occurrences of a variable can make
interval bounds conservative. The evaluator may exhaust a size budget
or be unable to separate a denominator from zero. Those events result
in an unresolved proof, never in a guessed derivative bound.

## Properties and method selection

Continuity follows from the original domain restrictions and the
continuity of the allowed operations. Smoothness is proved when
absolute-value branches stay separated from zero. A provable cusp
disproves **ambient** differentiability, including at a bracket endpoint.
The monotonicity analysis can use a branch known to coincide on the closed
interval, even if the ambient extension is nonsmooth at an endpoint.
For example, $|x|-1=x-1$ on $[0,2]$. Its first formal derivative can
be displayed with the domain caveat. A distributional derivative is not
displayed as a classical second derivative.

A derivative enclosure bounded away from zero proves strict
monotonicity. A nonzero polynomial derivative of one weak sign can
also prove strict monotonicity since its zeros are isolated.
The exact count of distinct roots of a rational polynomial provides a
second way to certify uniqueness. A same-sign bracket can still contain
roots, and the bracketing solver requires either a strict sign change or
a proved endpoint zero. [SymPy polynomial root counting](https://docs.sympy.org/latest/modules/polys/reference.html#sympy.polys.polytools.count_roots)

For `auto`, let $m$ be a proved lower bound for $|f'|$ and
$r=(b-a)/2$. Auto prefers QEB if $m> Lr/2$. The average slope
from the midpoint to another point in the interval differs from the
midpoint derivative by at most $Lr/2$. The strict inequality is a
conservative selection rule indicating that this slope information
can be useful. It is not a timing guarantee. The `qeb` mode bypasses
that selection rule and still requires safe analysis and the verified
bound. All policies keep continuity and endpoint sign checks.

## Meaning of certification and measured costs

A proof of the derivative bound is a mathematical statement about the
parsed function. Ordinary QEB, bisection, and Newton evaluate that
function in binary64, where cancellation, underflow, overflow and
rounded zeros can occur. A binary64 evaluation at an original endpoint
must agree with its proved sign, or the run stops. At termination, an
interval evaluation checks any computed zero and any final bracket used
for a position bound. If the check cannot establish the zero or bracket,
the solver marks the result unverified and withholds the error bound.
Earlier bracket history still comes from float evaluations. Newton's
step-and-residual stop supplies a point without a position bound.
Very narrow intervals can also be unrepresentable in binary64.

The separate `certified` mode calls the original rational-polynomial
implementation. It returns rational endpoints and an exact geometric
error bound for a root in its retained interval. Polynomial coefficients
are exact rational numbers and the same input domain gate still applies.
The analysis may itself prove an endpoint is exactly zero and stop there
in ordinary modes. That is explicitly marked `exact_endpoint` and
distinguished from a floating-point zero.

Use exact decimal strings or fractions when a certified calculation
must preserve the intended decimal endpoints and tolerance. A Python
float is interpreted as its exact binary value. Before rounding, the
solver checks continuity on the requested interval. If float iteration
is possible, a proved exact endpoint root is kept. Otherwise the solver
uses the inward-rounded interval and checks its endpoints for iteration.

`analysis_ns` covers parsing and proof analysis. Solver counts and time
are measured separately. Solver time includes local bound requests and
any final point or bracket verification. Calls to the interval verifier
are outside the float function and derivative counts. Diagnostic residual and
plot-only calls are outside the solver counts. Rational mode observes
the existing core's Horner calls with a thread-local profiling hook.
The callback counts are unavailable if a profiler is already active.
The rational timing can include this instrumentation and is unsuitable
for direct absolute-speed comparisons with binary64 mode. Plot timing
uses the actual run and naturally varies across reproductions.

[Analysis source](../../../src/root_finding/intelligent/_analysis.py) ·
[Interval source](../../../src/root_finding/intelligent/_bounds.py) ·
[Public solver API](../../../src/root_finding/intelligent/__init__.py)
