# Numerical Methods Lab

Numerical methods, mathematical modeling, and scientific computing with Python.

## Project Overview

This lab is a collection of reproducible experiments for students moving from
mathematical analysis to scientific computing. Each module connects a
mathematical derivation to a Python implementation, automated tests, and
measured numerical behavior.

The first experiment solves the nonlinear equation $x^2 - 2 = 0$ and uses
the root $\sqrt{2}$ to measure how two algorithms approach the solution.

## Mathematical Background

Bisection maintains an interval whose endpoints have opposite signs. Continuity
guarantees a root in the interval, and the half-width of the current bracket
bounds the midpoint error in exact arithmetic. Newton's method solves the
linearization of $f$ at the current iterate to obtain
$x_{k+1}=x_k-f(x_k)/f'(x_k)$. It is locally quadratic near a simple root under
standard smoothness and initialization assumptions.

The [theory notes](docs/root_finding.md) derive both methods and distinguish
the forward error, the residual, and the stopping tests.
[中文学习笔记](docs/root_finding_zh.md) includes a hand-calculation exercise.

## Implemented Algorithms

| Method | Inputs | Stopping condition |
| --- | --- | --- |
| Bisection | Continuous scalar function and a sign-changing bracket, with exact endpoint roots accepted | Computed zero or bracket error bound at the requested position tolerance |
| Newton | Scalar function, its derivative, and an initial estimate | Computed zero or both a small iterate displacement and a small absolute residual |

Both solvers return the final estimate, a convergence flag, a termination reason,
and iteration history. The numerical routines use the Python standard library.

## Repository Structure

```text
.
├── .vscode/       # Workspace interpreter and pytest discovery
├── docs/          # English theory notes and a Chinese study guide
├── examples/      # Reproducible experiment and plotting code
├── figures/       # Vector and raster exports and iteration data
├── src/
│   └── root_finding/
├── tests/         # Solver correctness and edge cases
├── .gitattributes
├── .gitignore
├── LICENSE
├── README.md
├── pyproject.toml
└── requirements.txt
```

The `src/` layout keeps importable code separate from experiments. `pyproject.toml`
configures editable installation and test discovery. The VS Code settings point
to the project-local `.venv` using a portable workspace-relative path.

## Installation

Install Python 3.11 or later. The initial implementation was verified with Python 3.13.0.
Run the commands from the repository root.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
```

**macOS / Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt -e .
```

Matplotlib is used to generate figures and pytest runs the test suite.

## Usage

```python
from root_finding import bisection, newton


def f(x: float) -> float:
    return x * x - 2.0


def df(x: float) -> float:
    return 2.0 * x


for result in (bisection(f, 1.0, 2.0), newton(f, df, 1.5)):
    print(result.root, result.converged, result.reason)
```

Reproduce the table, figure, and source data in PowerShell with

```powershell
.\.venv\Scripts\python.exe examples/compare_root_finding.py
```

Use `./.venv/bin/python` on macOS or Linux. Pass `--output-dir PATH` to
write the outputs to a different directory.

## Experimental Results

The bisection bracket is $[1,2]$ and Newton starts at its midpoint, $x_0=1.5$.
Both runs use $10^{-12}$ absolute position tolerance and zero relative tolerance.
Newton also uses $10^{-12}$ absolute residual tolerance. Each run is capped at
100 iterations. The absolute forward error is measured against an 80-digit
decimal reference for $\sqrt{2}$.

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

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The suite checks known roots, the bisection bound, Newton's local rate, and
failure behavior including a zero derivative and iteration exhaustion.

## Roadmap

1. **Nonlinear root finding** — add the secant method, count function and derivative
   evaluations, and compare sensitivity to the initial guess.
2. **Numerical integration** — implement composite trapezoidal and Simpson rules
   and test their error orders.
3. **Numerical linear algebra** — Gaussian elimination, LU factorization, Jacobi,
   and Gauss–Seidel.
4. **Numerical optimization** — gradient descent and Newton optimization.
5. **Ordinary differential equations** — Euler, improved Euler, and fourth-order
   Runge–Kutta.

## License

[MIT](LICENSE)
