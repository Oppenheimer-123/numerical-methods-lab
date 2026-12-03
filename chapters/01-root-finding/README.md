# Chapter 01 — Root Finding

[Research Chapters](../../README.md#research-chapters) · [Interactive Root-Finding Lab](https://oppenheimer-numerical-lab.streamlit.app/) · [中文学习笔记](root_finding_zh.md)

Given a real scalar function $f$, seek a root $r$ with $f(r)=0$. An algorithm produces approximations $x_k$. When a trusted reference root is available, measure the **absolute forward error** $|x_k-r|$. The **absolute residual** $|f(x_k)|$ can also be measured when the root is unknown.

## 1.1 Bisection Method

Assume $a<b$, $f$ is continuous on $[a,b]$, and $f(a)$ and $f(b)$ have opposite signs. The intermediate value theorem gives at least one root in the bracket. A zero at either endpoint can be returned immediately.

Let $[a_{k-1},b_{k-1}]$ be the bracket before midpoint $k$, with $[a_0,b_0]=[a,b]$. Compute $x_k=(a_{k-1}+b_{k-1})/2$. If $f(x_k)=0$, return $x_k$. Otherwise retain the half whose endpoints still have opposite signs. Compare the signs directly in code, since multiplying two function values can overflow or round to zero.

Each retained half is a subset of the previous bracket and still contains a root. Its width is exactly half of the previous width. Induction gives $b_{k-1}-a_{k-1}=(b-a)/2^{k-1}$. If the iteration continues indefinitely in exact arithmetic, the nested brackets shrink to one point $r$, which is a root by continuity. The first trial midpoint has $k=1$, so the exact-arithmetic midpoint bound is

$$
|x_k-r|\le \frac{b_{k-1}-a_{k-1}}{2} = \frac{b-a}{2^k}.
$$

For a positive absolute target $\varepsilon$, at most $\max(1,\lceil\log_2((b-a)/\varepsilon)\rceil)$ midpoint evaluations are needed to make this bound at most $\varepsilon$ in exact arithmetic. The bound halves each iteration. The actual midpoint error can increase between iterations.

The implementation accepts a computed zero or a bracket error bound within the combined tolerance $\text{atol}+\text{rtol}|x_k|$. It uses the larger distance from the rounded midpoint to the two endpoints and caps the number of iterations. On very narrow floating-point brackets the midpoint may round to an endpoint, and inaccurate function evaluations can affect the signs. The error analysis assumes exact signs and arithmetic.

**Limitations.** A same-sign bracket gives no general existence test. For example, $(x-1)^2$ has a root in $[0,2]$ even though both endpoint values are positive. A sign change alone also falls short if continuity fails.

## 1.2 Newton's Method

Use the tangent approximation at $x_k$, assuming $f'(x_k)\ne0$,

$$
f(x_k+s)\approx f(x_k)+f'(x_k)s.
$$

Setting the right-hand side to zero gives $s=-f(x_k)/f'(x_k)$ and the update

$$
x_{k+1}=x_k-\frac{f(x_k)}{f'(x_k)}.
$$

The implementation records the initial point as iteration zero. It accepts a computed zero or an update satisfying both of the following inequalities.

$$
|x_{k+1}-x_k|\le \text{atol}+\text{rtol}|x_{k+1}|,\qquad
|f(x_{k+1})|\le \text{ftol}.
$$

These tests indicate numerical termination. Newton has no bracket-based error certificate, and a step that rounds back to $x_k$ can indicate stagnation. Check the returned convergence status when the derivative vanishes or the iteration budget is exhausted.

## 1.3 Convergence Analysis

### Local convergence at a simple root

Assume $f$ is twice continuously differentiable near $r$, $f(r)=0$, and $f'(r)\ne 0$. With signed error $e_k=x_k-r$, Taylor's theorem about $x_k$ gives

$$
0=f(x_k)-f'(x_k)e_k+\tfrac12 f''(\xi_k)e_k^2
$$

for $\xi_k$ between $x_k$ and $r$. Substitution in the update yields

$$
e_{k+1}=\frac{f''(\xi_k)}{2f'(x_k)}e_k^2 .
$$

On a sufficiently small neighborhood, $|f'|$ is bounded below by some $\mu>0$ and $|f''|$ is bounded above by $M$. Hence $|e_{k+1}|\le (M/(2\mu))|e_k|^2$. Choose the starting error small enough that this upper bound contracts within the neighborhood. In exact arithmetic the errors converge to zero. If $f''(r)\ne0$, the asymptotic ratio $|e_{k+1}|/|e_k|^2$ tends to $|f''(r)/(2f'(r))|$ when the iterates do not reach the root in finitely many steps. If $f''(r)=0$, the quadratic bound still holds and the asymptotic ratio tends to zero for such a sequence.

### Multiple roots and failure modes

If $f(x)=(x-r)^m g(x)$ with $m>1$, $g$ continuously differentiable, and $g(r)\ne0$, then near the root

$$
\frac{f(x)}{f'(x)}
=\frac{x-r}{m+(x-r)g'(x)/g(x)}
=\frac{x-r}{m}+O\!\left((x-r)^2\right).
$$

The leading error factor for the ordinary Newton iteration is therefore $(m-1)/m$, giving local linear convergence. A zero derivative at a nonroot blocks the update, and a very small nonzero derivative can cause a large step. An unfavorable start can also produce a cycle. For $f(x)=x^3-2x+2$, the start $x_0=0$ yields $x_1=1$, $x_2=0$, and repeats.

### Residuals, accuracy, and cost

Near a simple root, the mean value theorem gives $|f(x)|=|f'(\eta)|\,|x-r|$ for some $\eta$ between $x$ and $r$. If $|f'|\ge\mu>0$ there, $|x-r|\le |f(x)|/\mu$. A small derivative can make a small residual compatible with appreciable forward error. Replacing $f$ by $cf$ for nonzero $c$ scales the residual by $|c|$ and leaves the Newton update unchanged in exact arithmetic. Choose $\text{ftol}$ with the scale of the function in mind.

After checking the endpoints, bisection needs one new function evaluation per midpoint and reuses endpoint signs. Each completed Newton update needs a derivative at the old iterate and a function value at the new iterate. The previous residual can be reused. Iteration count, function calls, and runtime describe different costs.

### Worked example

For $f(x)=x^2-2$, the root in $[1,2]$ is $\sqrt{2}$. The first three bisection midpoints are $1.5$, $1.25$, and $1.375$. Their retained brackets are $[1,1.5]$, $[1.25,1.5]$, and $[1.375,1.5]$. The second midpoint is farther from the root than the first even though the bound halves.

Newton's update simplifies in exact arithmetic to $x_{k+1}=(x_k+2/x_k)/2$. Starting at $x_0=3/2$ gives $x_1=17/12$ and $x_2=577/408$. For this equation the exact Newton error satisfies

$$
e_{k+1}=\frac{e_k^2}{2x_k},\qquad e_k=x_k-\sqrt{2}.
$$

- Follow the update and stopping rules in [the solver source](../../src/root_finding/solvers.py).
- Reproduce the histories and figures with [the comparison script](compare_root_finding.py).
- See the expected behavior on boundary cases in [the tests](../../tests/test_root_finding.py).

### Reproduce the comparison

```python
from root_finding import bisection, newton


def f(x: float) -> float:
    return x * x - 2.0


def df(x: float) -> float:
    return 2.0 * x


for result in (bisection(f, 1.0, 2.0), newton(f, df, 1.5)):
    print(result.root, result.converged, result.reason)
```

From the repository root, reproduce the table, figure, and source data in PowerShell with

```powershell
.\.venv\Scripts\python.exe chapters/01-root-finding/compare_root_finding.py
```

Use `./.venv/bin/python` on macOS or Linux. Pass `--output-dir PATH` to
write the outputs to a different directory.

### Experimental results

The bisection bracket is $[1,2]$ and Newton starts at its midpoint, $x_0=1.5$.
Each deterministic run uses absolute position tolerance $\text{atol}=10^{-12}$,
relative tolerance $\text{rtol}=0$, and a limit of 100 iterations. Newton also
uses absolute residual tolerance $\text{ftol}=10^{-12}$. The forward error is
measured against an 80-digit decimal reference for $\sqrt{2}$.
Converting each binary64 iterate with `Decimal.from_float` before subtraction
retains the information needed to measure errors near the floating-point limit.

| Method | Iterations | Root estimate | Absolute error | Absolute residual |
| --- | ---: | ---: | ---: | ---: |
| Bisection | 40 | `1.4142135623724243` | `6.707e-13` | `1.897e-12` |
| Newton | 5 | `1.4142135623730949` | `1.254e-16` | `4.441e-16` |

![Convergence and error comparison for bisection and Newton](figures/root_finding_comparison.png)

Panel **a** shows the measured error of each iterate and the bisection error
bound. Bisection counts its first midpoint as iteration 1. Newton records
the starting value at iteration 0 and counts update steps. The number of
iterations is an algorithm-specific measure, and each Newton update also
evaluates a derivative. Panel **b** compares Newton's consecutive errors
with the leading quadratic term while that term is above the rounding
scale. The last updates are near one half of the spacing between binary64
numbers around the root.

[Iteration data (CSV)](figures/root_finding_history.csv) ·
[PDF](figures/root_finding_comparison.pdf) · [SVG](figures/root_finding_comparison.svg)

### Study questions

1. Prove the bracket invariant and derive the midpoint error bound. How many midpoint evaluations does the bound require for $[1,2]$ and $\varepsilon=10^{-12}$?
2. Reproduce Newton's first two updates by hand. Which hypothesis in the local proof fails at a multiple root?
3. Compare the residual and forward error after replacing $f(x)=x^2-2$ with $10^{-8}f(x)$. Predict which stopping rule changes before running the experiment.
4. Trace the derivative-zero and iteration-limit cases in the solver. Explain how a caller distinguishes convergence from a returned last iterate.

Further reading on Newton's method and root conditioning is available in Driscoll and Braun's *Fundamentals of Numerical Computation*. [Newton's method](https://fncbook.com/python/newton/) · [The rootfinding problem](https://fncbook.com/python/rootproblem/)


## 1.4 Quadratic Enclosure–Bisection Method

The [QEB V1.0 study](1.4-qeb/README.md) adds a safeguarded quadratic enclosure and compares it with six classical solvers.

## 1.5 QEB Intelligent Solver V1.1

The [expression-driven solver](1.5-qeb-intelligent/README.md) adds symbolic derivatives, interval proofs, method selection and automatic plots.
