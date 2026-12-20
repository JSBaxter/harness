# fold

Folds a spec once the last task cut from its parent issue has closed.

Agent sessions in this repository are started through the composite action
in `.github/actions/session`, which gives the session a token that can
push. Workflows do not hand a session their own `GITHUB_TOKEN`.
