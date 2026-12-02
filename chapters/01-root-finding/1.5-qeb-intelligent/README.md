# 1.5 QEB Intelligent Solver V1.1

[Chapter 01](../README.md) · [QEB V1.0](../1.4-qeb/README.md) ·
[Technical notes](technical.md)

Supply a formula, an interval and an absolute tolerance. The solver derives
the symbolic derivatives, checks the mathematical prerequisites and selects
an existing root-finding method. Each proof is reported as **proved**,
**disproved** or **unknown**.

## Run

From the repository root, use the project environment and install the SymPy
extra. The first command installs the original QEB experiment dependencies
as well, so the complete test suite can run.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r chapters/01-root-finding/1.4-qeb/requirements.txt -e '.[intelligent]'
.\.venv\Scripts\python.exe -m root_finding.intelligent "cos(x) - x" 0 1 --tol 1e-8 --mode auto
.\.venv\Scripts\python.exe -m root_finding.intelligent "x**2 - 2" 1 2 --mode compare --plot-dir work/qeb-sqrt2
~~~

On macOS or Linux, use `./.venv/bin/python`. The optional `--json` flag emits
proofs, endpoints, bounds, solver traces and cost data.

~~~python
from root_finding.intelligent import solve

result = solve(expression="x**2 - 2", interval=(1, 2), tolerance=1e-8, mode="auto")
print(result.first_derivative, result.second_derivative)
print(result.analysis.lipschitz)
print(result.decision)
if result.selected:
    print(result.selected.root, result.selected.interval, result.selected.reason)
~~~

| Mode | Policy |
| --- | --- |
| `auto` | Requires proved continuity and a strict sign bracket, or a proved endpoint zero. For an interior solve, prefers QEB when the verified curvature and derivative range pass the average-slope test. Otherwise uses bisection. |
| `qeb` | Uses QEB when the optional derivative and Lipschitz proof are available. With a valid bracket it falls back to bisection when acceleration is unavailable. |
| `certified` | Uses exact-rational QEB for rational polynomials on a proved domain. Exact decimal strings and `Fraction` values can specify very tight objectives. |
| `compare` | Runs bisection, eligible classical Newton, and eligible QEB on the same verified interval. Newton stops if its next point leaves that interval. |

The grammar supports one real variable, decimal and integer literals, basic
arithmetic, literal integer powers, and `sin`, `cos`, `exp`, `log`, `abs`.
Trigonometric arguments use radians and `log` is natural logarithm.
[Exact grammar and mathematical limitations](technical.md)

## Acceptance results

The seven requested cases were run with absolute tolerance `1e-8` in `auto`.
The roots below are approximate.

| Formula | Interval | Proved upper bound on L | Selected outcome | Approximate root |
| --- | --- | ---: | --- | ---: |
| `x**2 - 2` | [1, 2] | 2 | QEB, width tolerance | 1.414213562374 |
| `exp(x) - 2` | [0, 1] | 2.7182818284590455 | QEB, width tolerance | 0.693147180560 |
| `cos(x) - x` | [0, 1] | 1 | QEB, width tolerance | 0.739085134593 |
| `log(x) - 1` | [1, 4] | 1 | Bisection, width tolerance | 2.718281829730 |
| `x**3` | [−1, 2] | 12 | Bisection, width tolerance | 1.863e-9 |
| `abs(x) - 1` | [0, 2] | Unknown | Bisection, computed zero | 1 |
| `1/x` | [−1, 1] | Unavailable | Refused, continuity disproved | — |

For `1/x`, the endpoint signs are certified opposite, but `x=0` is outside
the domain. The program refuses to start a solver. For `abs(x)-1`, the closed
interval is continuous and the ambient derivative has a cusp at its left
endpoint. The monotonicity proof still applies on the given interval.

The JSON includes explicit `qeb` and `compare` runs plus a polynomial
certificate at tolerance `1e-24`. The explicit QEB run for the logarithm
stops at an unverified float zero. Auto mode uses bisection and meets the
width tolerance. The JSON records proof statements, interval
endpoints, reasons and measured calls even when the selected method exits
without achieving a width guarantee. [Raw acceptance results](results/acceptance.json)

## Figures

![Function and first accepted envelope for the square-root comparison](figures/sqrt2_compare/function_and_enclosure.png)

These panels use the supplied function and the actual QEB trace. Widths
and residuals come from the solve; invalid continuity produces no plot.
Available exports include PDF, editable SVG, and 600 dpi PNG.

- [Square-root convergence and costs](figures/sqrt2_compare/convergence_and_cost.pdf)
- [Logarithm function and QEB enclosure](figures/logarithm_qeb/function_and_enclosure.pdf)
- [Logarithm convergence](figures/logarithm_qeb/convergence_and_cost.pdf)

From the repository root, reproduce all acceptance runs and figures with
`.\.venv\Scripts\python.exe chapters/01-root-finding/1.5-qeb-intelligent/run_acceptance.py`.
Use `--output-dir` for an alternate results and figures directory.
