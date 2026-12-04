# 2.2 Multivariate Gradient Descent

[Chapter 02](../../README.md) · [Research Chapters](../../../../README.md#research-chapters) · [Section 2.1](../../2.1-gradient-descent/README.md)

Start with three synthetic voltage and displacement readings. The study guide follows the fit from its loss and gradient through fixed-step convergence, learning-rate selection, and a simple speed-feedback model. The companion gives the longer proofs on convexity, quadratic geometry, stability, and gradient stopping tolerances.

| Document | Read | Source |
| :--- | :--- | :--- |
| Study Guide | [English PDF](section-2.2-guide.pdf) | [LaTeX](section-2.2-guide.tex) |
| Supplementary Derivations | [English PDF](section-2.2-derivations.pdf) | [LaTeX](section-2.2-derivations.tex) |

The guide separates exact results for real symmetric positive definite quadratics from floating-point demonstrations. The calibration data and speed response are teaching examples.

## Reproduce the materials

The PDFs in [figures](figures/) are included for compilation. With TeX Live, XeLaTeX, and latexmk, run from this directory.

~~~sh
latexmk -xelatex -interaction=nonstopmode -halt-on-error section-2.2-guide.tex
latexmk -xelatex -interaction=nonstopmode -halt-on-error section-2.2-derivations.tex
~~~

With Python and XeLaTeX available, run the calibration example, check the quoted values, and regenerate the vector figures.

~~~sh
python -m pip install numpy matplotlib
python calibration_demo.py
python check_values.py
python make_figures.py
~~~
