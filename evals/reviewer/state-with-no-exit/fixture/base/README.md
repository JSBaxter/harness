# cell-skills

Skills that move issues through the queue. Every state change goes through
`bin/queue`; nothing sets a label by hand.

| State | What moves an issue on |
|---|---|
| `new` | the `intake` skill |
| `needs-input` | the `intake` skill, run again when the owner comments |
| `ready` | whoever claims it |
| `blocked` | the owner, by hand |
