# 2.1 Gradient Descent Lab

*An Interactive Exploration of Convergence and Dynamical Stability*

[Chapter 02](../README.md) · [Research Chapters](../../../README.md#research-chapters) · [Mathematical foundations](mathematical-foundations.md) · [中文学习整理](study-notes-zh.md)

**Archived v1.0.0** · [GitHub Release](https://github.com/Oppenheimer-123/numerical-methods-lab/releases/tag/section-2.1-v1.0.0)

Study fixed-step gradient descent on $f(x)=\tfrac12ax^2$, with $a>0$, and use each numerical iterate to connect optimization with discrete-time control. The scalar model gives an exact answer against which to check the algorithm.

[Numerical experiments](#reproduced-experiments) · [English Interactive Article](https://oppenheimer-123.github.io/numerical-methods-lab/explorations/gradient-descent/) · [中文交互文章](https://oppenheimer-123.github.io/numerical-methods-lab/zh/explorations/gradient-descent/) · [Interactive lab (local Streamlit)](#run-the-lab-locally) · [Reproduction instructions](report/README.md#reproduce-the-experiments)

## Technical Report TR-001

*Gradient Descent from a Dynamical Systems Perspective: Convergence, Oscillation, and Stability Analysis*

**[Read the English report (PDF)](report/gradient-descent-report.pdf)** · [English LaTeX source](report/main.tex)

[LaTeX Source and Reproduction](report/README.md)

## What determines the motion?

![Actual gradient descent iterates approaching the same minimizer with monotone and oscillatory motion](figures/gradient_descent.gif)

The unique minimizer is $x^*=0$. A fixed step $\eta$ gives

$$
x_{k+1}=x_k-\eta ax_k=(1-\eta a)x_k,
\qquad
x_k=(1-\eta a)^k x_0.
$$

The sign of $r=1-\eta a$ determines whether the state crosses zero, and $q=|r|$ determines how its distance from zero changes. For a nonzero start, the state converges to the minimizer exactly when $0<\eta<2/a$. The step $\eta=1/a$ reaches zero in one update in exact arithmetic. The [full derivations](mathematical-foundations.md) prove the properties of the descent direction, the rates of state error and loss, the minimum iteration count, and the Lyapunov criterion.

## Reproduced experiments

| Experiment | Settings | Result |
| :--- | :--- | :--- |
| 01 · Dynamic behaviors | $a=2$, $x_0=2$, $\eta=0.25,0.5,0.75,1.0,1.1$ | The first states after updating are $1,0,-1,-2,-2.4$ (display rounding). The target $e_k\leq0.01$ is first hit at $k=8,1,8$ for the convergent cases. The other two remain outside the target through $k=10$. |
| 02 · Learning rate and convergence | $a=2$, sweep $\eta$ | The theoretical factor $q=\lvert1-2\eta\rvert$ reaches zero at $\eta=0.5$ and returns to one at $\eta=1$. Measured $\lvert x_1\rvert/\lvert x_0\rvert$ agrees at all 11 sampled rates. |
| 03 · Curvature and stability | $\eta=0.5$, $a=1,2,3,4,4.4,5$ | Increasing curvature at fixed step moves the iterations through the same five regimes. The transitions occur at $a=2$ and $a=4$. |
| 04 · Same loss, different dynamics | $a=2$, $x_0=2$, $\alpha=0.5$ | The $\eta=0.25$ run stays positive. The $\eta=0.75$ run alternates signs. Their recorded absolute errors and losses agree at all 11 sampled states (zero maximum difference). |
| 05 · Theory versus numerical results | $a=1$, $x_0=1$, $\varepsilon=10^{-6}$, $\eta=0.1,0.25,0.5,1,1.5,1.75,1.9$ | The predicted and recorded first-hit counts agree at $132,49,20,1,20,49,132$. |

[Five behaviors](figures/dynamic_behaviors.png) · [Contraction factor](figures/contraction_factor.png) · [Stability map](figures/stability_regions.png) · [Equal losses and state traces](figures/same_loss.png)

Experiment 05 also probes a rounding boundary. At $a=1$, $\eta=0.3$, $x_0=2$, and $\varepsilon=1.4$, the exact model of the stored inputs takes two steps and the recorded update hits the threshold in one. Lowering that tolerance by one representable float gives a first hit of two in both calculations. Raising it by one gives one in both.

[Summary with experiment parameters](results/summary.json) · [Computed iterates and theory columns](results/iteration_trace.csv) · [Tolerance comparisons](results/thresholds.csv)

## Run the lab locally

Use the repository's [app setup](../../../README.md#quick-start), open the local Streamlit page, and choose **Gradient Descent**. Set the curvature, learning rate, initial state, iteration budget, and absolute-error target. Use the replay to connect the parabola and each state update with the displayed arithmetic. The other views cover the stability map, the symmetric pair, and the theory versus experiment table.

Run these commands from the repository root on Windows.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -e ".[app]"
.\.venv\Scripts\python.exe -m streamlit run app/lab.py --server.address 127.0.0.1
.\.venv\Scripts\python.exe chapters/02-optimization/2.1-gradient-descent/run_experiments.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_gradient_descent.py
~~~

On macOS or Linux use ./.venv/bin/python in place of the Windows interpreter path. The experiment script also accepts --output-dir to write the results and figures into a separate directory.

## Algorithm and numerical limits

The [Python implementation](../../../src/numerical_lab/gradient_descent.py) computes the gradient, signed update, state, loss, and absolute error directly. The numerical trace evaluates the gradient update step by step. The analytical comparison independently evaluates the power formula. The theory classifies the exact real values represented by the stored inputs. The actual update uses binary64 arithmetic, so values close to a threshold or stability boundary can round differently. A missing first hit within the recorded horizon does not establish that the exact iteration can never reach the tolerance. Non-finite arithmetic is reported separately from theoretical stability.

The objective serves as the Lyapunov function $V$. The change $\Delta V=-\tfrac12\eta a^2(2-\eta a)x_k^2$ distinguishes strict decay from constant energy and increasing energy. For the scalar update, $|r|\le1$ gives Lyapunov stability and $|r|<1$ gives global asymptotic stability. These conclusions apply to the fixed-step scalar quadratic studied here.

## Summary

The exact multiplier predicts both the decay rate and the side of the minimizer visited at each step. Symmetric steps can therefore yield the same loss history while producing different trajectories. The experiments verify the five regimes and compare measured threshold crossings with the formula. This model makes the unit-circle stability criterion visible and provides a compact way to study floating-point effects. Its one-step optimality and exact rates rely on a single constant curvature.

## References

- Stephen Boyd and Lieven Vandenberghe, *Convex Optimization*, §§9.3 and 9.4.1. [Author-hosted textbook](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf#page=490)
- MIT OpenCourseWare, *Dynamic Systems and Control*, Chapters 13–14 on discrete-time state-space and Lyapunov stability. [Course readings](https://ocw.mit.edu/courses/6-241j-dynamic-systems-and-control-spring-2011/pages/readings/)
