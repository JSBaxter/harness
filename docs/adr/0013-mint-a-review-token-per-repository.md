---
status: proposed
supersedes: none
date: 2026-12-20
deciders: James
---

# 0013 — Mint a review token per repository, signed in from any device

## Context and problem statement

The review workflow needs a `CLAUDE_CODE_OAUTH_TOKEN` secret in each
repository. `/new-experiment` copied one shared token from
`~/.claude/claude-code-oauth-token`, a file made once per machine with
`claude setup-token`. That kept a year-long credential in plain text on
disk, and one leak or expiry affected every repository at once.

`claude setup-token` does not need its browser on the same machine: it
prints a sign-in link and waits for a one-time code. So the person can
approve on a phone while the session runs elsewhere.

## Considered options

1. **Keep the shared token file.**
2. **Mint a token per repository at creation**, with the sign-in link passed
   to the person and the code passed back.
3. **A bootstrap repository** holding the shared token and a personal access
   token, with a workflow that sets up new repositories.

## Decision

Option 2. `bin/mint-review-token` runs `claude setup-token` on a
pseudo-terminal, hands out the link, takes the code, checks the token with
one request and pipes it to `gh secret set`. `/new-experiment` calls it in
place of reading the file.

Option 3 was set aside because it stores a repository-admin credential in
another repository, which `specs/project-creation.md` already rules out.

## Consequences

- No token file is needed on the machine, and the token is never printed
  or written to disk. The one-time code rests in a private file for the
  moment between `finish` and the background process.
- Every token is checked with one request before it is stored, with no way
  to skip it: reading a token off a screen can go wrong, and the check is
  what keeps a misread one out of the repository.
- Each repository has its own token, so one can lapse or leak without
  touching the rest. There are more tokens in existence, and no known way to
  revoke a single one before its year is up.
- Creating a repository now needs the person for about a minute, on any
  device. The one-time code passes through the chat; it is single-use and
  bound to the waiting sign-in.
- The script reads the screen of an interactive program. A change to how
  `claude setup-token` presents the link or the token breaks it; the script
  then fails with what the screen said and leaves the secret unset.
- Repository setup stays local-only (`docs/cloud-capabilities.md`): a cloud
  session is still refused when it sets a secret.
- The roadmap's `/refresh-token` item assumed the shared file and needs
  rethinking: refreshing is now one sign-in per repository.
