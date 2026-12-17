---
status: proposed
supersedes: none
date: 2026-12-17
deciders: James
---

# 0012 — Adopt OpenSpec as the spec format and change lifecycle

## Context and problem statement

Harness projects keep living specs in a format of our own: one
`specs/<area>.md` per capability, changes written as deltas under
`## Pending changes`, folded into `## Behavior` by `/converge`, with
`/plan` writing an ephemeral `specs/<area>.plan.md` in between. Every piece of
that (the delta grammar, the completeness check in `/split-spec`, the fold in
`/converge`, the plan retirement step) is maintained here, by hand, in skill
prose.

[OpenSpec](https://github.com/Fission-AI/OpenSpec) (MIT, `@fission-ai/openspec`,
2.4.1 at the time of writing) is built on the same model: living specs under
`openspec/specs/<capability>/spec.md`, and each change as a folder under
`openspec/changes/<change-id>/` holding `proposal.md`, delta specs
(`ADDED` / `MODIFIED` / `REMOVED` / `RENAMED Requirements`), an optional
`design.md`, and `tasks.md`. It ships a CLI that validates specs and changes
(`openspec validate --strict`) and folds a finished change into the living
specs (`openspec archive`). James wants to move harness projects onto it
rather than keep maintaining a home-grown equivalent.

ADR 0002 rejected GitHub Spec Kit and named four properties of this harness as
load-bearing. Any spec tool we adopt has to keep them, so this ADR checks
OpenSpec against each.

## Considered options

1. **Keep the custom format** and keep maintaining its grammar and fold logic
   in skill prose.
2. **Adopt OpenSpec wholesale**, including its generated skills
   (`/openspec-propose`, `/openspec-apply-change`, `/openspec-archive-change`)
   in place of ours.
3. **Adopt OpenSpec's format and CLI; keep the harness's workflow.** Harness
   skills write and read OpenSpec artifacts and call its CLI; the gate, the
   issue and PR unit, the review gate and the distribution model stay ours.

## Decision

We will adopt **option 3**. Harness projects keep their specs in OpenSpec's
layout and format, validated and archived with the OpenSpec CLI, and the
harness skills are rewritten to work through it.

How the four properties from ADR 0002 survive:

- **Living specs.** OpenSpec's model is living specs plus deltas, the same as
  ours, with a validator and an archive step we no longer maintain by hand.
- **The human gate is structural.** OpenSpec has no gate of its own, so we
  keep ours: `/spec` writes `openspec/changes/<change-id>/` (proposal and
  delta specs) and opens it as a `proposal`-labelled PR; James's merge is the
  approval. Nothing downstream runs on an unmerged change.
- **The unit of work is one PR.** We do not use `/openspec-apply-change`,
  which implements a whole change in one agent run. `/split-spec` reads the
  change's `tasks.md` and files one issue per numbered task group, sized to
  the limits in `thresholds.yml`; `/dispatch` and `/implement` are unchanged.
- **One source of truth for skills, no copies.** Projects run
  `openspec init --tools none`, which writes only `openspec/config.yaml` and
  the two folders, and no skills. The harness skills remain the only skills.
  The CLI is run pinned to an exact version
  (`npx -y @fission-ai/openspec@<version>`), never installed globally or
  vendored, with telemetry off (`OPENSPEC_TELEMETRY=0`). Upgrading is a pin
  bump PR. Harness conventions that shape artifacts (task groups sized to one
  PR, verification in every task) go in `openspec/config.yaml` `rules:`, from
  the project template.

Skill mapping:

| Today | With OpenSpec |
|---|---|
| `/spec` writes `specs/<area>.md` or a `Pending changes` delta | `/spec` writes `openspec/changes/<id>/proposal.md` and delta specs, runs `openspec validate <id> --strict`, opens the proposal PR |
| `/plan` writes `specs/<area>.plan.md`, retired by hand | `/plan` writes the change's `design.md`; it is archived with the change, so there is no separate retirement step. Durable decisions still become ADRs |
| `/split-spec` completeness check on the delta | `openspec validate --strict`, then one issue per `tasks.md` group |
| `/converge` folds the delta into `Behavior` | `/converge` checks the change against the default branch and runs `openspec archive <id>` in a `proposal` PR |
| `thresholds.yml` `spec.max_unfolded_deltas` | the same limit, counted as open changes (`openspec list --json`) |

## Consequences

- **Easier:** the delta grammar, its validation and the fold become a tool's
  job, not skill prose we keep correct by hand. Specs get a stricter, checkable
  shape (requirements with `SHALL`, each with `WHEN` / `THEN` scenarios), which
  suits the reviewer and `/split-spec`. ADR 0002's drift worry about plan files
  goes away, because the design lives and is archived inside its change.
- **Harder:** a Node 22.20+ dependency in every session and CI job that
  touches specs, fetched from npm at the pinned version. Cloud images have Node
  and npm reachable; the `checks` CI job needs a Node step.
- **Migration cost, deliberately phased:** about 35 harness files assume the
  current format (the spec, plan, split-spec, converge, scope, implement, ship,
  dispatch, queue and ceremony skills; the `reviewer` and `spec-splitter`
  agents; `cellq` and its tests; the cell workflows; `templates/project/`; and
  this repo's own `specs/`). The order is: rewrite the skills and template
  against a pilot repo (`commons-votes-graph`, which has no specs yet), then
  migrate this repo's specs, then `chord-recommender`. A repo not yet migrated
  keeps the old format and the old skill behaviour until it is; skills must
  handle both until the last repo moves, then the old path is removed.
- **Accepted risk:** OpenSpec moves fast (its 1.x to 2.0 upgrade renamed every
  command). Pinning the CLI and never using its generated skills keeps us
  exposed only to the file format and the CLI's flags, which `validate` will
  catch on a pin bump.
- **Unchanged:** ADR 0002's decision not to adopt Spec Kit, the `proposal`
  label, the review gate, issue state through `cellq`, and ADRs as the record
  of durable decisions.

## Alternatives considered

- **Option 2 (wholesale).** Its generated skills are per-repo copies written
  by `openspec init` and refreshed by `openspec update`, the copy-based
  distribution ADR 0002 rejected, and its apply step discards the one-PR unit
  of work. It would also leave the gate conversational again.
- **OpenSpec stores** (planning in a separate repo, shared across repos) are
  in beta and solve a cross-repo problem these single-repo experiments do not
  have yet. Revisit if a feature starts spanning repos.
- **A custom OpenSpec schema** encoding our workflow is possible
  (`openspec schema`), but the default `spec-driven` schema plus
  `config.yaml` rules covers what we need. Reach for a custom schema only if
  the rules stop being enough.
