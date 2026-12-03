# Mathematical Foundations

[Section 2.1 overview](README.md) · [中文学习整理](study-notes-zh.md)

The model is $f(x)=\tfrac12 a x^2$ with $a>0$, $x\in\mathbb R$, and a fixed step $\eta\geq0$. The derivations use exact real arithmetic. The experiment compares them with a separate floating-point recurrence.

## Directional derivatives and steepest descent

Let $F:\mathbb R^n\to\mathbb R$ be differentiable at $z$. Its gradient $\nabla F(z)$ is the vector of partial derivatives. For a unit vector $d$, the directional derivative gives the first-order rate of change along $d$.

$$
D_d F(z)=\lim_{t\to0}\frac{F(z+td)-F(z)}{t}
=\langle\nabla F(z),d\rangle.
$$

The last equality follows by expanding $F(z+td)=F(z)+t\langle\nabla F(z),d\rangle+o(|t|)$. Write $g=\nabla F(z)$. By Cauchy–Schwarz, every unit vector satisfies $\langle g,d\rangle\geq-\|g\|_2$. If $g\neq0$, the unit vector $d=-g/\|g\|_2$ attains the lower bound. Equality requires $d$ to point opposite to $g$, so this is the local steepest descent direction among Euclidean unit directions. When $g=0$, every directional derivative is zero and the first-order argument selects no direction.

Absorbing the normalization into the step length gives the gradient update $z_+=z-\eta g$. Taylor expansion with $g$ fixed at the current state gives

$$
F(z-\eta g)=F(z)-\eta\|g\|_2^2+o(\eta)
\qquad(\eta\downarrow0).
$$

If $g\neq0$, the error is smaller in magnitude than $\tfrac12\eta\|g\|_2^2$ for sufficiently small $\eta>0$, so the objective strictly decreases for those steps. The expansion is local. A large step in the same direction can cross the minimizer and increase the loss. In this lab $n=1$ and the gradient is the ordinary derivative.

## Scalar quadratic and exact trajectory

For $u\neq v$ and $0<t<1$,

$$
t f(u)+(1-t)f(v)-f(tu+(1-t)v)=\tfrac12 a t(1-t)(u-v)^2>0.
$$

This proves strict convexity. Also $f(x)\geq0=f(0)$ with equality only at $x=0$, hence $x^*=0$ is the unique global minimizer and $f^*=0$.

Differentiating gives $f'(x)=ax$. Therefore the fixed-step rule becomes

$$
x_{k+1}=x_k-\eta f'(x_k)=(1-\eta a)x_k=r x_k,
\qquad r=1-\eta a.
$$

Let $q=|r|$. To obtain the trajectory, use $r^0=1$ and the initial value $x_0$ as the base case. If $x_k=r^k x_0$, then $x_{k+1}=r(r^k x_0)=r^{k+1}x_0$. Induction yields

$$
x_k=r^k x_0\qquad(k=0,1,2,\ldots).
$$

## Five dynamics and convergence

Assume $x_0\neq0$. When $q<1$, the absolute state $q^k|x_0|$ tends to zero. At $q=1$, the absolute state stays at the nonzero value $|x_0|$. When $q>1$, it is unbounded. Consequently convergence to the minimizer is equivalent to

$$
|1-\eta a|<1
\iff -1<1-\eta a<1
\iff 0<\eta a<2
\iff 0<\eta<\frac{2}{a}.
$$

The sign of $r$ determines whether nonzero states keep their sign or alternate. The magnitude $q$ determines what happens to their distance from zero.

| Step range | Multiplier | Behavior for $x_0\neq0$ |
| :--- | :--- | :--- |
| $0<\eta<1/a$ | $0<r<1$ | Monotone convergence on one side of zero |
| $\eta=1/a$ | $r=0$ | One-step convergence |
| $1/a<\eta<2/a$ | $-1<r<0$ | Oscillatory convergence |
| $\eta=2/a$ | $r=-1$ | Sustained alternation between $x_0$ and $-x_0$ |
| $\eta>2/a$ | $r<-1$ | Oscillatory divergence |

If $\eta=0$, then $r=1$ and every state stays at its initial value. If $x_0=0$, the state stays at the minimizer for any allowed step. A trajectory started exactly at the equilibrium reveals nothing about its response to perturbations.

## Rates, optimal step, and iteration count

The absolute state error is $e_k=|x_k-x^*|=|x_k|$. Substituting the exact trajectory gives

$$
e_k=|r^k x_0|=q^k e_0,
\qquad
f(x_k)-f^*=\tfrac12 a(r^k x_0)^2=q^{2k} f(x_0).
$$

Thus the state error and loss contract by different factors, $q$ and $q^2$ per step, whenever $0<q<1$. The nonnegative function $q(\eta)=|1-\eta a|$ has its unique minimum of zero at $\eta^*=1/a$. This step sends any nonzero initial state to the minimizer in one update in exact arithmetic.

