Adds the workflow that starts a fold session when an issue closes.

It checks the repository out without persisting the workflow token and starts the session through the session action, which is what gives the session a token that can push. Pull requests closing do not start it, and runs queue up one at a time.

## Spec changes

none
