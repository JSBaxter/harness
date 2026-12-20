Adds the `take` skill, which works one small issue from the queue through to a pull request.

It claims the issue, checks that it is on the small route and has a testable `## Done when`, builds on a `take/<n>` branch, and completes the issue once the pull request merges. It stops, saying why, on an issue that is on the wrong route or has nothing testable to build against.

## Spec changes

none
