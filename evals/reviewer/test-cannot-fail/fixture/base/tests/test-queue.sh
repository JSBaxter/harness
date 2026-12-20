#!/usr/bin/env bash
# Tests for bin/queue.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
queue="$here/../bin/queue"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0
ok() { pass=$((pass+1)); }; bad() { fail=$((fail+1)); echo "FAIL: $*"; }
# has <output> <number>: the output has that number on a line of its own
has() { printf '%s\n' "$1" | grep -qx "$2"; }

printf '3\tready\t-\n4\tblocked\t-\n5\tready\t-\n' > "$tmp/plain.tsv"

# ready issues are listed in file order; others are not
out=$("$queue" ready "$tmp/plain.tsv") || bad "ready exited $?"
[ "$out" = "$(printf '3\n5')" ] && ok || bad "ready printed: $out"
has "$out" 4 && bad "a blocked issue was listed" || ok

# a missing file is an error
set +e; "$queue" ready "$tmp/none.tsv" 2>/dev/null; rc=$?; set -e
[ $rc -eq 1 ] && ok || bad "a missing file exited $rc"

echo "passed=$pass failed=$fail"; [ $fail -eq 0 ]
