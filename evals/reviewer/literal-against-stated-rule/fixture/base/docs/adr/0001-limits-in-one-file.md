---
status: accepted
supersedes: none
date: 2026-10-02
deciders: James
---

# 0001: Limits live in one file

## Context and problem statement

The size limits for a task were written into four skills and the
entrypoint. When the file limit changed, two of the five places were
missed and agents followed whichever they read first.

## Decision

Every limit is a key in `limits.yml`, read with `bin/limit <key>`. No
skill and no rule in `CLAUDE.md` states a limit's value, as a digit or in
words.

## Consequences

Changing a limit is one line in one file. A rule that needs a limit names
its key.
