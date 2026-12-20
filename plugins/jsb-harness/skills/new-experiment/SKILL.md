---
name: new-experiment
description: Spin up an isolated scratch repo from the project template so an idea can be tried without polluting the dev environment. Creates the GitHub repo, applies branch protection, installs the review workflow.
---

# New experiment

Create an isolated scratch repository for trying out an idea.

Arguments: `<name>` (kebab-case repo name), optional one-line description.

All `gh` commands below run as the one GitHub account `gh` is logged in to
(ADR 0011); the clone lands in `~/Documents/repos/scratch/<name>`.

## Steps

1. Confirm the name doesn't already exist: `gh repo view <owner>/<name>` should fail.
2. Create the repo (private by default), cloning into `scratch/`:
   `gh repo create <name> --template <owner>/project-template --private --clone`
   Create the `scratch/` directory if missing.
   If the template repo doesn't exist yet, say so and offer to create it from
   the harness repo's `templates/project/` directory instead of failing silently.
3. Personalize BEFORE protecting: fill in the templated files (project name in
   `CLAUDE.md`, real test/lint commands, the description in `README.md`, an
   initial spec stub in `specs/` if the user described the idea), commit, and
   push to main. This must happen before the ruleset lands — the ruleset
   requires PRs for main with no admin bypass, so a later direct push would
   block (by design).
4. Enable branch auto-delete — REQUIRED for stacked PRs to retarget on merge:
   ```bash
   gh repo edit <owner>/<name> --delete-branch-on-merge
   ```
   Also create the `proposal` label — proposal/spec/mockup PRs wear it to skip
   the agent review gate (finished work only is reviewed):
   ```bash
   gh label create proposal -c "c5def7" \
     -d "opinion/spec/mockup PR — human review only, skip agent gate" --force
   ```
5. Apply the branch-protection ruleset (personal accounts can't use org rulesets):
   ```bash
   gh api repos/<owner>/<name>/rulesets --method POST \
     --input <harness-repo>/templates/ruleset.json
   ```
5. Add the `CLAUDE_CODE_OAUTH_TOKEN` secret so the review workflow can run
   (the token is Anthropic-side auth, not a GitHub credential). Mint a token
   for this repository; the user does the browser half of the sign-in on
   whatever device they are at:
   ```bash
   <harness-repo>/plugins/jsb-harness/bin/mint-review-token start --repo <owner>/<name>
   ```
   It prints a sign-in link. Give the link to the user and ask for the code
   the page shows them after they approve; the sign-in waits ten minutes.
   Then:
   ```bash
   <harness-repo>/plugins/jsb-harness/bin/mint-review-token finish --repo <owner>/<name> <<< '<code>'
   ```
   This checks the new token with one small request and sets the secret. The
   token is never printed or saved — do not try to capture it. If either
   command fails, report its message and that the secret is still to be set;
   do not skip this step silently. A wrong code takes about a minute and a
   half to be reported, and the sign-in must then be started again. Each token lasts a year and belongs to
   this one repository.
5. Fill in the templated files: project name in `CLAUDE.md`, the description in
   `README.md`, and an initial spec stub in `specs/` if the user described the idea.
   - **Review workflow** — the template's `.github/workflows/claude-review.yml`
     is a thin caller of the harness reusable workflow (see harness ADR 0001).
     The harness is public, so no Actions access-level setting on it is
     needed for the stub to resolve (ADR 0010).
6. Commit and push the personalization, then report: repo URL, local path, and
   what protection/workflow is active.

## Conventions

- Scratch repos are disposable. Note the creation date in the README so stale
  ones are easy to cull later.
- If the experiment graduates, its repo moves out of `scratch/` — don't build
  load-bearing things in `scratch/` paths.
