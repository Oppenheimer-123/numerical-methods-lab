# Technical Report TR-001

*Gradient Descent from a Dynamical Systems Perspective: Convergence, Oscillation, and Stability Analysis*

Zifan Liu, Anhui Normal University · Numerical Methods Lab · Chapter 02, Section 2.1

**[English report (PDF)](gradient-descent-report.pdf)** · [English LaTeX source](main.tex)

The report analyzes fixed-step descent on a scalar positive quadratic and compares the exact dynamics with five numerical experiments. It includes the symmetric-step result and the separate half-ULP tolerance example. The mathematical analysis covers constant positive curvature and a fixed learning rate.

[Release `section-2.1-v1.0.0`](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/tag/section-2.1-v1.0.0) · [Section 2.1](../README.md) · [English Interactive Article](https://oppenheimer-123.github.io/numerical-methods-lab/explorations/gradient-descent/) · [中文交互文章](https://oppenheimer-123.github.io/numerical-methods-lab/zh/explorations/gradient-descent/)

[Technical Reports](../../../../README.md#technical-reports)

## Reproduce the experiments

Use Python 3.11 or later. From the repository root, create and activate an environment, then install the project and its reproduction dependencies.

```sh
python -m venv .venv
```

In PowerShell run `.\.venv\Scripts\Activate.ps1`. On macOS or Linux run `source .venv/bin/activate`. Then run these commands from the repository root.

```sh
python -m pip install -r requirements.txt -e .
python chapters/02-optimization/2.1-gradient-descent/run_experiments.py --output-dir experiment-output
python -m pytest -q tests/test_gradient_descent.py
```

The runner writes its outputs to the specified directory. The original experiment inputs and outputs are preserved at [`f932999`](https://github.com/Oppenheimer-123/numerical-methods-lab/commit/f9329994cee70810a039b5589a32e1efdf4565ad). [Implementation](../../../../src/numerical_lab/gradient_descent.py) · [Experiment script](../run_experiments.py) · [Raw results](../results/) · [Requirements](../../../../requirements.txt)

## Compile the report

Run the following command from this directory with TeX Live, `latexmk`, and PGFPlots installed. The LaTeX source contains the vector figures and reference entries.

```sh
latexmk -pdf -jobname=gradient-descent-report main.tex
```
