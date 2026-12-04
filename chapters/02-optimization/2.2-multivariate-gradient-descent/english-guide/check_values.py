"""Independently check the numerical values and the traces cited in the guide."""

from fractions import Fraction as F

import numpy as np

from calibration_demo import X, y, history, loss
from make_figures import COUPLED, DIAGONAL, Q, RATES, GAINS, steps_on_quadratic, speed_response


def hit_count(factor, threshold):
    """Find the first hit by exact rational comparisons."""
    if factor == 0:
        return 1
    value, updates = F(1), 0
    while value > threshold:
        value *= factor
        updates += 1
    assert factor**(updates - 1) > threshold
    return updates


def check_spectra_and_counts():
    rates = (F(1, 20), F(1, 8), F(1, 5), F(1, 4), F(3, 10))
    x_factors = (F(9, 10), F(3, 4), F(3, 5), F(1, 2), F(2, 5))
    y_factors = (F(3, 5), 0, -F(3, 5), -1, -F(7, 5))
    for eta, r_x, r_y in zip(rates, x_factors, y_factors):
        assert 1 - 2*eta == r_x and 1 - 8*eta == r_y
    for eta, r_x, r_y in zip(RATES, x_factors, y_factors):
        closed_form = [[2, 1]] + [[2*r_x**k, r_y**k] for k in range(1, 7)]
        np.testing.assert_allclose(
            steps_on_quadratic(DIAGONAL, (2, 1), eta, 6),
            np.asarray(closed_form, dtype=float), rtol=2e-14, atol=2e-15,
        )
    third_hand_update = (2 * F(4, 5)**3, F(1, 5)**3)
    assert third_hand_update == (F(128, 125), F(1, 125))
    assert (2 * 2 + 4 * (-1)) == 0  # Gradient at (1, 1/2) dot tangent (2, -1).

    np.testing.assert_allclose(Q.T @ Q, np.eye(2), rtol=0, atol=2e-15)
    np.testing.assert_allclose(Q.T @ COUPLED @ Q, DIAGONAL, rtol=0, atol=2e-15)
    initial = np.array([2., 1.])
    z = steps_on_quadratic(DIAGONAL, initial, 0.2, 6)
    e = steps_on_quadratic(COUPLED, Q @ initial, 0.2, 6)
    np.testing.assert_allclose(e, z @ Q.T, rtol=0, atol=2e-15)
    np.testing.assert_allclose(np.linalg.norm(e, axis=1), np.linalg.norm(z, axis=1),
                               rtol=0, atol=2e-15)
    e_energy = np.einsum("ki,ij,kj->k", e, COUPLED, e)
    z_energy = np.einsum("ki,ij,kj->k", z, DIAGONAL, z)
    np.testing.assert_allclose(e_energy, z_energy, rtol=0, atol=4e-15)
    assert F(32, 2) == 4**2
    threshold = F(1, 10**6)
    q = F(99, 101)
    assert (hit_count(q, threshold), hit_count(q*q, threshold)) == (691, 346)
    assert hit_count(F(0), threshold) == 1
    print("Quadratic: hand updates, paired coordinates, rotation, five rate traces.")
    print("Exact worst-case first hits at kappa=100: norm 691, loss 346.")


def check_calibration():
    # Centered slope for three points, independent of the descent loop.
    samples = [(F(0), F(1)), (F(1), F(2)), (F(2), F(4))]
    avg_u = sum(u for u, _ in samples) / len(samples)
    avg_y = sum(value for _, value in samples) / len(samples)
    w_star = sum((u - avg_u)*(value - avg_y) for u, value in samples) / sum(
        (u - avg_u)**2 for u, _ in samples
    )
    b_star = avg_y - w_star*avg_u

    def residuals(theta):
        w, b = theta
        return [w*u+b-value for u, value in samples]

    def exact_loss(theta):
        return sum(s*s for s in residuals(theta)) / (2*len(samples))

    reference = (w_star, b_star)
    assert reference == (F(3, 2), F(5, 6))
    assert residuals(reference) == [-F(1, 6), F(1, 3), -F(1, 6)]
    assert exact_loss(reference) == F(1, 36)
    assert exact_loss((F(0), F(0))) == F(7, 2)
    eigvals = np.linalg.eigvalsh(X.T @ X / y.size)
    assert abs(2/eigvals[-1] - 0.8377223398316207) < 1e-14
    assert abs(2/sum(eigvals) - 0.75) < 1e-14

    w, b = F(0), F(0)
    for k, approximate in enumerate(history):
        np.testing.assert_allclose(approximate, [float(w), float(b)], rtol=0, atol=2e-14)
        assert abs(loss(approximate) - float(exact_loss((w, b)))) < 1e-14
        if k == 1:
            assert (w, b) == (F(1), F(7, 10))
            assert exact_loss((w, b)) == F(187, 600)
        if k == 2:
            assert (w, b) == (F(129, 100), F(89, 100))
            assert exact_loss((w, b)) == F(1627, 30000)
            assert abs(residuals((w, b))[0]) < abs(residuals(reference)[0])
        s = residuals((w, b))
        w -= F(3, 10) * sum(u*error for (u, _), error in zip(samples, s)) / len(samples)
        b -= F(3, 10) * sum(s) / len(samples)

    least_squares = np.linalg.lstsq(X, y, rcond=None)[0]
    np.testing.assert_allclose(least_squares, [float(w_star), float(b_star)], rtol=0, atol=1e-14)
    print(f"Calibration: k=80 {history[80]}, J={loss(history[80]):.12f}; analytic J*=1/36.")


def check_feedback():
    for gain, multiplier in zip(GAINS, (F(3, 5), -F(3, 5), -1, -F(6, 5))):
        assert F(4, 5) - F(1, 5)*gain == multiplier
        expected = np.array([float(multiplier**k) for k in range(9)])
        np.testing.assert_allclose(speed_response(gain, 8), expected, rtol=1e-14, atol=2e-15)
    assert F(4, 5) - F(1, 5)*(-1) == 1
    assert F(4, 5) - F(1, 5)*4 == 0
    print("Speed feedback: multipliers +0.6, -0.6, -1, -1.2 and update curves checked.")


if __name__ == "__main__":
    check_spectra_and_counts()
    check_calibration()
    check_feedback()
