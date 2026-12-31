"""The group design: checkers sort units into groups, labels measure each group.

Every unit is put in one group by a rule fixed before any label is seen. The
rule reads only what is known for every unit: whether the asset gives a value,
and how many checkers failed it. A simple random sample is labelled in each
group. Each group's make-up gets a Dirichlet posterior with a Jeffreys prior,
and accuracy and recall follow by filling in the unlabelled units from it.

The checkers never enter the estimate. They decide only how alike the units in
a group are, and so how wide the ranges come out.
"""

from dataclasses import dataclass

import numpy as np

from .world import World

FAIL_BINS = (0, 1, 3)  # lower edges: no checker fails, one or two, three or more
PRIOR = 0.5  # Jeffreys
DRAWS = 2000


@dataclass(frozen=True)
class Interval:
    value: float  # posterior median
    lo: float
    hi: float

    def covers(self, target: float) -> bool:
        return self.lo <= target <= self.hi


def fails(world: World) -> np.ndarray:
    """Number of checkers that failed the unit: the agents, the diverse agent, the rule."""
    return (
        (1 - world.agents).sum(axis=1) + (1 - world.diverse) + np.where(world.given, world.rule, 0)
    )


def by_checkers(world: World, bins: tuple[int, ...] = FAIL_BINS) -> np.ndarray:
    """Group index per unit: given or empty, crossed with the fail bin."""
    level = np.searchsorted(bins, fails(world), side="right") - 1
    return np.where(world.given, 0, len(bins)) + level


def by_given_only(world: World) -> np.ndarray:
    """The comparison with no checkers: two groups, given and empty."""
    return np.where(world.given, 0, 1)


def allocate(sizes: np.ndarray, budget: int, minimum: int, equal: bool = False) -> np.ndarray:
    """Labels per group: in proportion to size with a minimum, or equal shares."""
    present = sizes > 0
    budget = min(budget, int(sizes.sum()))
    if equal:
        want = np.where(present, budget / present.sum(), 0.0)
    else:
        floor = np.minimum(sizes, minimum) * present
        spare = max(0, budget - floor.sum())
        want = floor + spare * sizes / sizes.sum()
    n = np.minimum(sizes, np.floor(want)).astype(int)
    order = np.argsort(-(want - np.floor(want)))
    for g in order:  # hand out what rounding left over
        if n.sum() >= budget:
            break
        if n[g] < sizes[g]:
            n[g] += 1
    return n


def estimate(
    world: World,
    group: np.ndarray,
    labels: int,
    rng: np.random.Generator,
    minimum: int = 5,
    equal: bool = False,
    keep: tuple[int, ...] | None = None,
) -> dict[str, object]:
    """Accuracy and recall as posterior ranges.

    `keep` lists the groups of given values that stay in the asset; values in the
    other given groups are withheld. None keeps every group.
    """
    n_groups = int(group.max()) + 1
    sizes = np.bincount(group, minlength=n_groups)
    n_h = allocate(sizes, labels, minimum, equal)
    right_kept = np.zeros(DRAWS)
    right_all = np.zeros(DRAWS)
    exists = np.zeros(DRAWS)
    given_kept = 0
    for g in range(n_groups):
        members = np.flatnonzero(group == g)
        if members.size == 0:
            continue
        drawn = rng.choice(members, size=n_h[g], replace=False)
        rest = members.size - n_h[g]
        is_given = bool(world.given[members[0]])
        h_right = world.human_right[drawn].sum()
        h_exists = world.human_exists[drawn].sum()
        # labelled counts: right, a true value exists but the asset lacks it, none exists
        counts = np.array([h_right, h_exists - h_right, n_h[g] - h_exists])
        share = rng.dirichlet(counts + PRIOR, size=DRAWS)
        fill = rng.multinomial(rest, share)
        r = counts[0] + fill[:, 0]
        lacking = counts[1] + fill[:, 1]
        right_all += r
        exists += r + lacking
        if is_given and (keep is None or g in keep):
            right_kept += r
            given_kept += members.size
    out: dict[str, object] = {"labels": int(n_h.sum()), "smallest": int(n_h[sizes > 0].min())}
    for name, sample in (("accuracy", right_kept / given_kept), ("recall", right_kept / exists)):
        lo, mid, hi = np.quantile(sample, [0.025, 0.5, 0.975])
        out[name] = Interval(float(mid), float(lo), float(hi))
    return out


def kept_truth(world: World, group: np.ndarray, keep: tuple[int, ...]) -> dict[str, float]:
    """Accuracy and recall of the kept values, as the person would label every unit."""
    kept = world.given & np.isin(group, keep)
    right = (world.human_right * kept).sum()
    return {
        "accuracy": float(right / kept.sum()),
        "recall": float(right / world.human_exists.sum()),
    }


GROUPINGS = (FAIL_BINS, (0, 1), None)  # finest first; None is given or empty only


def planned(world: World, labels: int, at_least: int = 12) -> np.ndarray:
    """The finest grouping that gives every group `at_least` labels in proportion.

    It reads group sizes and the budget, never a label, so it is fixed in advance.
    """
    for bins in GROUPINGS:
        group = by_given_only(world) if bins is None else by_checkers(world, bins)
        sizes = np.bincount(group)
        if (labels * sizes[sizes > 0] / sizes.sum()).min() >= at_least:
            return group
    return by_given_only(world)