For $0<q<1$ and $0<\varepsilon<e_0$, attaining the target means $q^k\leq\varepsilon/e_0$. Both sides are positive. Taking natural logarithms gives $k\log q\leq\log(\varepsilon/e_0)$. Dividing by the negative number $\log q$ reverses the inequality. The least integer meeting it is

$$
N=\left\lceil\frac{\log(\varepsilon/e_0)}{\log q}\right\rceil.
$$

If $e_0\leq\varepsilon$, the first hit is $N=0$. If $e_0>\varepsilon$ and $q=0$, the first hit is $N=1$. If $e_0>\varepsilon$ and $q\geq1$, there is no finite hit. These are statements about exact trajectories. The first floating-point hit is counted over the recorded horizon. A step near the tolerance can fall on a different side of the threshold because its update is rounded.

## Same loss, different dynamics

For any $0<\alpha<1$, let $\eta_1=(1-\alpha)/a$ and $\eta_2=(1+\alpha)/a$. Then

$$
r_1=1-a\eta_1=\alpha,\qquad
r_2=1-a\eta_2=-\alpha.
$$

Applying the trajectory formula to the same $x_0$ gives

$$
x_k^{(1)}=\alpha^k x_0,\qquad
x_k^{(2)}=(-\alpha)^k x_0.
$$

Taking magnitudes removes the factor $(-1)^k$. Therefore the absolute errors agree at every iteration and, because the loss is proportional to $x^2$, the losses agree as well.

$$
|x_k^{(1)}|=|x_k^{(2)}|=\alpha^k|x_0|,\qquad
f(x_k^{(1)})=f(x_k^{(2)})=\alpha^{2k}f(x_0).
$$

For $x_0\neq0$, the first trajectory approaches zero on its starting side and the second crosses zero at each update. The loss records the distance from zero but discards the side. In floating point, a rounded pair of steps may give slightly different loss or error values even though the exact symmetric construction gives equality.

## Discrete-time stability and the Lyapunov proof

The recurrence $x_{k+1}=r x_k$ is an autonomous, discrete-time scalar linear system. Here $r$ is the only state multiplier and $0$ is an equilibrium. Lyapunov stability means every bound $\varepsilon>0$ on the desired state magnitude can be maintained for all $k$ by choosing the initial magnitude below a suitable $\delta>0$.

- If $q\leq1$, then $|x_k|=q^k|x_0|\leq |x_0|$ for every $k$. Given any $\varepsilon>0$, take $\delta=\varepsilon$. This proves stability.
- If $q>1$, fix $\varepsilon=1$. For every $\delta>0$, choose a nonzero $x_0$ with $|x_0|<\min(\delta,1)$. Its magnitude eventually exceeds $\varepsilon$ since $q^k$ tends to infinity. Thus the equilibrium is unstable.

Global asymptotic stability also requires attraction from every initial state. If $q<1$, stability was just proved and $q^k|x_0|\to0$ for all $x_0$. At $q=1$, every nonzero start retains its original magnitude, so the equilibrium is stable without being attractive. At $q>1$, it is unstable. This proves Lyapunov stability exactly for $|r|\leq1$ and global asymptotic stability exactly for $|r|<1$.

The objective also works as a Lyapunov function, $V(x)=\tfrac12 ax^2$. It is zero at the equilibrium and strictly positive elsewhere. Its one-step difference along the trajectory is

$$
\begin{aligned}
\Delta V_k
&=V(x_{k+1})-V(x_k) \\
&=\tfrac12 a\big((1-\eta a)^2-1\big)x_k^2 \\
&=-\tfrac12\eta a^2(2-\eta a)x_k^2.
\end{aligned}
$$

At a nonzero state the difference is negative for $0<\eta<2/a$, zero for $\eta=0$ or $\eta=2/a$, and positive for $\eta>2/a$. In the strictly decreasing case, the stronger identity $V(x_k)=q^{2k}V(x_0)$ gives $V(x_k)\to0$ globally and, since $a>0$, $x_k\to0$. At the two endpoints, the energy remains constant. The stationary trajectory at $\eta=0$ and the alternating trajectory at $\eta=2/a$ show why constant energy is compatible with different state dynamics.

The eigenvalue of this scalar update lies inside the unit circle exactly when the optimum is globally asymptotically stable. This is the connection to the discrete-time state-space stability criterion.

## Scope

The trajectory, exact optimal step, iteration counts, and Lyapunov calculation use the single homogeneous scalar quadratic with fixed $a>0$ and $\eta\geq0$. In other objectives the curvature can vary with the point and the update need not be a constant-multiplier system. This derivation supplies no general stability or iteration-count guarantee for nonlinear objectives.
