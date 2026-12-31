import numpy as np

from auditsim.audit import audit_probabilities, ratio
from auditsim.methods import audited, labels_only
from auditsim.world import Scenario, make_world

SMALL = Scenario(n_units=4000, shared_blind=0.5)


def test_world_is_reproducible_and_consistent():
    a = make_world(SMALL, np.random.default_rng(1))
    b = make_world(SMALL, np.random.default_rng(1))
    assert np.array_equal(a.agents, b.agents)
    assert not (a.right & ~a.given).any()  # a right value is a given value
    assert not (a.right & ~a.exists).any()  # and a true value exists for it
    assert 0.8 < a.truth()["accuracy"] < 0.97
    assert 0.6 < a.truth()["recall"] < 0.85


def test_shared_blind_spot_makes_agents_agree_on_errors():
    apart = make_world(Scenario(n_units=20000), np.random.default_rng(2))
    together = make_world(Scenario(n_units=20000, shared_blind=0.8), np.random.default_rng(2))

    def unanimous_pass_on_errors(w):
        wrong = ~(w.right | (~w.exists & ~w.given))
        return w.agents[wrong].min(axis=1).mean()

    assert unanimous_pass_on_errors(together) > unanimous_pass_on_errors(apart) + 0.5


def test_probabilities_meet_budget_and_stay_positive():
    rng = np.random.default_rng(3)
    u = rng.random(1000)
    eligible = rng.random(1000) < 0.9
    pi = audit_probabilities(u, eligible, budget=120)
    assert abs(pi.sum() - 120) < 1.0
    assert (pi[eligible] > 0).all() and (pi <= 1).all()
    assert (pi[~eligible] == 0).all()


def test_estimate_is_unbiased_even_with_a_useless_score():
    rng = np.random.default_rng(4)
    n = 3000
    y = (rng.random(n) < 0.3).astype(float)
    f = rng.random(n)  # a score unrelated to the labels
    pi = np.full(n, 0.1)
    values = []
    for _ in range(400):
        drawn = rng.random(n) < pi
        values.append(ratio(y, f, None, None, drawn, pi, den_known=n).value)
    assert abs(np.mean(values) - y.mean()) < 0.01


def test_intervals_cover_under_a_shared_blind_spot():
    rng = np.random.default_rng(5)
    hits = {"accuracy": [], "recall": []}
    for _ in range(120):
        world = make_world(SMALL, rng)
        target = world.human_truth()
        res = audited(world, 600, rng, adaptive=True)
        for metric, seen in hits.items():
            seen.append(res[metric].covers(target[metric]))
    assert np.mean(hits["accuracy"]) > 0.88
    assert np.mean(hits["recall"]) > 0.88


def test_labels_only_baseline_runs():
    rng = np.random.default_rng(6)
    world = make_world(SMALL, rng)
    res = labels_only(world, 300, rng)
    assert 0 < res["accuracy"].value < 1 and res["accuracy"].se > 0


def test_allocation_spends_the_budget_and_respects_group_sizes():
    from auditsim.groups import allocate

    sizes = np.array([900, 80, 0, 15, 5])
    n = allocate(sizes, 100, minimum=5)
    assert n.sum() == 100
    assert np.all(n <= sizes)
    assert np.all(n[sizes > 0] >= 5)


def test_planned_grouping_gets_coarser_when_labels_are_few():
    from auditsim.groups import planned

    world = make_world(Scenario(n_units=5000), np.random.default_rng(3))
    few, many = planned(world, 50), planned(world, 1600)
    assert few.max() + 1 == 2
    assert many.max() + 1 > few.max() + 1


def test_group_ranges_cover_the_persons_value_about_as_often_as_claimed():
    from auditsim.groups import estimate, planned

    rng = np.random.default_rng(11)
    scenario = Scenario(n_units=4000, shared_blind=0.5)
    hits = []
    for _ in range(120):
        world = make_world(scenario, rng)
        target = world.human_truth()
        res = estimate(world, planned(world, 300), 300, rng, minimum=0)
        hits.append(res["accuracy"].covers(target["accuracy"]))
        hits.append(res["recall"].covers(target["recall"]))
    assert 0.88 <= np.mean(hits) <= 1.0
