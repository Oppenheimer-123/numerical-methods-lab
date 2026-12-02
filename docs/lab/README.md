# Numerical Methods Lab App V1.0

Interactive Scientific Computing & Mathematical Research Platform

**[Open the app](https://oppenheimer-numerical-lab.streamlit.app/)**. Explore the repository's [root-finding research](../../chapters/01-root-finding/README.md). [中文使用指南](guide-zh.md) · [Architecture and extension guide](architecture.md)

## Install and start

Run these commands in PowerShell from the repository root with Python 3.11 or later.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[app]"
.\.venv\Scripts\python.exe -m streamlit run app/lab.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit, usually `http://127.0.0.1:8501`. To stop the app, press **Ctrl+C** in the launching terminal. Closing the browser tab only closes the interface.

Switch languages from the top of the app. To change the theme, use Streamlit's **⋮** menu, then **Settings → Theme**.

On macOS or Linux use `python3` to create the environment and `./.venv/bin/python` in place of the Windows interpreter path. The `app` extra installs the UI, plotting and symbolic-analysis dependencies.

## First experiment

1. Open **Root Finding** and enter `x**2 - 2`, the interval `[1, 2]` and tolerance `1e-8`. Select **Auto** and click **Run calculation**.
2. Inspect the returned estimate and bracket. Open **Analysis** to see the derivation of the proved Lipschitz bound `L = 2`.
3. On the solve page, open **QEB replay** to inspect a recorded acceleration step. Open **Experiments** for the convergence data.
4. Set **Compare** in the solve form to select multiple methods on the same problem. Increase the repeat count under **Precision and repetition** for timing samples. The UI accepts up to ten repeats. Treat the timing distribution as evidence for that input and machine.
5. Use **Download JSON** or **Download CSV** to save the record. Use **Prepare figures**, then **Download figures ZIP**, for applicable PDF, SVG and high-resolution PNG plots. Choose formats in **Settings**.

The function parser accepts ASCII formulas with one real variable, arithmetic and integer powers, and `sin`, `cos`, `exp`, `log`, `abs`. Trigonometric arguments use radians. Use `**` for powers and `log` for the natural logarithm. [Full grammar and numerical limits](../../chapters/01-root-finding/1.5-qeb-intelligent/technical.md)

## Read the result

- The analysis classifies evidence as **Proved**, **Disproved** or **Unknown**. For example, `1/x` on `[-1, 1]` is rejected despite the opposite endpoint signs.
- A **checked float** result passed a final point or bracket check in the intelligent solver. Its intermediate history can still reflect binary64 rounding. Newton can return a point without a bracket or position error bound.
- **Certified** mode uses exact rational arithmetic for supported rational polynomials. Keep decimal endpoints and tolerances as decimal text. Certification and convergence to the requested tolerance are reported independently.
- Reference-error curves require a reference root the platform can verify. Residual curves show the recorded `|f(x)|`. An observed width order depends on three consecutive positive, contracting widths.

## Export format

- **JSON** includes the schema version, original settings, analysis, results, complete recorded traces, the QEB envelope records and raw timing samples. Exact rational values are text such as `"1/10"`. Unavailable fields are `null`.
- **CSV** contains `run`, `iteration`, `solver_sample`, `analysis_sample` and `experiment` rows. A rejected request also has an `outcome` row. Empty cells indicate unavailable or inapplicable values. Import exact rational columns as text if spreadsheet software automatically interprets fraction-like values as dates.
- **Figures** are produced from the current result. These downloads leave the published research data under `chapters/` intact.

QEB V1.0 is the research algorithm version. The QEB Intelligent Solver V1.1 performs mathematical analysis and selects or calls the numerical algorithms. **Numerical Methods Lab App V1.0** is the separate browser application release. [Research chapters and scope](../../chapters/01-root-finding/README.md)
