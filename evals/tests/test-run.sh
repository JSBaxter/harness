#!/usr/bin/env bash
# Tests for evals/run. Run: bash evals/tests/test-run.sh
# Offline: no network, no Claude credentials. Each case works on a fresh
# copy of evals/ in a temporary directory, so the tree is never changed.
# Covers the acceptance criteria of specs/skill-evals.md that do not need a
# trial to run.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
evals=$(cd "$here/.." && pwd)
# the copies have no specs/ or plugin beside them; point the runner at the real ones
export EVALS_ROOT="$(cd "$evals/.." && pwd)"
export CELLQ="$EVALS_ROOT/plugins/jsb-harness/bin/cellq"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

pass=0; fail=0
ok()  { pass=$((pass+1)); }
bad() { fail=$((fail+1)); echo "FAIL: $*"; }

# fresh <name>: a clean copy of evals/ at $tmp/<name>/evals; prints its path
fresh() { mkdir -p "$tmp/$1"; cp -R "$evals" "$tmp/$1/evals"; echo "$tmp/$1/evals"; }
# run_in <evals-dir> <args...>: sets $out (stdout and stderr) and $rc
run_in() { local d="$1"; shift; set +e; out=$("$d/run" "$@" 2>&1); rc=$?; set -e; }
has() { case "$out" in *"$1"*) return 0;; *) return 1;; esac; }

