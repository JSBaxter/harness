"""The score: a calibration map from checker verdicts to probabilities, fitted to labels."""

import numpy as np


def features(world) -> np.ndarray:
    g = world.given.astype(float)
    votes = world.agents.mean(axis=1)
    return np.column_stack(
        [np.ones(world.n), g, votes, world.diverse, world.rule, g * votes, g * world.diverse]
    )


def fit_logistic(x: np.ndarray, y: np.ndarray, ridge: float = 1.0, iters: int = 30) -> np.ndarray:
    """Ridge logistic regression by Newton steps. The intercept is not penalised."""
    w = np.zeros(x.shape[1])
    penalty = ridge * np.eye(x.shape[1])
    penalty[0, 0] = 0.0
    for _ in range(iters):
        p = predict(x, w)
        grad = x.T @ (p - y) + penalty @ w
        hess = (x * (p * (1 - p))[:, None]).T @ x + penalty + 1e-8 * np.eye(x.shape[1])
        step = np.linalg.solve(hess, grad)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return w


def predict(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x @ w, -30, 30)))


def fit_scores(world, labelled: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Fit P(asset value right) and P(true value exists) from the labelled units.

    Returns the two probabilities for every unit. Where the asset gave nothing
    its value cannot be right, so that probability is zero there.
    """
    x = features(world)
    given = world.given
    idx = np.flatnonzero(labelled)

    w_exists = fit_logistic(x[idx], world.human_exists[idx])
    f_exists = predict(x, w_exists)

    idx_given = idx[given[idx]]
    w_right = fit_logistic(x[idx_given], world.human_right[idx_given])
    f_right = np.where(given, predict(x, w_right), 0.0)
    return f_right, f_exists
