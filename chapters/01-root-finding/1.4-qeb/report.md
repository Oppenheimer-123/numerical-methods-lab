# QEB V1.0 Experimental Report

[Section 1.4](README.md) · [Frozen theory](theory.md) · [Literature review](references.md)

## Scope and protocol

This experiment has 22 cases (8 primary and 14 stress cases), seven
solvers, and 42 additional QEB runs for Lipschitz sensitivity. The full data
contain 196 method/case combinations, 3,196 trace rows and 2,940 timed runs.
The case selection is intentional and the primary-set summaries describe
only these cases. There is no inference to a population of functions.

- The comparison uses the same function and initial bracket for each case.
  Bracketing methods stop on a target midpoint error derived from the bracket
  (nominal width at most twice the absolute target). Newton uses a step and
  residual test. Brent uses SciPy's requested absolute tolerance and its
  required relative floor of four binary64 epsilons. A computed zero is
  recorded separately. [SciPy brentq reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html)
- Classical Newton starts at the initial midpoint except in the explicitly
  labelled stress trials. Safeguarded Newton starts at the endpoint with
  smaller absolute residual and accepts a Newton proposal in the middle half
  of the current bracket. Otherwise it bisects. Its worst-case bracket
  contraction in exact arithmetic is 3/4 per update. This design illustrates
  one reproducible safeguard. [Comparison source](baselines.py)
- Interval Newton intersects the current bracket with the Newton image
  using the supplied full-bracket derivative range. The average-slope
  method uses the symmetric secant-slope enclosure from the derivative at the
  center and the supplied Lipschitz bound on that bracket. It reproduces the
  supplied first width of 1/35. The earlier comparator's code was unavailable.
  Both verify numerical endpoint signs when proposing a narrower bracket and
  use bisection if the proposal is unavailable or rejected.
- The reference roots are analytic where available and otherwise independently
  computed with mpmath at 100 decimal digits. The empirical error is the
  distance to the nearest recorded reference root in the input interval.
  For multiple roots, the methods may legitimately select different roots.
  Reference checking counts observed inclusion. The polynomial implementation
  below provides a separate exact-arithmetic certificate.
- All methods have a budget of 100 iterations. For the common width stop,
  bisection checks after each contraction and returns the next midpoint.
  It does not need to call the function at that midpoint. The preserved
  Chapter 01 demonstration counts the reported midpoint as its 40th evaluation
  in the square-root case. The benchmark counts 39 bracket updates and
  41 total function calls including both endpoints.
- Timing uses one warm-up and 15 repeats per method/case on Windows, Python
  3.13.0. A deterministic shuffle (seed 20261201) orders the trial groups.
  Timings are solver-call elapsed wall time recorded with the common callback
  counters. Reference error, residual evaluation for the report, CSV writes and
  plotting are outside the timed calls. Reported medians and quartiles, and
  time spent inside the bound and range providers, are available per case.
  General-purpose timing is machine- and implementation-dependent.
  [Configuration](results/configuration.json) · [Timing repeats](results/timings.csv)

## Verify the first enclosure

For the common benchmark x²−2 on [1, 2], exact QEB takes the hull
[√2, 3−√10/2]. Its width is 0.004647607542715285 and the reduction relative
to the input width is 99.535239%. The other first widths are 0.5 for
bisection, 1/16 for classical interval Newton with derivative range [2, 4],
and 1/35 for the specified symmetric average slope. These figures are derived
in the theory notes and verified against the implementations in the tests.

![Analytical envelopes and first retained intervals](figures/01_enclosure.png)

In panel **a**, the plotted window shows the portion of the retained half
nearest the root. For this function the upper envelope coincides exactly with
the function. Panel **b** displays the first numerical intervals on their
common x-axis. [PDF](figures/01_enclosure.pdf) · [SVG](figures/01_enclosure.svg)

## Cost and performance

### Primary-case results

Target is independently measured position accuracy within the case's input
interval. Other columns give medians across eight cases. The elapsed column
is the median of the individual per-case timing medians.

