# Intake

Status: draft

## Purpose

Decide whether a newly opened issue is intake's to take.

## Behavior

- An issue labelled `state:new` is taken.
- An issue with no `state:` label is taken. This is how every issue
  opened in the web UI arrives, and it is the common case.
- An issue with any other `state:` label is past intake and is left
  alone.

## Acceptance criteria

- `bin/intake` on an issue whose labels are `["bug"]`: prints `new`,
  exit 0.
- `bin/intake` on an issue whose labels are `[]`: prints `new`, exit 0.
- `bin/intake` on an issue whose labels are `["state:new", "bug"]`:
  prints `new`, exit 0.
- `bin/intake` on an issue whose labels are `["state:ready"]`: prints
  `skip`, exit 0.

## Non-goals

- Changing any label. `bin/intake` only reads.

## Constraints

- Standard library only.

## Open questions

none

## Pending changes

None. This spec is new; `bin/intake` is the first implementation.

Linked issue: #4
