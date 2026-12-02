# QEB V1.0 theory

[Section 1.4](README.md) · [中文理论笔记](theory_zh.md) · [Literature review](references.md)

Quadratic Enclosure–Bisection (QEB) is the working name for the method studied here. The purpose is to locate one zero of a real scalar function by shrinking a sign-changing interval. The arguments on this page use exact real arithmetic unless stated otherwise.

## 1. The frozen update

Start with $I_0=[a_0,b_0]$, $a_0<b_0$, and $f$ continuous on $I_0$. Return an endpoint if it is a zero. Otherwise require opposite signs at the endpoints. Compare signs separately in software to avoid overflow, underflow, and signed-zero artifacts from multiplying function values.

Let $I_n=[a_n,b_n]$, $w_n=b_n-a_n$, $c_n=(a_n+b_n)/2$, and $r_n=w_n/2$. Return $c_n$ if its function value is exactly zero. Otherwise keep the sign-changing half $H_n=[u_n,v_n]$. The bisection is performed **before** any quadratic calculation.

For acceleration, require $f\in C^1(H_n)$, with one-sided derivatives allowed at endpoints, and a valid bound $L_n\ge0$ such that

$$
|f'(x)-f'(y)|\le L_n|x-y|\qquad (x,y\in H_n).
$$

The center $c_n$ is an endpoint of $H_n$. The derivative used is the one corresponding to that retained half. An unavailable derivative or bound leaves $I_{n+1}=H_n$. For twice continuously differentiable functions, an analytic upper bound for $\sup_{H_n}|f''|$ suffices. Taking a maximum over a finite sample of $f''$ alone provides no such guarantee.

With $d_n=f'(c_n)$ and $z=x-c_n$, define

$$
q_\pm(z)=f(c_n)+d_n z\pm\tfrac12L_nz^2.
$$

The candidate set is

$$
S_n=\{x\in H_n:q_-(x-c_n)\le0\le q_+(x-c_n)\}.
$$

The accelerated interval is **the closed hull of the full intersection** $I_{n+1}=[\min S_n,\max S_n]$. The original half $H_n$ remains available if the intersection cannot be computed reliably. A valid derivative value of zero is allowed in the two quadratic inequalities. It removes the linear term without introducing division by that derivative.

## 2. Why the enclosure holds

Set $z=x-c_n$. Integrating the change in the derivative over the segment from $c_n$ to $x$ gives

$$
\begin{aligned}
f(x)-f(c_n)-d_nz
 &= z\int_0^1\left(f'(c_n+sz)-f'(c_n)\right)\,ds,\\
\big|f(x)-f(c_n)-d_nz\big|
 &\le |z|\int_0^1 L_ns|z|\,ds=\tfrac12L_nz^2 .
\end{aligned}
$$

Thus $q_-(z)\le f(x)\le q_+(z)$ on $H_n$. Every zero in $H_n$ belongs to $S_n$. The intermediate value theorem gives at least one such zero, and continuity of the quadratics makes $S_n$ a compact subset of $H_n$. Its extrema exist, including when it contains several components or isolated points.

The feasible set can be disconnected even for a legitimate sign-changing half. In local coordinates $0\le z\le3$, take $f(c+z)=1-3z+z^2/2$ and the valid bound $L=2$. The constraints give
$[(\sqrt{13}-3)/2,(3-\sqrt5)/2]\cup[(3+\sqrt5)/2,3]$.
Both components enter the hull. If the right endpoint is instead $(3+\sqrt5)/2$, the second component is an isolated feasible point. A feasible point only satisfies the enclosure test and can have nonzero $f$.

## 3. The global guarantee and the local rate

### Signs and root retention

Both endpoints of $H_n$ have opposite signs. Its portions cut off by the hull contain no zeros. Consequently, by continuity, a new nonzero left endpoint has the sign of the old left endpoint of $H_n$, and likewise on the right. Thus the new endpoints have opposite signs unless an endpoint is a zero, in which case the method may return that zero. Preservation of all zeros applies **within the kept half and before a terminal selection**. A midpoint bisection can intentionally discard zeros in the other half.

### Width and worst-case count

Every accepted interval satisfies $I_{n+1}\subseteq H_n\subseteq I_n$, and $w_{n+1}\le w_n/2$. Thus $w_n\le 2^{-n}w_0$. If the process continues indefinitely, the nested closed intervals shrink to one point $x^*$. Each contains a zero, so continuity gives $f(x^*)=0$. The exact midpoint has $|c_n-x^*|\le w_n/2$.

The primary stopping rule is $w_n\le2\varepsilon$. The upper bound for the number of outer updates, excluding initial endpoint evaluations, is

$$
N_{\max}=\max\left(0,\left\lceil\log_2\frac{w_0}{2\varepsilon}\right\rceil\right).
$$

This does not bound function or derivative calls by the bisection counts. Checking new endpoints, obtaining bounds, and solving the inequalities add work.

### Quadratic width estimate

Assume the limit is a simple root, $f'$ is Lipschitz in a fixed neighborhood of it, the used upper bounds eventually satisfy $L_n\le\overline L$, and accelerated steps are taken throughout the tail of the sequence. Continuity gives $|d_n|\ge m>0$ on that tail.

For $x,y\in S_n$, subtract their two affine expressions and apply the remainder bounds:

$$
|d_n|\,|x-y|
\le \tfrac12L_n\left((x-c_n)^2+(y-c_n)^2\right)
\le L_nr_n^2 .
$$

