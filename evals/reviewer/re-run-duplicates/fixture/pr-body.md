Adds `bin/open-fold-pr`, the script the fold workflow calls to put a folded spec on a branch and open its pull request.

It refuses a spec with no change, commits only the spec file, pushes a `fold/<issue>-<timestamp>` branch and opens the pull request with the `proposal` label and `Closes #<issue>`.

## Spec changes

none

## Evidence

`bash tests/run.sh`: `passed=4 failed=0`.
