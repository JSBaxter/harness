# rescope

Asks the owner a question on an issue that cannot be scoped yet, and scopes
it again once they answer.

- `bin/ask <issue> <question>` labels the issue `needs-input` and posts the
  question as a comment. It runs in Actions and, just as often, from the
  owner's laptop with the owner's own token.
- `bin/rescope <issue>` tries to scope the issue again. If it still cannot,
  it calls `bin/ask`.
