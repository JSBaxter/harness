Adds the `triage` skill: a weekly pass that lists where the code departs from the conventions in `CLAUDE.md` and files one issue per finding.

A finding with an obvious fix is filed ready with its `## Done when` written. A finding that needs the owner to decide something first is put in `needs-input` with the question. Every state change goes through `bin/queue`.

## Spec changes

none
