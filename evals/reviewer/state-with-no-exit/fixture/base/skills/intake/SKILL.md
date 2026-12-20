---
name: intake
description: Turn a new issue into a claimable task, or ask the owner one question.
---

# Intake

Runs on an issue in `new`, and again on an issue in `needs-input` when the
owner comments on it.

1. Stop if the issue is labelled `source:triage`. Triage files its
   findings already scoped; intake has nothing to add and does not touch
   them.
2. Read the issue and the owner's comments. If what "done" means can be
   written down, write it under `## Done when` in the body and run
   `bin/queue state <n> ready`.
3. Otherwise run `bin/queue state <n> needs-input --reason "<one question>?"`
   and stop. The run that follows the owner's answer starts again at step 1.
