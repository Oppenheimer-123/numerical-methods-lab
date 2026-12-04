import numpy as np

X = np.array([[0., 1.], [1., 1.], [2., 1.]])
y = np.array([1., 2., 4.])
eta, steps = 0.3, 80
history = [np.zeros(2)]
for k in range(steps):
    theta = history[-1]
    gradient = (X.T @ (X @ theta - y)) / y.size
    history.append(theta - eta * gradient)


def loss(theta):
    return 0.5 * np.mean((X @ theta - y) ** 2)


if __name__ == "__main__":
    for k in (0, 1, 2, steps):
        print(f"k={k:2d}  theta={history[k]}  J={loss(history[k]):.12f}")
    reference = np.linalg.lstsq(X, y, rcond=None)[0]
    print(f"Least-squares reference: {reference}, J*={loss(reference):.12f}")
