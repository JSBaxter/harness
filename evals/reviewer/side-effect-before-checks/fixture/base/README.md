# queue-skills

Skills that work issues from the queue. `bin/queue` is the only thing that
changes an issue's state.

| Command | Effect |
|---|---|
| `bin/queue show <n>` | prints the issue's labels and body; changes nothing |
| `bin/queue claim <n>` | moves a `ready` issue to `in-progress` and records this session as its holder; refused if another session holds it |
| `bin/queue release <n>` | returns an `in-progress` issue to `ready` and clears its holder |
| `bin/queue complete <n>` | closes the issue as done |

An issue leaves `in-progress` only through `release` or `complete`. Nothing
releases a claim by timeout.
