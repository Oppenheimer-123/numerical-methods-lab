# Numerical Methods Lab

An interactive scientific computing and mathematical research platform. The current lab explores one-variable root finding.

**[Open the app](https://oppenheimer-numerical-lab.streamlit.app/)** · **[Run the local app](#quick-start)** · **[Chapter 01](chapters/01-root-finding/README.md)** · **[中文使用指南](docs/lab/guide-zh.md)** · **[Architecture and extension](docs/lab/architecture.md)**

![The local root-finding workspace running the square-root benchmark and showing the calculated bracket.](docs/lab/screenshots/root-finding.png)

## Quick Start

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

[Source](src/) · [Tests](tests/) · [MIT License](LICENSE)
