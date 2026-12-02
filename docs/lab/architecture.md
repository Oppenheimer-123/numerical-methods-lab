# Numerical Methods Lab App V1.0 architecture

The application currently serves [Chapter 01 — Root Finding](../../chapters/01-root-finding/README.md).

```mermaid
flowchart TD
    UI["Streamlit presentation"]
    Service["Root experiment service"]
    Registry["Algorithm registry and metadata"]
    Math["Proof-oriented expression analysis"]
    Core["Existing numerical solvers"]
    Charts["Plotly trace views and Matplotlib figures"]
    Report["JSON and CSV research records"]
    Literature["Chapter 01 theory and experiments"]

    UI --> Service
    UI --> Charts
    UI --> Report
    UI --> Literature
    Service --> Registry
    Service --> Math
    Math --> Core
    Service -->|Recorded results| Charts
    Service -->|Recorded results| Report
```

## Ownership

| Layer | Location | Responsibility |
| --- | --- | --- |
| Presentation | [app](../../app/) | Input, navigation, language and settings, formulas, and downloads |
| Application | [root experiment service](../../src/numerical_lab/root_finding.py) | Root-specific problem validation, solver requests, repetitions, and timing |
| Registry | [algorithm registry](../../src/numerical_lab/registry.py) | Trusted callable and metadata for a problem type |
| Mathematical analysis | [intelligent solver](../../src/root_finding/intelligent/) | Whitelisted expressions, symbolic evidence, continuity and sign gates, method selection and final verification |
| Numerical core | [root-finding algorithms](../../src/root_finding/) | Independently callable mathematical methods including exact-rational QEB |
| Experiments and data | [chart builders](../../src/numerical_lab/visualization.py), [exporters](../../src/numerical_lab/reporting.py), [chapter files](../../chapters/) | Trace-derived displays and machine-readable experiment records, alongside existing mathematical research |

The application records requested settings and runs the selected solver on an analyzed interval. The registry describes algorithm requirements and optional capabilities. For example QEB acceleration requires derivative and upper-bound information, whereas its safeguarded bisection path has a sign-bracket requirement. Comparison lists methods actually run, keeps reported skips, and measures repeated executions independently. The exported timing series preserve individual measurements. Charting uses recorded iterations and exposes gaps where values are unavailable.

## Add a future research algorithm

Once the mathematical implementation and theory exist, add an adapter in its own problem domain. For an optimization study, define a problem type with the objective, initial vector, and compatible tolerances. Give its result the optimization-specific values it can justify, such as a gradient norm or constraint violation.

Create an `AlgorithmSpec` with a stable ID, version, problem type, and trusted callable. Describe prerequisites and supported outputs in its metadata. The registry can store these entries without knowing the inputs or outputs of that mathematical domain. A registry unit test can exercise this contract with a test double.

```python
from numerical_lab.registry import AlgorithmRegistry, AlgorithmSpec

registry = AlgorithmRegistry()

def test_solver(problem):
    return {"value": problem}

registry.register(
    AlgorithmSpec(
        id="example-test-method",
        name="Example test method",
        problem_type="test_problem",
        version="0.1",
        solver=test_solver,
    )
)
assert registry.get("example-test-method").solver(3)["value"] == 3
```

A future domain service validates its own inputs and uses the registered adapter. Add its own trace and charts where root-finding metrics do not apply. Add a page, research chapter, documentation, and automated tests once the service can run a real experiment. This workflow leaves the existing root problem, proof gates, and numerical solvers independent.

## Test the integration

From the repository root, use the project environment with the application dependencies and the original experiment test dependencies installed.

```powershell
.\.venv\Scripts\python.exe -m pip install -r chapters/01-root-finding/1.4-qeb/requirements.txt -e ".[app]"
.\.venv\Scripts\python.exe -m pytest -q
```

The tests exercise registry extension with a stand-in, actual root experiments, numerical status, trace-derived plots, export files, and Streamlit interactions. See [the usage guide](README.md) for the browser workflow.
