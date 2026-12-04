<h1 align="center">Numerical Methods Lab</h1>

<p align="center"><strong>From mathematical ideas to engineering systems.</strong></p>
<p align="center">Mathematical Analysis · Numerical Optimization · Scientific Computing</p>

<p align="center">
  <a href="https://oppenheimer-123.github.io/numerical-methods-lab/">Explore the Portfolio</a> ·
  <a href="#featured-study">Latest Archived Study</a> ·
  <a href="https://oppenheimer-numerical-lab.streamlit.app/">Interactive Root-Finding Lab</a>
</p>

## About

Numerical Methods Lab is a personal scientific computing portfolio. Each study starts with a mathematical question, develops its theory, tests the predictions numerically, and documents the assumptions and limitations. The goal is to build a foundation for engineering and control systems through mathematical exploration.

[Research Chapters](#research-chapters) | [Technical Reports](#technical-reports) | [Interactive Tools](#interactive-tools) | [Reproducibility](#reproducibility)

## Featured Study

### Gradient Descent from a Dynamical Systems Perspective: Convergence, Oscillation, and Stability Analysis

**TR-001 · Chapter 02 / Section 2.1 · Archived v1.0.0**

*How can two gradient descent trajectories have identical loss histories but different signed states?*

<p align="center">
  <a href="chapters/02-optimization/2.1-gradient-descent/figures/same_loss.png"><img src="chapters/02-optimization/2.1-gradient-descent/figures/same_loss.png" width="720" alt="Gradient descent with symmetric learning rates. One trajectory stays positive and the other alternates sign. Their absolute errors and losses overlap at every plotted step."></a>
</p>
<p align="center"><em>Experiment 04. Symmetric learning rates produce identical loss histories, even though only one trajectory crosses the minimizer at each step.</em></p>

**[Download English Report (PDF)](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/download/section-2.1-v1.0.0/gradient-descent-report.pdf)** · [LaTeX Source and Reproduction](chapters/02-optimization/2.1-gradient-descent/report/README.md)

[English Interactive Article](https://oppenheimer-123.github.io/numerical-methods-lab/explorations/gradient-descent/) · [中文交互文章](https://oppenheimer-123.github.io/numerical-methods-lab/zh/explorations/gradient-descent/) · [GitHub Release](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/tag/section-2.1-v1.0.0)

## Research Chapters

### [Chapter 01 — Root Finding](chapters/01-root-finding/README.md)

| Section | Study |
| :--- | :--- |
| 1.1 | [Bisection Method](chapters/01-root-finding/README.md#11-bisection-method) |
| 1.2 | [Newton's Method](chapters/01-root-finding/README.md#12-newtons-method) |
| 1.3 | [Convergence Analysis](chapters/01-root-finding/README.md#13-convergence-analysis) |
| 1.4 | [Quadratic Enclosure–Bisection](chapters/01-root-finding/1.4-qeb/README.md) |
| 1.5 | [QEB Intelligent Solver](chapters/01-root-finding/1.5-qeb-intelligent/README.md) |

On the recorded square-root benchmark, QEB used **9 function evaluations** and bisection used **29**. QEB also evaluated the derivative three times and requested three Lipschitz bounds. Timed runs include that extra work. QEB took longer in this benchmark. [Benchmark figure](chapters/01-root-finding/1.5-qeb-intelligent/figures/sqrt2_compare/convergence_and_cost.pdf) · [Raw data](chapters/01-root-finding/1.5-qeb-intelligent/results/acceptance.json)

### [Chapter 02 — Optimization](chapters/02-optimization/README.md)

| Section | Study |
| :--- | :--- |
| 2.1 | [Gradient Descent](chapters/02-optimization/2.1-gradient-descent/README.md) · Archived v1.0.0 |
| 2.2 | [Multivariate Gradient Descent](chapters/02-optimization/2.2-multivariate-gradient-descent/english-guide/README.md) · Study guide and supplementary derivations |

Section 2.1 studies convergence, oscillation, symmetric learning rates, Lyapunov stability, and the effect of floating-point rounding on when an iterate meets a tolerance.

## Technical Reports

| Report ID | TR-001 |
| :--- | :--- |
| Title | Gradient Descent from a Dynamical Systems Perspective: Convergence, Oscillation, and Stability Analysis |
| PDF | [English PDF](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/download/section-2.1-v1.0.0/gradient-descent-report.pdf) |
| LaTeX & Reproduction | [Source and guide](chapters/02-optimization/2.1-gradient-descent/report/README.md) |
| Release | [v1.0.0](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/tag/section-2.1-v1.0.0) |

## Interactive Tools

<a name="portfolio-website"></a>

- **[Scientific Computing Portfolio](https://oppenheimer-123.github.io/numerical-methods-lab/) · Online (Astro).** The [English](https://oppenheimer-123.github.io/numerical-methods-lab/explorations/gradient-descent/) and [Chinese](https://oppenheimer-123.github.io/numerical-methods-lab/zh/explorations/gradient-descent/) gradient descent articles each contain seven demos that run in the browser.
- **[Root-Finding Lab](https://oppenheimer-numerical-lab.streamlit.app/) · Online (Streamlit).** Enter a function, inspect the analysis, replay iterations, and compare methods.
- **[Full Numerical Methods Lab](#quick-start) · Local (Streamlit).** The local workspace includes Chapter 01 and the full Gradient Descent Lab, with iteration replay and CSV export.

<details>
<summary>Root-Finding Lab screenshot</summary>

<p align="center">
  <img src="docs/lab/screenshots/root-finding.png" width="720" alt="The root-finding workspace computing the square-root benchmark and displaying the final bracket.">
</p>

</details>

## Quick Start

Use the repository root as your working directory.

<details>
<summary>Run the full Streamlit lab locally</summary>

Use Python 3.11 or later. Run these commands in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[app]"
.\.venv\Scripts\python.exe -m streamlit run app/lab.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501` and choose **Gradient Descent** to open Section 2.1. On macOS or Linux, use `python3` to create the environment and `./.venv/bin/python` for the remaining commands.

[App guide](docs/lab/README.md) · [中文使用指南](docs/lab/guide-zh.md) · [Command-line solver](chapters/01-root-finding/1.5-qeb-intelligent/README.md)

</details>

<details>
<summary>Preview and build the Astro portfolio locally</summary>

Use Node.js 24 and pnpm 11.

```powershell
pnpm --dir website install --frozen-lockfile
pnpm --dir website dev --host 127.0.0.1
```

Open `http://127.0.0.1:4321/numerical-methods-lab/`. To build and preview the production version, stop the dev server and run the following commands.

```powershell
pnpm --dir website build
pnpm --dir website preview --host 127.0.0.1 --port 4322
```

The production preview uses the same path on port 4322. See the [website guide](website/README.md) for tests and deployment details.

</details>

### Reproducibility

Follow the [TR-001 reproduction guide](chapters/02-optimization/2.1-gradient-descent/report/README.md#reproduce-the-experiments) to regenerate the five gradient descent experiments, or repeat the [Chapter 01 root-finding comparison](chapters/01-root-finding/README.md#reproduce-the-comparison). Each guide links to its code and archived results.

## Repository Structure

| Directory | Contents |
| :--- | :--- |
| [`chapters/`](chapters/) | Mathematical notes, experiment scripts, data, figures, and reports |
| [`src/`](src/) | Python numerical algorithms and analysis |
| [`tests/`](tests/) | Automated correctness and regression tests |
| [`app/`](app/) | Streamlit laboratory |
| [`website/`](website/) | Astro portfolio and browser demonstrations |
| [`docs/`](docs/) | Lab guides, validation notes, and screenshots |

## Scope and License

Numerical experiments illustrate the analysis. Mathematical proofs establish the results under their stated assumptions. Ordinary floating-point checks provide evidence for the cases tested. Strict numerical certification requires a method that can prove its error bounds. The root-finding solver offers strict certification for supported rational polynomials, and its continuity analysis can return an inconclusive result. [Solver limits](chapters/01-root-finding/1.5-qeb-intelligent/technical.md) · [App validation](docs/lab/validation.md)

The gradient descent results concern a scalar quadratic with constant positive curvature and a fixed step size. The control connection is studied through a discrete-time model. Physical control systems are outside the current implementation.

[MIT License](LICENSE)