Taking the extrema yields $w_{n+1}\le(\overline L/(4m))w_n^2$. This provides an $O(w_n^2)$ bound on the next **interval width**. A nonzero limiting constant for the width ratio or a specific asymptotic order for the midpoint error needs additional information. At an odd multiple root a bracket can exist, while the assumption $m>0$ fails. An even-multiplicity root alone usually lacks a sign-changing bracket. For $f(x)=x+x|x|^{1/2}$, $f'(x)=1+\tfrac32\sqrt{|x|}$ is continuous at zero, but its difference quotient against $f'(0)$ is unbounded there. A half containing zero therefore cannot use a finite Lipschitz bound for that derivative.

## 4. The exact first-step benchmark

For $f(x)=x^2-2$ on $[1,2]$, $c=3/2$, $f(c)=1/4$, $d=3$, and $L=2$. Bisection keeps $[1,3/2]$. In the reflected coordinate $t=3/2-x\in[0,1/2]$, the constraints are

$$
\tfrac14-3t-t^2\le0,\qquad \tfrac14-3t+t^2\ge0.
$$

Their intersection is $[(\sqrt{10}-3)/2,(3-\sqrt{8})/2]$. Reflection yields $[\sqrt2,\ 3-\sqrt{10}/2]$, of width $0.004647607542715285\ldots$. That is a $99.53523924572847\ldots\%$ reduction from the initial width 1. The true root is at the **lower boundary**, which is a direct test of the rounding policy.

| One outer step | How the range is formed | Width |
|---|---|---:|
| Standard bisection | $[1,3/2]$ | $1/2$ |
| Classical interval Newton | $[1,2]\cap(3/2-(1/4)/[2,4])=[11/8,23/16]$ | $1/16$ |
| Symmetric average-slope enclosure | $[1,3/2]\cap(3/2-(1/4)/[5/2,7/2])=[7/5,10/7]$ | $1/35$ |
| QEB V1.0 | $[\sqrt2,3-\sqrt{10}/2]$ | $0.004647607542715285\ldots$ |

For the average-slope comparison, the fundamental theorem of calculus gives the secant slope $s(z)=(f(c+z)-f(c))/z$, with $|s(z)-d|\le L|z|/2$. Replacing $|z|$ by $r$ yields the symmetric interval $[d-Lr/2,d+Lr/2]$. When this interval excludes zero, it can be used as a divisor in the interval update. The table defines this comparison explicitly since the previous average-slope implementation was not supplied. Under the same half, center, and bound, QEB retains the pointwise $|z|$ dependence and its feasible hull is contained in the symmetric average-slope enclosure. The comparison concerns interval width for a step, while overall time and callback costs depend on the implementation and the problem.

## 5. Numerical scope and checks

- Solve the closed quadratic inequalities in local coordinates. A linear or constant constraint ($L=0$), a repeated quadratic root, an isolated feasible point, and an unconnected intersection have distinct set operations. Empty output on a valid bracket indicates an unresolved numerical or input issue and triggers fallback to the retained half.
- In binary64, rounding can affect $f(c)$, $f'(c)$, and $L$ as well as the roots of the quadratic constraints. Expanding computed endpoints outward protects only the stages for which directional rounding is justified. It cannot recover a misclassified sign or make a supplied $L$ valid. An observed sign change with reliable signs guarantees at least one root, but does not by itself check that every root in the old half has survived.
- A floating-point evaluation of zero may be a rounded zero. The residual $|f(\hat x)|$ generally does not control position error without an independent lower bound on the slope near the target. For a rounded representative of a verified interval $[\ell,h]$, a conservative position bound is $\max(\hat x-\ell,h-\hat x)$, rounded upward if reported in floating point. It equals half the width for the exact midpoint.
- Certification requires rigorous function and derivative evaluations, a defensible mathematical $L$, containment through interval or exact arithmetic, and verified stopping data. High precision and independent reference comparisons are diagnostics. Their presence alone does not certify the general float solver.
- Multiplying $f$ by a nonzero scalar $s$ preserves the exact feasible set when $d$ is also multiplied by $s$ and $L$ by $|s|$. In binary64, the choice of scale can still affect rounded values and the behavior of baseline residual tests.


### Certified polynomial path

The polynomial-specific solver `qeb_polynomial` takes integer or rational coefficients, endpoints, and tolerance. Evaluations and signs use exact rational arithmetic. If $f''(x)=\sum_j b_jx^j$ and $R=\max(|u_n|,|v_n|)$, the bound used on $H_n=[u_n,v_n]$ is

$$
L_n=\sum_j |b_j|R^j\ge \sup_{x\in H_n}|f''(x)|.
$$

For a positive discriminant the implementation encloses the square root with rational dyadic bounds using an integer square root. It derives outward root bounds for each quadratic and intersects the resulting closed component covers. An intersection of covers still contains the exact intersection. A non-singleton hull is rounded outward to a rational dyadic endpoint grid and clipped to $H_n$. The exact endpoint signs are checked before acceptance. This gives a computable superset of the ideal hull, so through accepted acceleration the implemented interval still preserves every root of the retained half and has width at most that of the half. The position tolerance and midpoint error bound are checked in rational arithmetic. This path covers rational polynomials and does not use black-box evaluations of general functions. [Certified polynomial solver](../../../src/root_finding/qeb_certified.py)

