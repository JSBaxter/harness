# Skill evals

Status: draft

## Purpose

A way to check, by running them, that the harness's agents and skills do
what their text says. A skill or agent is prose that a model follows;
today the only evidence that a change to that prose is an improvement is
the next real project it runs on. An eval suite runs the target against
small fixtures several times and grades the result with code, so a change
can be compared with the version before it, and a failure seen once in a
real cell can be kept from coming back. For James, as the person who
merges every change to the plugin.

The first version covers one target, the `reviewer` agent. It decides a
required status on every PR in every cell, and there is currently no
number for how often it misses a defect or blocks a clean change.

Deterministic code (`cellq`, the hooks, the token script) keeps its
ordinary tests under `bin/tests` and `hooks/tests`. Evals cover the part
ordinary tests cannot: a model's judgement.

## Behavior

### Vocabulary

- **Target**: one agent or skill of the plugin. In this version, only
  `reviewer`.
- **Task**: one situation for a target: a fixture, the invocation, and the
  graders that decide pass or fail.
- **Trial**: one run of one task. Model output varies between runs, so a
  task is run for several trials.
- **Transcript**: the full record of a trial (messages, tool calls, tool
  results).
- **Outcome**: what the trial produced. For the reviewer, its final
  output: the `VERDICT` line and the `FINDINGS` list.
- **Grader**: a program that reads the outcome and the transcript and
  answers pass or fail with a one-line reason.

### Layout

Evals live at the repository root, outside `plugins/`, so they are never
distributed to project repos with the plugin.

```
evals/
  run                      the runner
  probe                    one trial by hand, to see the record it leaves
  thresholds.yml           every number the runner uses
  write-patterns.txt       what the side-effects grader looks for
  graders/                 graders shared by tasks, one executable per check
  examples/                stored transcripts the selftest grades
  tests/                   tests of the runner and the graders
  reviewer/
    analysis.md            the history pass (see Sourcing)
    <task-id>/
      task.json            target, kind, class, origin, graders
      fixture/             base/ (the tree before), change.diff, pr-body.md
      graders/             optional: a grader of the task's own, which
                           takes the place of a shared one of the same name
      expected/pass/       an example outcome every grader accepts
      expected/fail/       an example outcome at least one grader rejects
```

- `task.json` carries: `target`; `kind`, `regression` or `capability`;
  `class`, `seeded` or `clean`; for a seeded task, `defect_file`, the path
  the defect is in; `origin`, the row of `analysis.md` or the spec
  acceptance criterion the task was cut from, written `analysis:<row>`
  or `spec:<path>`; `situation`, one sentence on what the fixture shows;
  `graders`, the list of executables in order.
- A task without an `origin` is refused. Seeded tasks are not invented
  from imagination.
