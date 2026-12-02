# Numerical Methods Lab

Root-finding algorithms, mathematical notes, and reproducible Python experiments.

**[Try the formula solver](#quick-start)** · **[Explore Chapter 01](chapters/01-root-finding/README.md)** · **[Inspect the results](chapters/01-root-finding/1.5-qeb-intelligent/results/acceptance.json)**

[![For x² − 2, the QEB quadratic envelopes narrow the root bracket after the first bisection.](chapters/01-root-finding/1.5-qeb-intelligent/figures/sqrt2_compare/function_and_enclosure.png)](chapters/01-root-finding/1.5-qeb-intelligent/figures/sqrt2_compare/convergence_and_cost.pdf)

*On the square-root benchmark, QEB used 9 function calls versus 29 for bisection. It also needed 3 derivative evaluations and took longer in this run. Click the figure for the full comparison.*

## Why use the QEB solver?

- **Start with a formula.** Get symbolic derivatives and checks for continuity, endpoint signs, and uniqueness when provable.
- **Shrink the bracket.** QEB uses quadratic bounds when the available derivative information supports acceleration. Bisection is available for a proved sign-changing bracket when acceleration is unsuitable.
- **Check the evidence.** Compare iteration histories and costs, or request exact-rational certification for supported polynomials.

## Quick Start

Run from the repository root in a Python 3.11+ environment.

```bash
python -m pip install -e ".[intelligent]"
python -m root_finding.intelligent "x**2 - 2" 1 2 --tol 1e-8
```

[Modes and examples](chapters/01-root-finding/1.5-qeb-intelligent/README.md) · [Supported expressions and numeric limits](chapters/01-root-finding/1.5-qeb-intelligent/technical.md)

## Chapter 01 · Root Finding

| Section | Study |
| :--- | :--- |
| 1.1 | [Bisection Method](chapters/01-root-finding/README.md#11-bisection-method) |
| 1.2 | [Newton's Method](chapters/01-root-finding/README.md#12-newtons-method) |
| 1.3 | [Convergence Analysis](chapters/01-root-finding/README.md#13-convergence-analysis) |
| 1.4 | [Quadratic Enclosure–Bisection](chapters/01-root-finding/1.4-qeb/README.md) |
| 1.5 | [QEB Intelligent Solver](chapters/01-root-finding/1.5-qeb-intelligent/README.md) |

[Source](src/) · [Tests](tests/) · [MIT License](LICENSE)
