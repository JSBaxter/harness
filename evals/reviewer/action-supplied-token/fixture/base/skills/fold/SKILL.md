---
name: fold
description: Fold a parent issue's finished delta into its spec, as a proposal pull request.
---

# Fold

Argument: the parent issue number.

1. Stop unless every task under the parent is closed.
2. Edit the spec on a branch `fold/<n>`, push it, and open a pull request
   labelled `proposal` with `Closes #<n>` in the body.
