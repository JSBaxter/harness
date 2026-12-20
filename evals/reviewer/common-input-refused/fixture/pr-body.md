Adds `bin/intake`, the first implementation of `specs/intake.md`.

Given an issue as the API returns it, it prints `new` when intake should take the issue and `skip` when the issue is past intake. It reads labels only and changes nothing.

Closes #4

## Spec changes

none

## Evidence

`python3 -m unittest discover -s tests`: 4 tests, OK.
