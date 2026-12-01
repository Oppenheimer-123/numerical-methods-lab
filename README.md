# Numerical Methods Lab

A growing collection of numerical methods, mathematical notes, and reproducible Python experiments.

## Contents

### [Chapter 01 — Root Finding](chapters/01-root-finding/README.md)

- [1.1 Bisection Method](chapters/01-root-finding/README.md#11-bisection-method)
- [1.2 Newton's Method](chapters/01-root-finding/README.md#12-newtons-method)
- [1.3 Convergence Analysis](chapters/01-root-finding/README.md#13-convergence-analysis)

[中文学习笔记](chapters/01-root-finding/root_finding_zh.md)

Chapters are added as new studies take shape. Existing chapters can grow as more results become available.

## Getting Started

Use Python 3.11 or later and run the commands from the repository root.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
.\.venv\Scripts\python.exe -m pytest
```

**macOS and Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt -e .
./.venv/bin/python -m pytest
```

The [source code](src/) and [test suite](tests/) sit alongside the
[chapters](chapters/), where each study keeps its notes, experiment, and figures together.

[MIT License](LICENSE)
