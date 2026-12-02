# Numerical Methods Lab App V1.0 validation

## Environment and tests

The working repository is based on commit `b17ae60`. The baseline run
passed **218 tests**. After adding the app, **277 tests passed**, including
59 app-related tests. The run used Python 3.13.0, Streamlit 1.68.0 and
Plotly 7.2.0 on Windows. The dependency check found no broken requirements.

The new cases cover the registry, an independent test domain, solver
selection and proof gates, real repeat measurements, plots built from
recorded traces, exact certificates, exports, and Streamlit interactions.

```powershell
.\.venv\Scripts\python.exe -m pip install -r chapters/01-root-finding/1.4-qeb/requirements.txt -e ".[app]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

## End-to-end root finding

The seven acceptance problems were run through the app service and
Streamlit. The target absolute tolerance was `1e-8` in Auto mode.
The values below are the returned numerical estimates.

| Expression | Interval | Method | Estimate | Stop |
| --- | --- | --- | ---: | --- |
| `x**2 - 2` | [1, 2] | QEB | 1.4142135623743752 | Interval tolerance |
| `exp(x) - 2` | [0, 1] | QEB | 0.6931471805599686 | Interval tolerance |
| `cos(x) - x` | [0, 1] | QEB | 0.7390851345926188 | Interval tolerance |
| `log(x) - 1` | [1, 4] | Bisection | 2.7182818297296762 | Interval tolerance |
| `x**3` | [−1, 2] | Bisection | 1.862645149230957 × 10⁻⁹ | Interval tolerance |
| `abs(x) - 1` | [0, 2] | Bisection | 1 | Verified zero |
| `1/x` | [−1, 1] | — | — | Continuity disproved |

In Certified mode for `x**2 - 2`, the exact rational endpoints passed
the checks `lower**2 <= 2 <= upper**2`. The position error bound was
approximately `5.795368191519391e-25`, within the requested `1e-24`.

## Remaining limits

- The app runs locally and serves scalar root finding only. Brent, safeguarded
  Newton, interval Newton and average-slope enclosure remain in the chapter's
  benchmark scripts. The app compares bisection, Newton and QEB.
- Domain and continuity proofs may be inconclusive for some supported
  expressions. The app stops when the required proof is missing. Newton
  additionally requires proved differentiability and keeps steps inside the
  analyzed interval. A Newton point can lack a position bound.
- Exact certification is available for supported rational polynomials.
  Ordinary mode verifies applicable termination claims, and its recorded
  intermediate steps are still binary64 calculations.
- A reference-error plot needs an exact root the platform can verify. The
  experiment wall clock measures the application service. Figure construction
  is timed separately from the service and excludes browser rendering.

## Browser verification

Microsoft Edge opened the running app on the loopback address. The
browser changed the QEB replay iteration, switched to the Chinese dark
view, compared three methods with three measured repeats, and downloaded
JSON, CSV, and the PDF/SVG/PNG figure archive. The pole example returned a
discontinuity warning and displayed no curve.

[Overview](screenshots/overview.png) ·
[Root Finding](screenshots/root-finding.png) ·
[Mathematical Analysis](screenshots/analysis.png) ·
[Numerical Experiments](screenshots/experiments.png) ·
[Chinese dark QEB replay](screenshots/qeb-replay-zh.png)
