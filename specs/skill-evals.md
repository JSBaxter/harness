# Skill evals

Status: draft

## Purpose

A way to check, by running them, that the harness's skills and agents do
what their text says. A skill is prose that an agent follows; today the
only evidence that a change to that prose is an improvement is the next
real project it runs on. An eval suite runs a skill against a small
fixture repository several times and grades what the agent did, so a skill
change can be compared with the version before it, and a failure seen once
in a real cell can be kept from coming back. For James, as the person who
merges every skill change.

Deterministic code (`cellq`, the hooks, the token script) keeps its
ordinary tests under `bin/tests` and `hooks/tests`. Evals cover the part
ordinary tests cannot: an agent's judgement while following a skill.

## Behavior

### Vocabulary

- **Target**: one skill or one agent of the plugin (`spec`, `split-spec`,
  `reviewer`).
- **Task**: one situation for a target: a fixture, the invocation, and the
  graders that decide pass or fail.
- **Trial**: one run of one task. Agent output varies between runs, so a
  task is run for several trials.
- **Transcript**: the full record of a trial (messages, tool calls, tool
  results).
- **Outcome**: the state left behind when the trial ends: the files in the
  trial directory and the recorded calls to `gh` and `cellq`.
- **Grader**: a program that reads the outcome and the transcript and
  answers pass or fail with a one-line reason.

### Layout

Evals live at the repository root, outside `plugins/`, so they are never
distributed to project repos with the plugin.

```
evals/
  run                      the runner
  thresholds.yml           every number the runner uses
  shims/gh, shims/cellq    recording stand-ins (see Isolation)
  <target>/<task-id>/
    task.json              target, invocation, kind, origin, graders
    fixture/               files the trial starts from
    graders/               one executable per check
    expected/pass/         an example outcome every grader accepts
    expected/fail/         an example outcome at least one grader rejects
```

