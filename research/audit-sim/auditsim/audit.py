"""The audit: who gets labelled, with what probability, and the estimate that follows.

Every unit has a known, nonzero probability of being sent to the person. The
estimate of a total is the score's opinion, corrected by the labels, each
weighted up by how unlikely it was to be drawn:

    total = sum_i [ f_i + (y_i - f_i) * xi_i / pi_i ]

This is unbiased whatever the score's quality. A poor score widens the interval.
"""

from dataclasses import dataclass

import numpy as np

Z95 = 1.959964


@dataclass(frozen=True)
class Estimate:
    value: float
    se: float

    @property
    def lo(self) -> float:
        return max(0.0, self.value - Z95 * self.se)

    @property
    def hi(self) -> float:
        return min(1.0, self.value + Z95 * self.se)

    def covers(self, target: float) -> bool:
        return self.lo <= target <= self.hi


def audit_probabilities(
    uncertainty: np.ndarray, eligible: np.ndarray, budget: float, floor_mix: float = 0.3
) -> np.ndarray:
    """Probabilities proportional to uncertainty, mixed with a uniform floor.

    `budget` is the expected number of labels among the eligible units. The
    uniform share `floor_mix` keeps every probability away from zero.
    """
    pi = np.zeros(uncertainty.shape[0])
    n = int(eligible.sum())
    if n == 0 or budget <= 0:
        return pi
    budget = min(budget, n)
    uniform = budget / n
    u = np.where(eligible, uncertainty, 0.0)
    scale = budget / u.sum() if u.sum() > 0 else 0.0
    for _ in range(50):  # rescale so that clipping at 1 still meets the budget
        adaptive = np.minimum(1.0, scale * u)
        got = adaptive[eligible].sum()
        if got <= 0 or abs(got - budget) < 1e-6 or np.all(adaptive[eligible] >= 1.0):
            break
        scale *= budget / got
    else:
        adaptive = np.minimum(1.0, scale * u)
    mixed = (1 - floor_mix) * adaptive + floor_mix * uniform
    pi[eligible] = np.minimum(1.0, mixed[eligible])
    return pi


def ratio(
    num_y: np.ndarray,
    num_f: np.ndarray,
    den_y: np.ndarray | None,
    den_f: np.ndarray | None,
    drawn: np.ndarray,
    pi: np.ndarray,
    den_known: float | None = None,
) -> Estimate:
    """Estimate (total of num) / (total of den) from an audit.

    `drawn` marks labelled units and `pi` their probability of being drawn (1 for
    units labelled with certainty). Labels are read only where `drawn` is true.
    If the denominator needs no labels, pass its total as `den_known`.
    """
    k = np.flatnonzero(drawn)
    w = 1.0 / pi[k]
    num_res = num_y[k] - num_f[k]
    num_total = num_f.sum() + (num_res * w).sum()
    if den_known is None:
        den_res = den_y[k] - den_f[k]
        den_total = den_f.sum() + (den_res * w).sum()
    else:
        den_res = np.zeros(k.shape[0])
        den_total = den_known
    if den_total <= 0:
        return Estimate(float("nan"), float("nan"))
    r = num_total / den_total
    e = num_res - r * den_res
    # design-based variance for independent draws with unequal probabilities
    var = (e**2 * (1 - pi[k]) * w**2).sum()
    return Estimate(float(r), float(np.sqrt(var) / den_total))
