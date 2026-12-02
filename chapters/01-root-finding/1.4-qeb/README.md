# 1.4 Quadratic Enclosure–Bisection Method

[Chapter 01](../README.md) · [Book contents](../../../README.md)

QEB V1.0 first bisects a sign-changing bracket, then tries to narrow the
retained half using quadratic upper and lower bounds. When the model cannot
support a reliable update, the half remains the working bracket. QEB is a
working name for the method studied in this project.

## Read the study

- [Frozen theory and worked benchmark](theory.md)
- [中文推导、手算与学习指南](theory_zh.md)
- [Experimental report and limitations](report.md)
- [Literature review and originality audit](references.md)
- [Binary64 solver](../../../src/root_finding/qeb.py) ·
  [Exact-rational polynomial solver](../../../src/root_finding/qeb_certified.py)
- [QEB tests](../../../tests/test_qeb.py) ·
  [Exact-rational tests](../../../tests/test_qeb_certified.py) ·
  [Comparator tests](../../../tests/test_qeb_baselines.py)

## Reproduce

Run these commands from the repository root after creating the project
virtual environment from the [book contents](../../../README.md#getting-started).

~~~
.\.venv\Scripts\python.exe -m pip install -r chapters/01-root-finding/1.4-qeb/requirements.txt -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe chapters/01-root-finding/1.4-qeb/run_experiments.py
.\.venv\Scripts\python.exe chapters/01-root-finding/1.4-qeb/plot_experiments.py
~~~

On macOS and Linux use ./.venv/bin/python in each command. The experiment
runner accepts --output-dir and --repeats. The plotting script accepts
--results-dir and --output-dir.

[Cases and reference roots](results/cases.csv) · [Summary](results/summary.csv) ·
[All iterations](results/history.csv) · [Repeated timings](results/timings.csv) ·
[Width order](results/width_order.csv) · [Rational certificates](results/certified.csv) ·
[Environment and settings](results/configuration.json)

## Try the solvers

~~~python
from root_finding.qeb import qeb
from root_finding.qeb_certified import qeb_polynomial

trial = qeb(lambda x: x*x - 2, 1, 2,
            df=lambda x: 2*x, lipschitz=lambda u, v: 2)
print(trial.root, trial.interval, trial.converged, trial.reason, trial.costs)

cert = qeb_polynomial((1, 0, -2), 1, 2)
print(cert.root, cert.interval, cert.error_bound)
~~~

For a different function, give a valid sign-changing bracket, the correct
derivative, and an analytically justified bound for how quickly that
derivative changes on each requested half-interval. You can omit the optional
bound to use the bisection path. Read the reason together with the last
interval. In ordinary mode a computed zero supplies no position-error
certificate. The polynomial mode accepts integers or fractions, with
coefficients ordered from highest power to constant term.

![QEB envelopes for the first step of the square-root benchmark](figures/01_enclosure.png)

The other figures and their source data are linked from the [experimental report](report.md).
