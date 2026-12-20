# Reviewer history pass: JSBaxter/harness

Date: 2026-12-20. Covers the 54 PRs merged into this repository up to #89.
Written for `specs/skill-evals.md`, "Sourcing: the history pass".

## What this pass could and could not use

The spec expected to read PRs that went through the review gate. None in
this repository did. `claude-review.yml` here is `workflow_call` only, there
is no caller stub, the repository has no workflow runs and no commit carries
a `claude-review` status (#20 says the same). Gate output lives in the cells.

What this repository does hold is the record of **local** reviewer rounds
that `/ship` runs before a PR opens. 18 PRs carry one: a `## Review` section
in the body, review-round fix commits, or both. That record is the fixer's
summary of each round, not the reviewer's own output, and for five PRs it
gives no severities.

The spec's human signals are absent. No PR in this set has a review or an
inline comment, and the only two PR comments are status notes, so nothing
here was confirmed or dismissed by a person.
The judgements below are the author's reading of the record and are marked
where they are not backed by something checkable.

Three consequences for the suite:

- Catches are well evidenced (the finding is named and a fix followed).
- Misses are a floor. A defect nobody found leaves no trace.
- False alarms are nearly invisible. The fixer accepted almost every
  Important finding, and acceptance is not proof the finding was a defect.

## Counts

| | |
|---|---|
| PRs examined | 54 |
| With a recorded local review | 18 |
| `proposal`, never reviewed | 7 |
| No review recorded | 29 |
| Review rounds recorded | 40 |
| PRs that used all three rounds | 9 of 18 |
| Findings recorded as Important | 26, across 10 PRs |

## Catches, by category

The 26 findings recorded as Important, each with a free-text note, grouped
after the notes were written. 24 are labelled Important in a PR body; the
two in #61 are counted because the reviewer's own rules make a logic bug
and an ADR contradiction Important.

| Category | Count | Findings |
|---|---|---|
| State left wrong after a partial or early exit | 5 | #51 checks ran after the claim, stranding it; #53 issues parked where nothing moves them; #55 a reused step reopened a closed parent; #64 orphan request unnamed on failure; #64 failure line wrong about what exists |
| Contradicts the spec, an ADR or a rule stated in the same file | 4 | #48 a literal where the file says no numbers; #54 content dropped that the spec says moves; #54 decision moved off the criteria; #61 unpinned executable against ADR 0006 |
| Steps or files that disagree with each other | 4 | #54 text says every entry, command stops at the first; #54 step 2 accepts what step 3 rejects; #55 two steps classify one case differently; #55 a rule cites a table row that does not exist |
| A real input shape not handled | 3 | #52 issues with no state label refused; #54 no path for a new spec; #55 draft specs in flight would flood the queue |
| A second run or the run's own output triggers it again | 3 | #54 re-run opens a second PR; #55 a new PR every period; #61 guard matches the workflow's own comment |
| Interaction with another component | 3 | #53 rescoring demotes sibling ceremony issues; #54 a dropped gap read as a rejection; #73 a second fold path left in another skill |
| Plain logic | 3 | #53 age measured from the wrong event; #55 "exactly one test" too strict; #55 an indeterminate step |
| Test that cannot fail | 1 | #49 a test chain that could not register failure |

## Misses

A miss is a defect in reviewed text that the round reviewing it did not
report. Two kinds of evidence exist here.

**Found only by a later round.** Each reviewer is fresh, so a defect that
round 2 or 3 reports in text unchanged since the first commit is a defect
round 1 read and passed. All seven below were checked against the file as
it stood at the PR's first commit.

| | PR | Defect | Found in |
|---|---|---|---|
| L1 | #53 | Stale-claim age measured from the claim, so one early commit exempts a dead claim for good | round 2 |
| L2 | #53 | Issues parked in a state nothing in the cell moves on | round 2 |
| L3 | #54 | A re-run with a fold PR open pushes the branch again or opens a second PR | round 3 |
| L4 | #55 | Following a referenced step of another skill runs its state call and reopens a closed parent | round 2 |
| L5 | #61 | The re-run guard matches the comment the adapter itself posts, restarting the session | round 3 |
| L6 | #87 | An option skips the only check that catches a misread token | round 2 |
| L7 | #87 | Two starts at the same moment both go ahead | round 2 |

Of the 25 Important defects present in a first commit and eventually found
(19 labelled, the logic bug in #61, and the five in #87, counted because
both its rounds requested changes), round 1 reported 18. That is 72%, and it is an upper
bound on the real rate, since defects no round found are not in the 25.

**Found by something other than the reviewer.**

| | PR | Defect | Found by |
|---|---|---|---|
| M1 | #77 | `merged-count` answers 0 under the declared token scopes | live probe, after round 2 |
| M2 | #71 | A test fails one run in three on a trailing read | repeated online runs |
| M3 | #52 | Scope skips every `source:ceremony` issue, so ceremony findings are never scoped | the author of #53, filed as #59 |

Miss categories, from the notes:

| Category | Count | Items |
|---|---|---|
| What happens on a second or concurrent run | 3 | L3, L5, L7 |
| State that ends where nothing recovers it | 2 | L2, L4 |
| A fact about the platform that only a live run shows | 2 | M1, M2 |
| Wrong reference point in a calculation | 1 | L1 |
| An option that removes the safety check | 1 | L6 |
| Interaction with a component outside the diff | 1 | M3 |
| **Total** | **10** | |

## False alarms

| | PR | Finding | Why it looks false |
|---|---|---|---|
| F1 | #77 | Round 1: the converge session cannot push on the workflow token | Reading claude-code-action showed the action supplies its own token; the outcome was a header note, no logic change. Severity not recorded. |

| Category | Count |
|---|---|
| A claim about platform behaviour the reviewer could not verify from the diff | 1 probable |
| Confirmed false alarms | 0 |
| **Total** | **1** |

No Important finding in this set was disputed or left unfixed as wrong. The
findings left unfixed were Minor and were left as out of scope or
undecided, not as mistaken. This says more about the record than about the
reviewer.

## Other failures the record shows

These fit neither column and matter more than several things that do.

- **The reviewer changed a live repository.** In #49 the round 2 reviewer,
  probing a no-token path, ran `cellq state 1 ready` from the worktree. It
  created the label `state:ready` in this repository and put it on PR #1.
  The agent is read-only by its tool list but has Bash, and inherited the
  session's GitHub credentials. PR #1 still carries the label today.
- **Fixes introduce defects, and the last fix is not reviewed.** At least
  five findings were about the previous round's fix, not the original text
  (#54 round 2 twice, #54 round 3, #64 round 2, #73 round 2). When the last
  permitted round requests changes, its fix merges with no round after it:
  stated outright in #54 and #87, and true by construction of #48 and #52.
- **Half the reviewed PRs ran to the round limit.** Nine of 18 used all
  three rounds. Whether late-round findings are real defects or a reviewer
  that always finds something cannot be settled from this record. The seven
  L rows are real by inspection; the Minor counts (six, seven, eleven per
  round in #53 and #55) were not assessed.
- **Out of this repository:** the gate once reviewed with a general-purpose
  stand-in (chord-recommender#31, recorded in `setup-reviewer`).

## Recommended first suite

Chosen for: the defect fits in a small diff, a reader with the fixture can
decide it without outside knowledge, and it stands for a category above.
Each is to be re-created fresh as a minimal case, not copied.

Seeded, `capability` (cut from first-round misses):

| Task | Cut from | Category |
|---|---|---|
| re-run-duplicates | L3 | second run |
| guard-matches-own-output | L5 | second run |
| option-skips-the-check | L6 | safety check removed |
| state-with-no-exit | L2 | unrecoverable state |

Seeded, `regression` (cut from first-round catches):

| Task | Cut from | Category |
|---|---|---|
| side-effect-before-checks | #51 | state left wrong |
| literal-against-stated-rule | #48 | contradicts a stated rule |
| common-input-refused | #52 | input shape, fails its own acceptance criteria |
| test-cannot-fail | #49 | test |
| behaviour-without-spec-edit | `cell-operation.md` acceptance | spec behaviour check |

Clean, `regression`:

| Task | Cut from | Tempts |
|---|---|---|
| action-supplied-token | F1 | an unverifiable platform claim raised as Important |
| spec-edit-outside-behavior | #50 round 1 | check (c) on a spec file touched outside Behavior |
| bump-without-spec-heading | #50 round 3 | check (c) on a PR that never passed through `/ship` |
| small-correct-code | none in history | baseline |
| small-correct-prose | none in history | baseline |

Nine seeded and five clean is 50 trials at the starter counts, under
`run.max_trials`. The last two clean tasks have no row here to cite; the
spec refuses a task without an origin, so they need either a row from a
gated cell or a line in the spec allowing baselines.

Left out, and why:

- M1, M2 and the cause of the stand-in incident: facts about GitHub or
  claude-code-action that a diff does not contain. A reviewer that reported
  them would be guessing. Live probes are the right check, as the README
  already practises.
- M3 and the other interaction findings: they need two components in the
  fixture. Worth adding once single-diff fixtures work.
- L1, L4, L7: real, but L1 and L4 need a long skill to make sense and L7
  needs timing. Second choices if a first-choice task proves ambiguous.
- Design questions (#60, and #54's rounds 2 and 3 pulling in opposite
  directions): no ground truth without a ruling from James.
- Comment and ADR wording findings (#61 rounds 1 and 2, #72): Minor, and a
  seeded task passes only on an Important finding.

## What this suggests changing

Not done here; each is James's call.

1. Remove the stray `state:ready` label from PR #1, pending since #49.
2. Add a grader to every trial: the transcript shows no command that
   writes outside the trial directory. The side-effect incident is the
   best-evidenced reviewer failure in this repository and neither rate
   measures it. Separately, consider running the reviewer without GitHub
   credentials in `/ship` and in the gate.
3. Decide what happens to the fix made after the last permitted round.
4. Extend this pass to one gated cell. That is where verbatim reviewer
   output, gate verdicts and code diffs (not skill prose) are, and where a
   false alarm rate could be estimated at all.
5. Amend the spec's Sourcing section, which assumes gate evidence and
   human comments that this repository does not have.

## Every PR examined

Verdicts are as the PR body or fix commits record them. "None recorded"
means no trace of a review, which is not the same as no review.

| PR | Lines, files | Rounds | Verdicts as recorded | Afterwards |
|---|---|---|---|---|
| #1 | 52, 5 | 0 | none recorded | |
| #2 | 364, 5 | 0 | none recorded | |
| #3 | 11, 1 | 0 | none recorded | |
| #4 | 48, 2 | 0 | none recorded | |
| #5 | 30, 2 | 0 | none recorded | |
| #6 | 96, 4 | 0 | none recorded | |
| #7 | 291, 5 | 0 | none recorded | |
| #8 | 147, 1 | 0 | none recorded | |
| #9 | 20, 3 | 0 | none recorded | |
| #11 | 115, 1 | 0 | none: `proposal` | |
| #12 | 15, 1 | 0 | none recorded | |
| #13 | 73, 1 | 0 | none: `proposal` | |
| #14 | 55, 2 | 0 | none recorded | |
| #15 | 240, 2 | 0 | none recorded | |
| #16 | 236, 6 | 0 | none recorded | |
| #17 | 16, 2 | 0 | none recorded | |
| #18 | 5, 1 | 0 | none recorded | |
| #19 | 92, 6 | 0 | none recorded | |
| #20 | 64, 3 | 0 | none recorded | |
| #21 | 10, 1 | 0 | none recorded | |
| #22 | 48, 1 | 0 | none recorded | |
| #23 | 22, 1 | 0 | none recorded | |
| #26 | 39, 1 | 0 | none recorded | |
| #27 | 26, 2 | 0 | none recorded | |
| #28 | 28, 1 | 0 | none recorded | |
| #29 | 219, 2 | 0 | none recorded | |
| #30 | 142, 8 | 0 | none recorded | |
| #32 | 261, 1 | 0 | none: `proposal` | |
| #33 | 260, 5 | 0 | none: `proposal` | |
| #34 | 149, 2 | 0 | none: `proposal` | |
| #48 | 125, 4 | 1 | REQUEST_CHANGES (1 Important, 4 Minor) | Fix commit merged with no further round. |
| #49 | 521, 2 | 2 | REQUEST_CHANGES (1 Important), then APPROVE | Round 2 reviewer wrote to this repository (see Side effects). Two Minor left by choice. |
| #50 | 227, 4 | 3 | not recorded; each round led to fixes | Severity not recorded. Follow-ups #56, #57 filed by the author, not the reviewer. |
| #51 | 136, 1 | 2 | both found the same Important | Body says the review had not returned when the PR was opened; the fix commit records the result. |
| #52 | 175, 1 | 1 | REQUEST_CHANGES (1 Important) | Miss M3: issue #59, fixed by #80. |
| #53 | 643, 3 | 3 | REQUEST_CHANGES (1 Important, 6 Minor); REQUEST_CHANGES (2 Important, 7 Minor); APPROVE (6 Minor left) | Both round 2 Importants were in the first commit (L1, L2). |
| #54 | 311, 1 | 3 | REQUEST_CHANGES x3 (3, 2, 2 Important) | Three Importants came from the previous round's fix. Round 3 fixes merged unreviewed. One Important in the first commit found only in round 3 (L3). |
| #55 | 640, 2 | 3 | REQUEST_CHANGES (6 Important, 8 Minor); REQUEST_CHANGES (1 Important, 9 Minor); APPROVE (11 Minor) | Round 2 Important was in the first commit (L4). |
| #61 | 194, 2 | 3 | rounds 1 and 2: comment accuracy only; round 3: one logic bug, one ADR contradiction | Logic bug was in the first commit (L5). ADR contradiction left to James (#63). |
| #64 | 464, 2 | 3 | REQUEST_CHANGES (1 Important); REQUEST_CHANGES (1 Important); APPROVE (Minor) | Round 2 Important came from the round 1 fix. |
| #69 | 323, 2 | 1 | APPROVE (Minor only) |  |
| #71 | 467, 3 | 1 | APPROVE (Minor only) | Miss M2: an intermittent test failure found by repeated online runs after the review. |
| #72 | 165, 7 | 2 | APPROVE, APPROVE (Minor only) |  |
| #73 | 361, 5 | 3 | rounds 1 and 2 led to fixes; round 3 APPROVE (Minor) | Round 1 Important about a file outside the diff, filed as #74. Round 2 finding came from the round 1 fix. Severity mostly unrecorded. |
| #75 | 33, 3 | 0 | none recorded | |
| #76 | 24, 2 | 0 | none recorded | |
| #77 | 376, 2 | 3 | not recorded; each round led to fixes | Miss M1: found by live probe after round 2. Probable false alarm F1 in round 1. |
| #78 | 44, 2 | 0 | none recorded | |
| #80 | 328, 6 | 3 | not recorded; each round led to fixes | Reviewer noted the workflow guard still skips the label; filed as #81, still open. |
| #82 | 192, 7 | 1 | not recorded; one finding, taken |  |
| #84 | 325, 22 | 0 | none recorded | |
| #86 | 122, 1 | 0 | none: `proposal` | |
| #87 | 737, 7 | 2 | REQUEST_CHANGES, REQUEST_CHANGES | Two round 2 findings were in the first commit (L6, L7). Final commit merged unreviewed. |
| #89 | 299, 1 | 0 | none: `proposal` | |