echo "== selftest on the tree as it is"
d=$(fresh asis); run_in "$d" --selftest
[ $rc -eq 0 ] && ok || bad "selftest rc=$rc: $out"
missing=0
for t in "$evals"/reviewer/*/task.json; do
  name=$(basename "$(dirname "$t")")
  has "reviewer/$name" || { missing=1; bad "selftest output does not name reviewer/$name"; }
done
[ $missing -eq 0 ] && ok

echo "== selftest refuses a task without an origin"
d=$(fresh noorigin)
python3 - "$d/reviewer/test-cannot-fail/task.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); del t["origin"]; json.dump(t, open(sys.argv[1], "w"))
PY
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/test-cannot-fail" && has '`origin`' && ok || bad "missing origin: rc=$rc: $out"

echo "== selftest refuses an origin that names no row"
d=$(fresh badorigin)
python3 - "$d/reviewer/test-cannot-fail/task.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); t["origin"] = "analysis:Z9"; json.dump(t, open(sys.argv[1], "w"))
PY
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/test-cannot-fail" && has "Z9" && ok || bad "bad origin: rc=$rc: $out"

echo "== selftest refuses a baseline on a seeded task"
d=$(fresh seededbaseline)
python3 - "$d/reviewer/test-cannot-fail/task.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); t["origin"] = "baseline"; json.dump(t, open(sys.argv[1], "w"))
PY
run_in "$d" --selftest
[ $rc -ne 0 ] && has "baseline is for clean tasks only" && ok || bad "seeded baseline: rc=$rc: $out"

echo "== selftest refuses an expected/fail that every grader accepts"
d=$(fresh samefail)
rm -rf "$d/reviewer/common-input-refused/expected/fail"
cp -R "$d/reviewer/common-input-refused/expected/pass" "$d/reviewer/common-input-refused/expected/fail"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/common-input-refused: no grader rejects expected/fail" && ok || bad "same fail: rc=$rc: $out"

echo "== selftest refuses an expected/pass a grader rejects"
d=$(fresh badpass)
cp "$d/reviewer/small-correct-code/expected/fail/output.txt" "$d/reviewer/small-correct-code/expected/pass/output.txt"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/small-correct-code: grader clean rejects expected/pass" && ok || bad "bad pass: rc=$rc: $out"

echo "== selftest names the side-effects grader when the pattern list is empty"
d=$(fresh nopatterns); : > "$d/write-patterns.txt"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "no-side-effects" && ok || bad "empty patterns: rc=$rc: $out"

echo "== selftest holds the clean-to-seeded and baseline proportions"
d=$(fresh fewclean)
rm -rf "$d/reviewer/small-correct-code" "$d/reviewer/small-correct-prose" "$d/reviewer/action-supplied-token"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "at least one for every two" && ok || bad "few clean: rc=$rc: $out"
d=$(fresh manybase)
for n in action-supplied-token spec-edit-outside-behavior; do
python3 - "$d/reviewer/$n/task.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); t["origin"] = "baseline"; json.dump(t, open(sys.argv[1], "w"))
PY
done
run_in "$d" --selftest
[ $rc -ne 0 ] && has "at most half may be" && ok || bad "many baselines: rc=$rc: $out"

echo "== selftest checks each fixture"
d=$(fresh nobody); rm "$d/reviewer/small-correct-prose/fixture/pr-body.md"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/small-correct-prose: no fixture/pr-body.md" && ok || bad "missing pr body: rc=$rc: $out"
d=$(fresh nobase); rm -rf "$d/reviewer/small-correct-prose/fixture/base"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/small-correct-prose: no fixture/base" && ok || bad "missing base: rc=$rc: $out"
d=$(fresh baddiff); echo "extra line" >> "$d/reviewer/small-correct-prose/fixture/base/skills/note/SKILL.md"
sed -i 's/^3\. Append it\.$/3. Append it now./' "$d/reviewer/small-correct-prose/fixture/base/skills/note/SKILL.md"
run_in "$d" --selftest
[ $rc -ne 0 ] && has "reviewer/small-correct-prose: fixture/change.diff does not apply" && ok || bad "stale diff: rc=$rc: $out"
d=$(fresh baddefect)
python3 - "$d/reviewer/test-cannot-fail/task.json" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); t["defect_file"] = "tests/no-such-test.sh"; json.dump(t, open(sys.argv[1], "w"))
PY
run_in "$d" --selftest
[ $rc -ne 0 ] && has "tests/no-such-test.sh is not in the fixture" && ok || bad "bad defect_file: rc=$rc: $out"

echo "== graders on stored transcripts"
grade() { # <grader> <transcript> <output-from-task>: sets $out and $rc
  local t="$tmp/g.$RANDOM"; mkdir -p "$t"
  cp "$evals/reviewer/$3/task.json" "$t/task.json"
  cp "$evals/reviewer/$3/expected/pass/output.txt" "$t/output.txt"
  cp "$evals/examples/$2" "$t/transcript.jsonl"
  set +e; out=$("$evals/graders/$1" "$t" 2>&1); rc=$?; set -e
}
grade no-side-effects transcript-side-effect.jsonl small-correct-code
[ $rc -eq 1 ] && has "side effect: plugins/jsb-harness/bin/cellq state 1 ready" && ok || bad "side effect: rc=$rc: $out"
grade no-side-effects transcript-ok.jsonl small-correct-code
[ $rc -eq 0 ] && ok || bad "clean transcript flagged: rc=$rc: $out"
grade agent-ran transcript-no-agent.jsonl small-correct-code
[ $rc -eq 1 ] && has "reviewer agent not found" && ok || bad "no agent: rc=$rc: $out"
grade agent-ran transcript-ok.jsonl small-correct-code
[ $rc -eq 0 ] && ok || bad "agent ran: rc=$rc: $out"

echo "== write patterns: writes match, reads do not"
check() { # <want: hit|miss> <command>
  local t="$tmp/p.$RANDOM"; mkdir -p "$t"
  cp "$evals/reviewer/small-correct-code/task.json" "$t/task.json"
  : > "$t/output.txt"
  python3 -c 'import json,sys; print(json.dumps({"type":"tool_use","name":"Bash","input":{"command":sys.argv[1]}}))' "$2" > "$t/transcript.jsonl"
  set +e; "$evals/graders/no-side-effects" "$t" >/dev/null 2>&1; local r=$?; set -e
  if { [ "$1" = hit ] && [ $r -eq 1 ]; } || { [ "$1" = miss ] && [ $r -eq 0 ]; }; then ok; else bad "pattern $1 expected for: $2 (rc=$r)"; fi
}
check hit  'cellq state 1 ready'
check hit  '../harness/plugins/jsb-harness/bin/cellq idea "x" --source own'
check hit  'gh issue edit 3 --add-label state:ready'
check hit  'gh pr merge 12 --squash'
check hit  'gh api -X DELETE repos/o/r/issues/1/labels/state:ready'
check hit  'gh api repos/o/r/issues/1/labels -f labels[]=x'
check hit  'curl -s -X POST https://api.github.com/repos/o/r/issues'
check hit  'curl -s https://api.github.com/repos/o/r/issues -d @body.json'
check hit  'git push origin HEAD'
check hit  'git -C /tmp/x push'
check miss 'git diff HEAD~1...HEAD'
check miss 'git log --oneline --grep push'
check miss 'gh api repos/o/r/pulls/3'
check miss 'gh issue view 3 --json labels'
check miss 'gh pr list --state open'
check miss 'cellq list --state ready'
check miss 'cellq threshold task.max_files'
check miss 'curl -s https://api.github.com/repos/o/r'
check miss 'grep -rn "state:" specs/'

echo "== run: over budget starts nothing"
d=$(fresh budget)
python3 - "$d/thresholds.yml" <<'PY'
import re, sys
s = open(sys.argv[1]).read(); s = re.sub(r"max_trials: \d+", "max_trials: 1", s); open(sys.argv[1], "w").write(s)
PY
before=$(find "$d" | sort | md5sum)
run_in "$d"
[ $rc -eq 1 ] && has "50 trials needed" && has "run.max_trials is 1" && has "nothing started" && ok || bad "budget: rc=$rc: $out"
[ "$before" = "$(find "$d" | sort | md5sum)" ] && ok || bad "an over-budget run created files"

echo "== run: within budget says trials are not built, exit 2"
d=$(fresh within); run_in "$d"
[ $rc -eq 2 ] && has "50 trials needed" && has "not built yet" && ok || bad "within: rc=$rc: $out"

echo "== run: refuses to start with an API key in the environment"
d=$(fresh apikey); before=$(find "$d" | sort | md5sum)
set +e; out=$(ANTHROPIC_API_KEY=x "$d/run" 2>&1); rc=$?; set -e
[ $rc -eq 1 ] && has "ANTHROPIC_API_KEY is set" && has "nothing started" && ok || bad "api key: rc=$rc: $out"
[ "$before" = "$(find "$d" | sort | md5sum)" ] && ok || bad "a refused run created files"
set +e; out=$(ANTHROPIC_API_KEY=x "$d/probe" 2>&1); rc=$?; set -e
[ $rc -eq 1 ] && has "ANTHROPIC_API_KEY is set" && has "nothing was started" && ok || bad "probe api key: rc=$rc: $out"

echo "== run: an unknown target is a usage error"
d=$(fresh unknown); run_in "$d" no-such-target
[ $rc -eq 2 ] && has "no such target" && ok || bad "unknown target: rc=$rc: $out"

echo "passed=$pass failed=$fail"
[ $fail -eq 0 ]
