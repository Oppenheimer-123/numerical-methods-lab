# Numerical Methods Lab

**From mathematical ideas to engineering systems.**

A personal scientific computing portfolio for mathematical explorations, numerical algorithms, and reproducible engineering experiments.

**[Preview the portfolio](#portfolio-website)** · **[Open the root-finding lab](https://oppenheimer-numerical-lab.streamlit.app/)** · **[Chapter 01](chapters/01-root-finding/README.md)** · **[Chapter 02](chapters/02-optimization/README.md)** · **[中文使用指南](docs/lab/guide-zh.md)**

## Portfolio Website

The Astro site collects the research projects and publishes the bilingual **Understanding Gradient Descent** article. Its seven browser demonstrations run on a scalar quadratic. The Streamlit workspace offers longer runs and CSV export.

With Node.js 24 and pnpm 11, run these commands from the repository root.

~~~powershell
pnpm --dir website install --frozen-lockfile
pnpm --dir website dev --host 127.0.0.1
~~~

Open `http://127.0.0.1:4321/numerical-methods-lab/`. See the [website guide](website/README.md) for the production build, cross-language tests, and manual GitHub Pages deployment.

![The local root-finding workspace running the square-root benchmark and showing the calculated bracket.](docs/lab/screenshots/root-finding.png)

The public Streamlit app currently serves Chapter 01. Section 2.1 can be exercised in the local checkout.

## Quick Start

Launch the full Streamlit workspace.

From the repository root with Python 3.11 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[app]"
.\.venv\Scripts\python.exe -m streamlit run app/lab.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`. On macOS or Linux use `python3` to create the environment and `./.venv/bin/python` to run it. [App guide](docs/lab/README.md) · [Command-line solver](chapters/01-root-finding/1.5-qeb-intelligent/README.md)

- **Analyze a formula.** See symbolic derivatives, domain and continuity checks, and provable Lipschitz bounds.
- **Replay actual iterations.** Explore the changing bracket, the QEB tangent and quadratic envelopes, and convergence curves.
- **Compare and reproduce.** Select methods, repeat timings, and download JSON, CSV or static figures. Exact certification is available for supported rational polynomials.

## Chapter 01 · Root Finding

| Section | Study |
| :--- | :--- |
| 1.1 | [Bisection Method](chapters/01-root-finding/README.md#11-bisection-method) |
| 1.2 | [Newton's Method](chapters/01-root-finding/README.md#12-newtons-method) |
| 1.3 | [Convergence Analysis](chapters/01-root-finding/README.md#13-convergence-analysis) |
| 1.4 | [Quadratic Enclosure–Bisection](chapters/01-root-finding/1.4-qeb/README.md) |
| 1.5 | [QEB Intelligent Solver](chapters/01-root-finding/1.5-qeb-intelligent/README.md) |

On the square-root benchmark, QEB used 9 function evaluations compared with 29 for bisection. It also made 3 derivative and 3 bound queries, and took longer in that run. [Benchmark plot](chapters/01-root-finding/1.5-qeb-intelligent/figures/sqrt2_compare/convergence_and_cost.pdf) · [Raw benchmark data](chapters/01-root-finding/1.5-qeb-intelligent/results/acceptance.json)

The current app cannot prove every formula continuous, and its ordinary floating-point results carry their own verification status. [Mathematical limits](chapters/01-root-finding/1.5-qeb-intelligent/technical.md) · [App validation](docs/lab/validation.md)

## Chapter 02 · Optimization

| Section | Study |
| :--- | :--- |
| 2.1 | [Gradient Descent Lab](chapters/02-optimization/2.1-gradient-descent/README.md) |

Section 2.1 is complete and archived as `section-2.1-v1.0.0`. It covers fixed-step gradient descent on a scalar positive quadratic, with five reproducible experiments on convergence, oscillation, and discrete-time stability. [Interactive article](https://oppenheimer-123.github.io/numerical-methods-lab/explorations/gradient-descent/) · [中文交互文章](https://oppenheimer-123.github.io/numerical-methods-lab/zh/explorations/gradient-descent/)

**[Technical Report TR-001 · English PDF](chapters/02-optimization/2.1-gradient-descent/report/gradient-descent-report.pdf)** · [Report and LaTeX sources](chapters/02-optimization/2.1-gradient-descent/report/README.md)

[Source](src/) · [Tests](tests/) · [MIT License](LICENSE)
