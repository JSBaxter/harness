"""Run the experiments and write the results as markdown.

uv run python -m auditsim.run --reps 300 --out RESULTS.md
"""

import argparse
from collections import defaultdict

import numpy as np

from .methods import KEEP, audited, labels_only, votes_only
from .world import Scenario, make_world

SCENARIOS = (
    Scenario(name="independent checkers"),
    Scenario(name="shared blind spot (half of errors fool all agents)", shared_blind=0.5),
    Scenario(
        name="severe (80% of errors fool all agents, weak rule, diverse agent mostly joins)",
        shared_blind=0.8,
        diverse_joins=0.8,
        rule_hit=0.15,
    ),
)
BUDGETS = (100, 200, 400, 800, 1600)
METRICS = ("accuracy", "recall")


class Tally:
    """Collects interval results for one method, metric and budget."""

    def __init__(self):
        self.cover_human, self.cover_real, self.width, self.err, self.labels = [], [], [], [], []

    def add(self, est, human, real, labels):
        if np.isnan(est.value):
            return
        self.cover_human.append(est.covers(human))
        self.cover_real.append(est.covers(real))
        self.width.append(est.hi - est.lo)
        self.err.append(est.value - real)
        self.labels.append(labels)

    def row(self) -> str:
        return (
            f"{np.mean(self.labels):.0f} | {np.mean(self.cover_human):.1%} | "
            f"{np.mean(self.cover_real):.1%} | {np.mean(self.width):.3f} | {np.mean(self.err):+.3f}"
        )


def run_scenario(scenario: Scenario, reps: int, seed: int) -> str:
    rng = np.random.default_rng(seed)
    tallies: dict[tuple, Tally] = defaultdict(Tally)
    point: dict[tuple, list[float]] = defaultdict(list)
    curve: dict[tuple, list] = defaultdict(list)
    truths: dict[str, list[float]] = defaultdict(list)

    for _ in range(reps):
        world = make_world(scenario, rng)
        real, human = world.truth(), world.human_truth()
        for metric in METRICS:
            truths[metric].append(real[metric])
            truths[metric + " as the person would label it"].append(human[metric])
            point[("votes only", metric)].append(votes_only(world)[metric] - real[metric])
        for budget in BUDGETS:
            runs = {
                "labels only, uniform": labels_only(world, budget, rng),
                "score + uniform audit": audited(world, budget, rng, adaptive=False),
                "score + adaptive audit": audited(world, budget, rng, adaptive=True),
            }
            for method, res in runs.items():
                for metric in METRICS:
                    tallies[(metric, budget, method)].add(
                        res[metric], human[metric], real[metric], res["labels"]
                    )
            adaptive = runs["score + adaptive audit"]
            for metric in METRICS:
                point[("score only", metric, budget)].append(
                    adaptive["score_only"][metric] - real[metric]
                )
                for keep in KEEP:
                    est, target = adaptive["curve"][keep]
                    curve[(metric, budget, keep)].append(
                        (est[metric].value, est[metric].covers(target[metric]), target[metric])
                    )

    lines = [f"## Scenario: {scenario.name}", ""]
    lines.append("True values, averaged over runs:")
    lines.append("")
    for key, vals in truths.items():
        lines.append(f"- {key}: {np.mean(vals):.3f}")
    lines.append("")
    lines.append("Estimates with no audit (mean error against the truth):")
    lines.append("")
    for metric in METRICS:
        lines.append(
            f"- {metric}, agents' majority vote taken as truth: "
            f"{np.mean(point[('votes only', metric)]):+.3f}"
        )
    for metric in METRICS:
        errs = ", ".join(
            f"{b} labels {np.mean(point[('score only', metric, b)]):+.3f}" for b in BUDGETS
        )
        lines.append(f"- {metric}, score fitted to the pilot and not audited: {errs}")
    lines.append("")
    for metric in METRICS:
        lines.append(f"### {metric.capitalize()}: 95% intervals")
        lines.append("")
        lines.append(
            "| Budget | Method | Labels used | Covers the person's value | "
            "Covers the truth | Width | Mean error |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for budget in BUDGETS:
            for method in (
                "labels only, uniform",
                "score + uniform audit",
                "score + adaptive audit",
            ):
                lines.append(f"| {budget} | {method} | {tallies[(metric, budget, method)].row()} |")
        lines.append("")
    lines.append("### The curve (score + adaptive audit): keeping the best-scored values")
    lines.append("")
    lines.append("| Budget | Kept | Metric | True value | Mean estimate | Covers |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for budget in (400, 1600):
        for keep in KEEP:
            for metric in METRICS:
                rows = np.array(curve[(metric, budget, keep)], dtype=float)
                rows = rows[~np.isnan(rows[:, 0])]
                lines.append(
                    f"| {budget} | {keep:.0%} | {metric} | {rows[:, 2].mean():.3f} | "
                    f"{rows[:, 0].mean():.3f} | {rows[:, 1].mean():.1%} |"
                )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=int, default=300)
    parser.add_argument("--seed", type=int, default=20261231)
    parser.add_argument("--out", default="RESULTS.md")
    args = parser.parse_args()

    parts = [
        "# Simulation results",
        "",
        (
            f"Generated by `python -m auditsim.run --reps {args.reps} --seed {args.seed}`. "
            f"Each scenario is {args.reps} simulated assets of {SCENARIOS[0].n_units:,} units."
        ),
        "",
    ]
    for i, scenario in enumerate(SCENARIOS):
        parts.append(run_scenario(scenario, args.reps, args.seed + i))
    with open(args.out, "w") as fh:
        fh.write("\n".join(parts))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
