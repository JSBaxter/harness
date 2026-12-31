# audit-sim

A simulation of the audit method for measuring inferred data: checkers of
several kinds score every unit, a person labels a random audit, and accuracy
and recall are estimated from the labels with known drawing probabilities.

It answers two questions before the method is tried on a real asset:

1. Do the stated intervals hold when the agents that check the asset fail
   together with the builder?
2. How many labels does a useful interval take?

## Run

    uv sync
    uv run pytest -q
    uv run python -m auditsim.run --reps 300

The last command writes `RESULTS.md` (about half a minute).

## Layout

- `auditsim/world.py`: a synthetic asset with known truth. Units, the four
  cases (right, wrong, rightly empty, miss), an agent family with a planted
  shared blind spot, an agent with different evidence, a rule check, and a
  person with their own error rates.
- `auditsim/score.py`: the score, a calibration map from verdicts to
  probabilities, fitted to pilot labels.
- `auditsim/audit.py`: drawing probabilities and the estimate with its
  interval.
- `auditsim/methods.py`: the methods compared (labels only; score with a
  uniform audit; score with an adaptive audit; two estimates with no audit).
- `auditsim/run.py`: scenarios, budgets and the results tables.

## What is not here yet

- An interval that stays valid when inspected after every label. These are
  fixed-budget intervals from a normal approximation.
- Strata, checker prices, labels with more than two outcomes.
- A scoring model fitted to labelled and unlabelled units together.

The world is invented. Its error rates, the person's included, are guesses
chosen to resemble a heuristic asset at about 90% accuracy and 73% recall.

## The group design

`auditsim/groups.py` and `auditsim/run_groups.py` test the design that replaced
the fitted score: checkers sort units into groups by a rule fixed in advance, a
simple random sample is labelled in each group, and each group's make-up gets a
Dirichlet posterior with a Jeffreys prior. Results are in `RESULTS-groups.md`.

    uv run python -m auditsim.run_groups --reps 300
