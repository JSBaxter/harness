"""The methods compared, each run once on one world with one label budget."""

import numpy as np

from .audit import Estimate, audit_probabilities, ratio
from .score import fit_scores
from .world import World

KEEP = (1.0, 0.9, 0.75)  # share of given values kept, by score, for the curve


def pilot_size(labels: int) -> int:
    return int(min(200, max(40, round(0.4 * labels))))


def votes_only(world: World) -> dict[str, float]:
    """No labels: take the agents' majority verdict as the truth."""
    passed = world.agents.mean(axis=1) > 0.5
    given = world.given
    right = given & passed
    exists = right | (given & ~passed) | (~given & ~passed)
    return {"accuracy": right.sum() / given.sum(), "recall": right.sum() / exists.sum()}


def labels_only(world: World, labels: int, rng: np.random.Generator) -> dict[str, Estimate]:
    """Uniform random labels and nothing else: the classical estimate."""
    n = world.n
    pi = np.full(n, labels / n)
    drawn = rng.random(n) < pi
    zero = np.zeros(n)
    given = world.given.astype(float)
    return {
        "accuracy": ratio(world.human_right, zero, given, zero, drawn, pi),
        "recall": ratio(world.human_right, zero, world.human_exists, zero, drawn, pi),
        "labels": int(drawn.sum()),
    }


def audited(
    world: World, labels: int, rng: np.random.Generator, adaptive: bool
) -> dict[str, object]:
    """Pilot labels fit the score; the audit of the rest corrects it.

    With `adaptive` the audit favours units whose label is least predictable.
    Without it every remaining unit is equally likely to be drawn.
    """
    n = world.n
    m = pilot_size(labels)
    pilot = np.zeros(n, dtype=bool)
    pilot[rng.choice(n, size=m, replace=False)] = True
    f_right, f_exists = fit_scores(world, pilot)

    rest = ~pilot
    if adaptive:
        uncertainty = np.sqrt(f_right * (1 - f_right) + f_exists * (1 - f_exists))
    else:
        uncertainty = np.ones(n)
    pi = audit_probabilities(uncertainty, rest, labels - m)
    drawn = (rng.random(n) < pi) | pilot
    pi = np.where(pilot, 1.0, pi)

    given = world.given
    out: dict[str, object] = {
        "accuracy": ratio(world.human_right, f_right, None, None, drawn, pi, den_known=given.sum()),
        "recall": ratio(world.human_right, f_right, world.human_exists, f_exists, drawn, pi),
        "score_only": {
            "accuracy": f_right.sum() / given.sum(),
            "recall": f_right.sum() / f_exists.sum(),
        },
        "labels": int(drawn.sum()),
    }

    # the curve: keep the best-scored share of given values, measure what is kept
    curve = {}
    for keep in KEEP:
        cut = np.quantile(f_right[given], 1 - keep) if keep < 1 else -np.inf
        kept = (given & (f_right >= cut)).astype(float)
        target = {
            "accuracy": (kept * world.human_right).sum() / kept.sum(),
            "recall": (kept * world.human_right).sum() / world.human_exists.sum(),
        }
        est = {
            "accuracy": ratio(
                kept * world.human_right,
                kept * f_right,
                None,
                None,
                drawn,
                pi,
                den_known=kept.sum(),
            ),
            "recall": ratio(
                kept * world.human_right, kept * f_right, world.human_exists, f_exists, drawn, pi
            ),
        }
        curve[keep] = (est, target)
    out["curve"] = curve
    return out