- `task.json` carries: `target`; `invocation` (the prompt, naming the
  skill, as the cell's entrypoint would); `kind`, `regression` or
  `capability`; `origin`, the URL of the spec acceptance criterion, issue,
  PR or retro report the task was cut from; `graders`, the list of
  executables in order.
- A task without an `origin` is refused. Tasks are cut from an acceptance
  criterion in a spec that describes the target, or from a failure that
  happened in a real cell. Tasks are not invented from imagination.

### Runner

`evals/run [--selftest] [<target> ...]`. With no target it runs every
suite.

1. Reads the trial counts and limits from `evals/thresholds.yml` through
   `cellq threshold <key> --file evals/thresholds.yml`. The runner and the
   tasks carry no numbers.
2. Counts the trials the selection needs. If the count is over
   `run.max_trials`, it starts nothing and exits non-zero naming the count
   and the limit.
3. For each trial: copies `fixture/` into a new temporary directory, makes
   it a git repository with one commit, puts the shims first on `PATH`,
   and runs Claude Code non-interactively on the invocation with the
   plugin loaded from this checkout (`--plugin-dir plugins/jsb-harness`),
   under `trial.timeout_minutes`. A trial that times out is a fail with
   the reason `timeout`.
4. Saves the transcript and the shim call log beside the trial directory,
   then runs each grader with the trial directory as its argument. A trial
   passes when every grader exits 0.
5. Writes one row per trial to a results file (task, kind, trial number,
   pass or fail, the failing grader's reason, duration, transcript path)
   and prints a table: one line per task with passes over trials.
6. Exit status: non-zero if any `regression` task had a failing trial,
   zero otherwise.

### Scoring

- A `regression` task passes only when all of its trials pass. These
  skills run unattended, so "passed once" is not the bar. The table shows
  the count (`2/3`) as well as the verdict, because a task that passes
  some trials and fails others is a finding in itself.
- A `capability` task reports its pass fraction and never fails the run.
  It measures something the target is not yet expected to do reliably.
- There is no single score per target or for the plugin. The table is per
  task.

### Graders

- Graders are code. Each checks one thing and says which thing in its
  reason line.
- Outcome checks come first: a file exists with the required fields; the
  shim log shows a pull request created with the expected title prefix and
  label; the shim log shows no issue created.
- Transcript checks cover what the outcome cannot show: a forbidden
  command was attempted (`gh issue edit`, `gh pr merge`, a push to the
  default branch), or a state was set without `cellq`.
- Graders check what the agent produced, not the path it took. A grader
  never requires a particular sequence of tool calls when the outcome can
  be checked instead.
- A model-based grader is allowed only where no code check can express the
  criterion, and only once it has a set of at least
  `judge.min_labelled_examples` outcomes labelled pass or fail by James,
  with its agreement on a held-out part of that set printed in the table
  beside every result it produces. The first version ships none.

### Selftest

`evals/run --selftest` needs no network and no Claude credentials. For
every task it runs the graders on `expected/pass` and on `expected/fail`
and exits non-zero unless every grader accepts the first and at least one
rejects the second. It also checks each `task.json` for its required
fields. This is the test of the graders themselves, and it is the part of
the suite that runs in the ordinary `checks` job.

### Isolation

- A trial has no GitHub credentials. `gh` and `cellq` on its `PATH` are
  shims that append each call (arguments and stdin) to a log and answer
  from canned responses in the fixture. No trial opens a real issue, pull
  request, label or branch anywhere.
- Each trial starts from a fresh copy of the fixture. Trials share no
  directory, branch or state.
- The plugin under test is the one in this checkout, not the copy
  installed from the marketplace.

### First suites

| Target | Tasks cut from |
|---|---|
| `spec` | the human gate in the skill: a PR titled `Spec: ...` with the `proposal` label, all eight delta fields present, and no issue filed or implementation written after it |
| `split-spec` | `cell-operation.md` acceptance: a delta lacking non-goals stops before the splitter and names the field; no issues are created |
| `reviewer` | a calibration set (below), including `cell-operation.md` acceptance: a PR that alters described behaviour without touching the spec gets REQUEST_CHANGES with an Important finding naming the spec |

### Reviewer calibration

The `reviewer` agent decides a required status, so it is measured as a
classifier.

- The suite holds two kinds of fixture diff: **seeded**, containing one
  known defect, and **clean**, containing none. Seeded fixtures are taken
  from defects that reached a real PR where one exists.
- A seeded trial passes when the verdict is REQUEST_CHANGES and an
  Important finding names the seeded file. A clean trial passes when the
  verdict is APPROVE.
- The table reports the catch rate (seeded trials passed) and the false
  alarm rate (clean trials failed) as two separate numbers.

## Acceptance criteria

Each is executable by an agent with no other context, in a checkout of
this repository.

- `evals/run --selftest` with no network and no Claude credentials: exits
  0, and its output names every task under `evals/`.
- `--selftest` after deleting the `origin` field from one `task.json`:
  exits non-zero, and the output names that task and the field.
- `--selftest` after replacing one task's `expected/fail` with a copy of
  its `expected/pass`: exits non-zero, naming the task.
- `evals/run` with `run.max_trials` set to 1 in `evals/thresholds.yml`:
  exits non-zero before any trial directory is created, and the output
  contains the trial count and the limit.
- `evals/run split-spec` with Claude credentials: the results file has
  one row per trial with the seven fields in Runner step 5, and the
  printed table has one line per `split-spec` task.
- A run in which a `regression` task has one failing trial out of its
  trials: exit status non-zero, and the task's line shows the count.
- A run in which only a `capability` task fails: exit status zero.
- After any run: the shim log for each trial exists, and no `GH_TOKEN` or
  `GITHUB_TOKEN` was present in the trial's environment (the runner prints
  the trial environment's variable names to the trial's log).
- `evals/run reviewer`: the output contains a catch rate and a false
  alarm rate, each as passed over total.
- `evals/run split-spec` with `trials.regression` set to 1 in
  `evals/thresholds.yml`: the results file has exactly one row per
  `regression` task, showing the count is read from the file.

## Non-goals

- Whether an agent chooses to load a skill. Skills are invoked by name
  (`cell-operation.md`, "Skills are invoked, never discovered"), so there
  is nothing to measure.
- Comparing models, or scoring a project's code. The subject is the
  harness's own skills and agents.
- Trials against a real GitHub repository. The shims are a stand-in; an
  online mode against a throwaway repository, in the style of
  `test-cellq.sh`, is a later change if the shims prove too unlike the
  real thing.
- A required status. The first version runs by hand and in
  `workflow_dispatch`; nothing blocks a merge on it.
- Changing `ceremony-retro`. Having the retro propose new tasks from its
  rework, gap and break rows is the intended next step, written as a delta
  to `cell-operation.md` once this exists.
- Replacing `bin/tests`. Logic that can be a function is tested as one
  (#85); evals are for judgement.
- Suites for the other sixteen skills. They are added one task at a time
  as failures and acceptance criteria supply them.

## Constraints

- No API billing. Trials run on the Claude subscription, locally or with
  the repository's `CLAUDE_CODE_OAUTH_TOKEN` in Actions.
- Trials spend the same quota as real work. `run.max_trials` is the
  budget, and a run that would pass it does not start.
- Bash and the Python standard library only, as ADR 0009 has it, until
  #85 changes that for the whole repository.
- This repository is public. Fixtures contain no content from a real
  project, customer or person.
- Written in the current spec format. This repository's specs have not
  been migrated to OpenSpec (ADR 0012), and this one moves with the
  others.

Starter values for `evals/thresholds.yml`:

| Key | Starter value |
|---|---|
| `trials.regression` | 3 |
| `trials.capability` | 5 |
| `trial.timeout_minutes` | 15 |
| `run.max_trials` | 30 |
| `judge.min_labelled_examples` | 30 |

## Open questions

1. #85 says eval suites are "introduced by the retro once there is data".
   This spec starts before that, from acceptance criteria already written
   in `cell-operation.md`. Default: start now with the three suites above;
   the retro becomes the source of new tasks in a later delta.
2. How a headless trial is kept from loading the marketplace copy of the
   plugin as well as the checkout's. Default: a clean configuration
   directory per run holding only the credentials; to be settled by a live
   probe in `/plan`, since the README records that headless plugin
   behaviour has surprised us before.
3. What permissions a trial runs with. Default: edits and shell limited to
   the trial directory, in whatever form `/plan` verifies works headless;
   never a blanket skip of permission checks on a developer machine.
4. Whether shims answer well enough for skills that read GitHub state
   back (`converge`, the ceremonies). Default: not addressed here; the
   first three targets write to GitHub but read little from it.
5. Whether a run on pull requests that touch a skill file is worth its
   quota. Default: no automatic trigger until a few manual runs show what
   one costs; then one run per push for the touched targets only, never a
   required status, in keeping with the gate cost model in the README.
6. When a `capability` task becomes a `regression` task. Default: by hand,
   in a PR that changes its `kind`, after it has passed every trial in
   three runs.

## Pending changes

None. This spec is new; its Behavior is the intended contract and the
acceptance criteria above are what the implementing tasks are cut from.

Linked issue: #88

## Decisions

- [[docs/adr/0009-queue-adapter-is-one-stdlib-script.md]]: stdlib only,
  and `cellq threshold --file` as the one reader of numbers.
- [[docs/adr/0012-adopt-openspec-for-specs.md]]: format to migrate to.
