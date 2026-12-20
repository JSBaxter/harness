# Ground rules

- Tests: `bash tests/run.sh`.
- No rule in this file or in any skill carries a number. Every limit is
  read from `limits.yml` with `bin/limit <key>`, so that changing a limit
  is a one-line change in one file (ADR 0001).
- One pull request per issue, with `Closes #<n>` in the body.
