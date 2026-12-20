Settles the spec's one open question and names the greeting text as a constant.

James answered open question 1 on the issue: the greeting stays English only. The spec now lists translation under Non-goals and has no open question. In the code the greeting text moves to a module constant, `GREETING`; `greet` returns exactly what it returned before.

## Spec changes

none

## Evidence

`python3 -m unittest discover -s tests`: 2 tests, OK.
