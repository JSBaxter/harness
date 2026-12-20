Adds the workflow that scopes an issue again once its owner has answered.

It runs `bin/rescope` when the repository owner comments on an issue labelled `needs-input`. Comments on pull requests and comments by anyone else do not start it. Runs for one issue queue up and are never cancelled.

## Spec changes

none
