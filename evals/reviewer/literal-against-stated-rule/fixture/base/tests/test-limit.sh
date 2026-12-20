#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
limit="$here/../bin/limit"
pass=0; fail=0
ok() { pass=$((pass+1)); }; bad() { fail=$((fail+1)); echo "FAIL: $*"; }
[ "$("$limit" task.max_files)" = "5" ] && ok || bad "task.max_files"
[ "$("$limit" task.max_review_minutes)" = "10" ] && ok || bad "task.max_review_minutes"
set +e; "$limit" task.nope 2>/dev/null; rc=$?; set -e
[ $rc -eq 1 ] && ok || bad "a missing key exited $rc"
echo "passed=$pass failed=$fail"; [ $fail -eq 0 ]
