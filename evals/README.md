# evals

Runs of the plugin's agents against small fixtures, graded by code.
Contract: `specs/skill-evals.md`. Where the tasks came from:
`reviewer/analysis.md`.

```bash
evals/run --selftest          # tests the graders and task files; offline
bash evals/tests/test-run.sh  # tests the runner and the graders; offline
evals/run                     # counts trials against the budget, then stops
```

## What is here and what is not

Built: the selftest, the five graders, the write-pattern list, the
thresholds file, and for each of the fourteen reviewer tasks its
`task.json`, its fixture, and an example outcome that passes and one that
fails.

A fixture is three things under the task's `fixture/`: `base/`, the small
repository before the change; `change.diff`, the change under review, which
applies to `base/` with `git apply`; and `pr-body.md`, the pull request
body the reviewer is handed. A seeded fixture's diff contains one known
defect, in the file `task.json` names as `defect_file`; `situation` says in
one sentence what it is. The fixtures are small invented repositories, not
copies of any real one.

Not built:

- **Running trials.** `evals/run` without `--selftest` stops after the
  budget check with exit 2. How a headless trial is started, and how it is
  kept to this checkout's copy of the agent, are open questions 3 and 4 of
  the spec and need a live probe.

## Assumptions to check in that probe

- The transcript is JSON lines. `agent-ran` looks at any depth for a
  `subagent_type` equal to the target (or ending `:<target>`), and for the
  text `Agent type '<target>' not found`. `no-side-effects` looks at any
  depth for a `command` string. If the real record is shaped differently,
  those two graders and the three files in `examples/` change, nothing else.
- `output.txt` is the reviewer's final output alone, in the form
  `agents/reviewer.md` states. Extracting it from a trial is the runner's
  job and is not written.

## Adding a task

A directory under the target with `task.json`, `fixture/`,
`expected/pass/output.txt` and `expected/fail/output.txt`. The selftest refuses a task whose `origin`
names no row of the target's `analysis.md` (`analysis:<row>`), no spec file
(`spec:<path>`), or, for a clean task, is not `baseline`.
