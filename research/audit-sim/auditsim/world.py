"""A synthetic asset with known truth, checkers that fail together, and a fallible person.

A unit is the thing the asset is about. For each unit a true value may or may not
exist, and the asset either gives a value or gives nothing. That makes four cases:

    value given, right        value given, wrong
    nothing given, rightly    nothing given, but a true value exists (a miss)

Checkers report pass or fail on "the asset is correct for this unit". The agent
family shares a blind spot with the builder: on some incorrect units every agent
in the family passes together. That is the planted correlation.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Scenario:
    name: str = "base"
    n_units: int = 20_000
    p_exists: float = 0.9  # a true value exists for the unit
    p_hard: float = 0.2  # the unit is hard for the builder
    # builder, when a true value exists: P(right value), by easy / hard
    builder_right: tuple[float, float] = (0.80, 0.45)
    # of the builder's failures on units with a true value, the share that are a
    # wrong value (the rest are misses: nothing given)
    wrong_share: float = 0.25
    # builder, when no true value exists: P(gives a value anyway), by easy / hard
    builder_spurious: tuple[float, float] = (0.05, 0.25)
    # the agent family
    n_agents: int = 5
    agent_sens: float = 0.95  # P(pass | asset correct)
    agent_spec: float = 0.80  # P(fail | wrong value given)
    agent_spec_miss: float = 0.60  # P(fail | miss)
    # P(every family agent passes together | asset incorrect): the shared blind spot
    shared_blind: float = 0.0
    # an agent given different evidence: joins the shared failure with this probability
    diverse_joins: float = 0.3
    # a rule check on given values, independent of the agents
    rule_hit: float = 0.35  # P(fires | wrong value given)
    rule_false: float = 0.02  # P(fires | right value given)
    # the person
    human_misread: float = 0.02  # reads a different value from a correct one
    human_overlook: float = 0.08  # says "no value" when one exists and the asset gave nothing
    human_invent: float = 0.01  # says a value exists when none does


@dataclass(frozen=True)
class World:
    scenario: Scenario
    exists: np.ndarray  # a true value exists
    given: np.ndarray  # the asset gives a value
    right: np.ndarray  # the asset's value is right
    agents: np.ndarray  # (n_units, n_agents) verdicts, 1 = pass
    diverse: np.ndarray  # verdict of the agent with different evidence
    rule: np.ndarray  # 1 = the rule check fired
    human_right: np.ndarray  # the person's label implies the asset's value is right
    human_exists: np.ndarray  # the person's label says a true value exists

    @property
    def n(self) -> int:
        return self.exists.shape[0]

    def truth(self) -> dict[str, float]:
        return rates(self.right, self.exists, self.given)

    def human_truth(self) -> dict[str, float]:
        """What the method would report if the person labelled every unit."""
        return rates(self.human_right, self.human_exists, self.given)


def rates(right: np.ndarray, exists: np.ndarray, given: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": float(right.sum() / given.sum()),
        "recall": float(right.sum() / exists.sum()),
    }


def make_world(scenario: Scenario, rng: np.random.Generator) -> World:
    s = scenario
    n = s.n_units
    exists = rng.random(n) < s.p_exists
    hard = (rng.random(n) < s.p_hard).astype(int)

    p_right = np.asarray(s.builder_right)[hard]
    p_spurious = np.asarray(s.builder_spurious)[hard]
    u = rng.random(n)
    right = exists & (u < p_right)
    failed = exists & ~right
    wrong_value = failed & (rng.random(n) < s.wrong_share)
    spurious = ~exists & (u < p_spurious)
    given = right | wrong_value | spurious
    correct = right | (~exists & ~given)
    miss = exists & ~given

    # probability that an agent, acting alone, passes the unit
    p_pass = np.where(
        correct, s.agent_sens, np.where(miss, 1 - s.agent_spec_miss, 1 - s.agent_spec)
    )
    shared = ~correct & (rng.random(n) < s.shared_blind)
    agents = (rng.random((n, s.n_agents)) < p_pass[:, None]) | shared[:, None]
    joins = shared & (rng.random(n) < s.diverse_joins)
    diverse = (rng.random(n) < p_pass) | joins

    p_rule = np.where(given & ~right, s.rule_hit, np.where(right, s.rule_false, 0.0))
    rule = rng.random(n) < p_rule

    # the person labels the true value blind; code compares it with the asset
    overlook = exists & ~given & (rng.random(n) < s.human_overlook)
    invent = ~exists & (rng.random(n) < s.human_invent)
    human_exists = (exists & ~overlook) | invent
    human_right = right & (rng.random(n) >= s.human_misread)

    return World(
        scenario=s,
        exists=exists,
        given=given,
        right=right,
        agents=agents.astype(float),
        diverse=diverse.astype(float),
        rule=rule.astype(float),
        human_right=human_right.astype(float),
        human_exists=human_exists.astype(float),
    )