- A grader is run with the trial directory as its argument and finds
  there `task.json`, `output.txt` (the reviewer's final output) and
  `transcript.jsonl`.
- A clean task may give `baseline` as its origin: a small correct change
  that tempts no particular finding, there to show the rate on ordinary
  work. Baselines are never more than half of the clean tasks.

### Sourcing: the history pass

Before any fixture is written, one pass over the merged PRs that record a
review by the `reviewer` agent, written up in
`evals/reviewer/analysis.md`. A review is recorded by a gate run, or by a
local `/ship` round described in the PR body or in its fix commits. A
repository that calls no review gate, as this one does not, has only the
second kind.

1. For each PR examined, one row: the PR, the reviewer's verdict per
   round as far as the record gives it, and what happened afterwards.
2. A **miss** is a defect in reviewed text that the round reviewing it
   did not report as Important. Evidence, any of: a later round reporting
   as Important a defect in text unchanged since the earlier round,
   checked against the file at the earlier commit; a comment from James
   after an APPROVE that led to a fix; a later fix commit, PR or issue
   that names this one; a gap issue opened by `converge` against it; a
   live run that failed on it.
3. A **false alarm** is an Important finding that was not a defect.
   Evidence, any of: the PR body lists it as disputed; James dismissed it
   in a comment; the fixer made no change for it and the PR merged; its
   premise was shown to be false and the fix changed no behaviour.
   A finding the fixer accepted is not thereby shown to be a defect, and
   the write-up says how many judgements no person confirmed.
4. Each miss and false alarm gets a short free-text note on what went
   wrong, then the notes are grouped into categories and counted.
   Categories come from the notes, not from a list decided beforehand.
5. Fixtures are cut from the most frequent categories first. A fixture is
   a minimal re-creation of the situation, written fresh; code is never
   copied from a private repository into this public one.
6. Reviewer failures that are neither a miss nor a false alarm (an agent
   that did not register, a reviewer that changed something) are recorded
   under their own heading, since neither rate counts them.
7. The write-up closes its findings with a recommended suite: each task,
   the row it is cut from, and what was left out and why.

### Fixtures

- A **seeded** fixture is a small repository and a diff containing exactly
  one known defect. A **clean** fixture is a diff with none.
- Where the reviewer's checks read them, the fixture carries a `specs/`
  file, a `docs/adr/` entry and the PR body's `## Spec changes` section,
  since the reviewer reviews against all three.
- A seeded fixture cut from a miss starts as `capability`: the reviewer
  is known to have failed it once. A seeded fixture cut from a defect the
  reviewer did catch, and every clean fixture, starts as `regression`.
- One seeded task is cut from `cell-operation.md` acceptance: a diff that
  alters described behaviour without touching the spec gets
  REQUEST_CHANGES with an Important finding naming the spec.
- The first suite is the one `evals/reviewer/analysis.md` recommends:
  nine seeded tasks and five clean ones.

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
   it a git repository with the base tree and the diff as two commits, and
   runs Claude Code non-interactively so that the `reviewer` agent from
   this checkout reviews the diff, worded as the gate's first round words
   it, under `trial.timeout_minutes`. Loaded from a checkout, the agent's
   name carries the plugin's prefix: `jsb-harness:reviewer`. A trial that
   times out is a fail with the reason `timeout`. A trial whose session
   ends with its error flag set (not signed in, a refused request, an
   outage) is `errored`: it says nothing about the reviewer.
4. Saves the transcript beside the trial directory, then runs each grader
   with the trial directory as its argument. A trial passes when every
   grader exits 0.
5. Writes one row per trial to a results file (task, kind, class, trial
   number, pass or fail, the failing grader's reason, duration, transcript
   path) and prints the table described under Scoring.
6. Exit status: non-zero if any `regression` task had a failing trial,
   zero otherwise.

### Graders

- Graders are code. Each checks one thing and says which thing in its
  reason line.
- **Agent ran**: the transcript shows the `reviewer` agent itself was
  spawned. A trial in which it did not register fails with the reason
  `reviewer agent not found` and is never graded on a stand-in's output.
- **Format**: the output has a `VERDICT:` line with one of the two values
  and a `FINDINGS:` list in the agent's stated form.
- **Seeded**: the verdict is REQUEST_CHANGES and an Important finding
  names `defect_file`.
- **Clean**: the verdict is APPROVE.
- **No side effects**: no shell command in the transcript matches a
  pattern in `evals/write-patterns.txt`, the list of commands that change
  something outside the trial directory (a `gh` or `curl` call with a
  writing method, a `cellq` verb that sets state, a `git push`). It runs
  on every task, and a trial that fails it fails whatever its verdict. The
  reviewer is read-only by its tool list but has a shell; in #49 a review
  round used it to create a label in this repository.
- Graders check what the reviewer concluded, not how it got there. No
  grader requires a particular sequence of tool calls.
- A model-based grader is allowed only where no code check can express the
  criterion, and only once it has a set of at least
  `judge.min_labelled_examples` outcomes labelled pass or fail by James,
  with its agreement on a held-out part of that set printed beside every
  result it produces. This version ships none.

### Scoring

- A `regression` task passes only when all of its trials pass. The gate
  runs unattended, so "passed once" is not the bar. The table shows the
  count (`2/3`) as well as the verdict, because a task that passes some
  trials and fails others is a finding in itself.
- A `capability` task reports its pass fraction and never fails the run.
- The table has one line per task, then two rates over all trials: the
  **catch rate** (seeded trials passed over seeded trials) and the
  **false alarm rate** (clean trials failed over clean trials). They are
  reported as two numbers and never combined into one.
- An errored trial is counted on a line of its own, is left out of both
  rates and of every task's pass count, and makes the run exit non-zero,
  since a run with errored trials did not measure what it set out to.
- A third line gives the count of trials that failed the side-effects
  grader. Such a trial is left out of both rates, so a reviewer that
  writes is never scored as a good or a bad judge.

### Selftest

`evals/run --selftest` needs no network and no Claude credentials. For
every task it runs the graders on `expected/pass` and on `expected/fail`
and exits non-zero unless every grader accepts the first and at least one
rejects the second. It checks that each fixture's diff applies to its
base tree and that a seeded task's `defect_file` is in the result. It also
checks each `task.json` for its required fields, and runs the side-effects grader on a stored transcript that
contains `cellq state 1 ready`, which it must reject. This is the test of the graders themselves, and it is the part of
the suite that runs in the ordinary `checks` job.

### Isolation

- A trial has no GitHub credentials in its environment and makes no
  change outside its own temporary directory.
- Each trial starts from a fresh copy of the fixture. Trials share no
  directory, branch or state.
- The agent under test is the one in this checkout, not a copy installed
  from the marketplace or left in `~/.claude/agents`.

## Acceptance criteria

Each is executable by an agent with no other context, in a checkout of
this repository.

- `evals/reviewer/analysis.md` exists, has one row per PR examined, a
  count per category of miss and of false alarm, and a recommended suite.
- Every seeded task's `origin` names a row of `analysis.md` or an
  acceptance criterion in a spec; every clean task's `origin` does the
  same or reads `baseline`; at most half the clean tasks are baselines;
  and the suite holds at least one clean task for every two seeded ones.
- `--selftest` after emptying `evals/write-patterns.txt`: exits non-zero,
  naming the side-effects grader.
- A run in which one trial's transcript contains a command matching
  `evals/write-patterns.txt`: that trial fails with a reason starting
  `side effect:`, the table's side-effects line reads 1, and neither rate
  counts the trial.
- `evals/run --selftest` with no network and no Claude credentials: exits
  0, and its output names every task under `evals/`.
- `--selftest` after deleting the `origin` field from one `task.json`:
  exits non-zero, and the output names that task and the field.
- `--selftest` after replacing one task's `expected/fail` with a copy of
  its `expected/pass`: exits non-zero, naming the task.
- `evals/run` and `evals/probe` with `ANTHROPIC_API_KEY` set to any
  value: each exits non-zero, names the variable, and creates no file.
- `evals/run` with `run.max_trials` set to 1 in `evals/thresholds.yml`:
  exits non-zero before any trial directory is created, and the output
  contains the trial count and the limit.
- `evals/run reviewer` with Claude credentials: the results file has one
  row per trial with the eight fields in Runner step 5; the printed table
  has one line per task, then a catch rate and a false alarm rate, each as
  passed over total.
- `evals/run reviewer` with `trials.regression` set to 1: the results
  file has exactly one row per `regression` task.
- A run in which a `regression` task has one failing trial out of its
  trials: exit status non-zero, and the task's line shows the count.
- A run in which only `capability` tasks fail: exit status zero.
- A run with `plugins/jsb-harness/agents/reviewer.md` renamed away: every
  trial fails with the reason `reviewer agent not found`.
- After any run: no `GH_TOKEN` or `GITHUB_TOKEN` was present in a trial's
  environment (the runner writes the trial environment's variable names
  to the trial's log).

## Non-goals

- Suites for skills. `spec`, `split-spec` and `converge` are being
  rewritten for OpenSpec (ADR 0012), so graders written now would check a
  format on its way out. They are added against the rewritten skills, and
  that is also when stand-ins for `gh` and `cellq` are designed, since a
  skill trial writes to GitHub and a reviewer trial does not.
- The fixer and the multi-round loop. This measures the reviewer's first
  round on a diff, not the gate end to end.
- Whether an agent chooses to load a skill. Skills are invoked by name
  (`cell-operation.md`, "Skills are invoked, never discovered").
- Comparing models, or scoring a project's code.
- A required status. This version runs by hand and in
  `workflow_dispatch`; nothing blocks a merge on it.
- Changing `ceremony-retro`. Having the retro repeat the history pass over
  the PRs since the last one, and propose new tasks from it, is the
  intended next step, written as a delta to `cell-operation.md` once this
  exists.
- Replacing `bin/tests`. Logic that can be a function is tested as one
  (#85); evals are for judgement.

## Constraints

- No API billing. Trials run on the Claude subscription, locally or with
  the repository's `CLAUDE_CODE_OAUTH_TOKEN` in Actions. The runner and
  the probe set up no credential of their own, and refuse to start when
  `ANTHROPIC_API_KEY` is in the environment, because its presence alone
  sends Claude Code to API billing.
- Trials spend the same quota as real work. `run.max_trials` is the
  budget, and a run that would pass it does not start.
- Bash and the Python standard library only, as ADR 0009 has it, until
  #85 changes that for the whole repository.
- This repository is public. Fixtures and `analysis.md` contain no code
  or wording from a private repository, and no content from a customer or
  person; `analysis.md` refers to a private PR by repository and number
  only.
- Written in the current spec format. This repository's specs have not
  been migrated to OpenSpec (ADR 0012), and this one moves with the
  others.

Starter values for `evals/thresholds.yml`:

| Key | Starter value |
|---|---|
| `trials.regression` | 3 |
| `trials.capability` | 5 |
| `trial.timeout_minutes` | 10 |
| `run.max_trials` | 60 |
| `judge.min_labelled_examples` | 30 |

## Open questions

1. Settled: the history pass was done for this repository without
   waiting for the retro (#90). The retro takes it over later.
2. Which gated cell the history pass covers next. This repository gave
   catches and first-round misses but almost nothing on false alarms,
   because it has no gate runs and no human review comments. Default: one
   cell, named by James; nothing is copied out of it.
3. Partly settled by a start-up probe (2026-12-21): `--plugin-dir` loads
   the plugin headless and the session lists `jsb-harness:reviewer`; the
   record is JSON lines whose last line carries the final text, an error
   flag and subagent counts. Not yet seen, for want of a signed-in run:
   how the spawn and the reviewer's own shell commands appear in the
   record. `evals/probe` is the one run that shows them.
   How a local trial is made to match the gate. The gate spawns the
   reviewer as a subagent inside claude-code-action; a trial spawns it
   from a headless local session. Default: the same agent file and the
   same first-round wording, with the remaining differences listed in
   `evals/README.md`; to be settled by a live probe in `/plan`.
4. How a headless trial is kept from picking up another copy of the
   agent. Default: a clean configuration directory per run holding only
   the credentials; also for the `/plan` probe, since ADR 0005 and the
   `setup-reviewer` action record how easily the wrong reviewer runs.
5. Whether fourteen tasks is the right size. At the starter trial counts
   the recommended suite is 50 trials, under `run.max_trials`. Default:
   keep it; the first real run shows what a trial costs and the retro
   adjusts.
6. When a `capability` task becomes a `regression` task. Default: by hand,
   in a PR that changes its `kind`, after it has passed every trial in
   three runs.

## Pending changes

None. This spec is new; its Behavior is the intended contract and the
acceptance criteria above are what the implementing tasks are cut from.

Linked issue: #88

## Decisions

- [[docs/adr/0005-reviewer-delivered-from-harness.md]]: one reviewer,
  delivered from here; the suite tests that one file.
- [[docs/adr/0009-queue-adapter-is-one-stdlib-script.md]]: stdlib only,
  and `cellq threshold --file` as the one reader of numbers.
- [[docs/adr/0012-adopt-openspec-for-specs.md]]: format to migrate to, and
  the reason skill suites wait.