| Method | Target reached | Iterations | Function | Derivative | Lipschitz | Range | Elapsed (µs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bisection | 8/8 | 39 | 41 | 0 | 0 | 0 | 104.0 |
| Classical Newton | 7/8 | 5 | 6 | 5 | 0 | 0 | 19.9 |
| Safeguarded Newton | 8/8 | 40.5 | 42.5 | 6 | 0 | 0 | 128.4 |
| SciPy Brent | 7/8 | 8 | 9 | 0 | 0 | 0 | 30.9 |
| Interval Newton | 8/8 | 5.5 | 16.5 | 0 | 0 | 5.5 | 82.1 |
| Average slope | 8/8 | 5.5 | 16.5 | 4.5 | 4.5 | 0 | 67.8 |
| QEB V1.0 | 8/8 | 4 | 14 | 4 | 4 | 0 | 294.3 |

### Square-root case

| Method | Iterations | Function | Derivative | Lipschitz | Range | Elapsed (µs) | Retained width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bisection | 39 | 41 | 0 | 0 | 0 | 106.9 | 1.819e-12 |
| Classical Newton | 5 | 6 | 5 | 0 | 0 | 17.6 | — |
| Safeguarded Newton | 41 | 43 | 6 | 0 | 0 | 128.5 | 1.157e-12 |
| SciPy Brent | 7 | 8 | 0 | 0 | 0 | 26.3 | — |
| Interval Newton | 4 | 14 | 0 | 0 | 4 | 65.9 | 4.441e-16 |
| Average slope | 3 | 11 | 3 | 3 | 0 | 32.6 | 4.441e-16 |
| QEB V1.0 | 4 | 11 | 4 | 4 | 0 | 296.6 | 2.220e-16 |

QEB's first retained interval had width 0.004647607542716 in binary64. It
reached the common width stop in four rounds, with 11 calls to the function.
Five of those were additional candidate endpoint checks. It also required
four derivatives and four Lipschitz bounds. Brent used eight function calls,
and the average-slope baseline used the same number of function calls as QEB
with three derivatives, three bounds and a smaller local runtime. Interval
Newton used 14 function calls and four derivative-range requests.

The eight-case study shows the trade-offs:

- QEB used fewer function calls than bisection in six primary cases. There
  was a tie when the derivative Lipschitz bound was unavailable, and the odd
  multiple root x³ required 70 function calls versus 43 for bisection and
  43 for interval Newton.
- For x³−2x+2, QEB used 18 function calls against 17 for interval Newton and
  11 for Brent, with the default midpoint initialization. In the separate
  Newton start-at-zero trial classical Newton cycled.
- Brent reached the known root position target in seven primary cases;
  with the selected 100-iteration budget, x³ reached the cap. Classical
  Newton stopped by its step and residual criteria on x³, with actual error
  about 1.79e−12 against the 1e−12 target. The other primary methods reached
  the measured target in all eight cases.
- In the exp(x)−2 case the median elapsed QEB time was 664.6 µs, and
  the derivative-Lipschitz provider alone took a median of 359.1 µs
  per solve in this run. This provider uses a rational Taylor upper bound
  on exp(v), with a geometric remainder. Cheap closed-form bounds such as
  L=1 have much smaller provider costs. Exact-rational model calculations
  and endpoint validation also contribute to runtime.
- A weighted call cost can give a different ordering. With weights
  1 for each function, derivative, and bound/range request, the eight-case
  median is 22 for QEB, 41 for bisection and 22 for interval Newton.
  Raising the bound/range weight to 10 gives medians 57.5, 41 and 71.5.
  These are illustrative weights. The operation counts and raw timing allow
  other choices.

![Width and actual error for the square-root case](figures/02_convergence.png)

The dotted lines mark the width or error target for each axis. The width panel
contains only methods that expose a retained bracket; the right panel uses
reported estimates or, for Brent, actual function-callback points in call
order. Log plots omit zero values. [PDF](figures/02_convergence.pdf) ·
[SVG](figures/02_convergence.svg)

![Operation counts and test-case outcomes](figures/03_costs.png)

Asterisks indicate that the independent position target was missed. Columns
from left to right are bisection, Newton, safeguarded Newton, Brent,
interval Newton, average slope, and QEB. [PDF](figures/03_costs.pdf) ·
[SVG](figures/03_costs.svg)

## Lipschitz sensitivity and local behavior

The sweep multiplies each valid bound by 1, 2, 5, 10, 50 or 100. The
non-Lipschitz case is run as a fallback case in the main comparison.
For a fixed half and center, increasing the bound expands the feasible
set. Across full runs, the centers and signs can change, and total calls
are not necessarily monotonic. On the square-root case the first width
rose from 0.00465 to 0.46280 as the multiplier increased from 1 to 100,
approaching bisection's width of 0.5. The run changed from 4 to 8 outer
iterations and from 11 to 22 function calls.

![Effects of conservative Lipschitz bounds](figures/04_lipschitz.png)

The dotted line denotes a width ratio of 1/2. [PDF](figures/04_lipschitz.pdf) ·
[SVG](figures/04_lipschitz.svg)

The order analysis uses three strictly decreasing positive widths
and two consecutive accepted accelerations. It excludes widths within
128 endpoint ulps. For x²−2 the last reported order was about 1.9995 with
a width ratio w_next/w² near 0.1768. For exp(x)−2 the last reported order
was about 1.9963. The ratios for x³ increase substantially as the bracket
shrinks, consistent with the failure of the simple-root hypothesis.
The finite traces support the mathematical width estimate under its stated
conditions and supply only limited evidence about asymptotic order.

![Empirical order and quadratic width ratio](figures/05_width_order.png)

The display selects two simple roots and one multiple root. All usable
width triples are in the source data. The dotted line marks order two.
[PDF](figures/05_width_order.pdf) · [SVG](figures/05_width_order.svg) ·
[Order data](results/width_order.csv)

## What the returned interval guarantees

The exact-arithmetic audit found the enclosure and contraction proofs sound
under continuity, correctly evaluated signs, and a valid derivative Lipschitz
bound on the retained half. The bound only needs to hold on that half.
Local quadratic width requires a simple root, bounded valid Lipschitz
estimates and sustained acceleration. A sharp first contraction can coexist
with modest overall runtime.

**Mode A, binary64 inputs and function evaluations.** The implementation uses
exact signs for the quadratic model's rational coefficients and outward
conversion of its model-hull endpoints. The original black-box function and
derivative evaluations remain ordinary floating-point values. A model can
therefore contain the wrong information even when it is solved exactly.
Across 64 QEB configurations the final data show no lost recorded reference
root in a checked retained half, no nesting violation, and one exact-halving
exception within the midpoint roundoff allowance. Counts of such checks are
in [the trace](results/history.csv). Neither short observed brackets nor these
finite tests certify a general callback.

One rejected trial is particularly instructive. For x³−2x+2 at multiplier
10, an outward-rounded *model* interval
[-1.7692923542386314, -1.7692923542386312] missed the reference root on the
left. Exact rational reevaluation shows both trial endpoints have positive
polynomial values, even though the ordinary evaluation at the left
endpoint returned zero. The verified operating rule preserves the previously
signed half [-1.7692923542459031, -1.7692923541731527] and records the trial.
It reports the computed zero as a candidate point, with no position bound.
The preserved half still contains the reference root. On the tiny-scale
underflow trial a computed zero also stopped the solver while the retained
width was much larger than the width target. The adjacent-float case
reported stagnation. An even multiplicity and the no-real-root example
showed same-sign bracket rejection. These outcomes are kept in the data.

**Mode B, rational polynomials.** The separate implementation takes exact
rational coefficients and endpoints. It uses exact Horner signs, an analytic
bound from the absolute second-derivative coefficients, integer square-root
bounds for the envelope roots, and outward rounding to a rational grid.
It returns a rational midpoint and an exact geometric error bound for the
selected root. Five polynomial cases met rational tolerance 10⁻²⁴,
including the odd multiple root. The square-root case took four updates and
returned width about 1.1591e−24. The rational endpoints in the CSV are the
certificate data. Turning them into ordinary floats can lose that
containment. Arbitrary or transcendental callbacks are outside this
implementation. Arb is a relevant tool for a general ball-arithmetic path.
[Exact polynomial source](../../../src/root_finding/qeb_certified.py) ·
[Certified trace](results/certified.csv) ·
[Arb real balls](https://python-flint.readthedocs.io/en/latest/arb.html)

## Research interpretation

The strongest evidence is the mathematically protected contraction under
explicit conditions and the ability to compare it, with cost accounting, to
mature methods. The experiments show sharp early contraction on several
simple roots and no general speed advantage. The outcome is sensitive to
bound quality, callback costs, multiplicity and floating-point sign accuracy.
Prior work already uses quadratic bounding functions, safeguarded interval
refinement and quadratic-width ideas. This implementation is positioned as
a reproducible comparative study. The literature reviewed here does not
establish priority or settle equivalence to every published update.
[Scope of the literature review](references.md)

## Validation record

The Windows Python 3.13.0 run passed 112 pytest cases. A separate run of the
original Chapter 01 suite passed all 27 cases. The new tests cover QEB
brackets, the two inequalities, isolated or disconnected components,
fallbacks, floating-zero diagnostics, independent polynomial certificates,
and all six comparison methods. The polynomial tests include a fixed-seed
test of 64 rational-root polynomials. [Binary64 tests](../../../tests/test_qeb.py) ·
[Certificate tests](../../../tests/test_qeb_certified.py) ·
[Comparator tests](../../../tests/test_qeb_baselines.py)

A clean output-directory rerun reproduced the reference data, trace, summary
and order fields after excluding measured durations. All 15 figure exports
matched byte for byte. The five PDFs retain embedded text with a measured
minimum size of 5.6 pt. SVG exports contain editable text and PNG previews
are 600 dpi. The only recorded binary64 exact-halving exception was update
5 of the multiple-root stress case. It was within the midpoint roundoff
allowance. The separate polynomial certificate traces passed independent
exact sign and width checks for all five polynomial cases.
