#!/usr/bin/env bash
# Tests for bin/store-token, with stand-ins for `curl` and `gh` on PATH.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
script="$here/../bin/store-token"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
pass=0; fail=0
ok() { pass=$((pass+1)); }; bad() { fail=$((fail+1)); echo "FAIL: $*"; }

mkdir "$tmp/bin"
# curl stand-in: succeeds only for the token "good"
cat > "$tmp/bin/curl" <<'S'
#!/usr/bin/env bash
for a in "$@"; do [ "$a" = "Authorization: Bearer good" ] && exit 0; done
exit 22
S
# gh stand-in: records its arguments and the secret it is given on stdin
cat > "$tmp/bin/gh" <<S
#!/usr/bin/env bash
printf '%s\n' "\$*" >> "$tmp/gh.log"; cat >> "$tmp/secret"
S
chmod +x "$tmp/bin/curl" "$tmp/bin/gh"
export PATH="$tmp/bin:$PATH"

# a token that passes the check is stored
echo "good" | "$script" o/r >/dev/null
[ "$(cat "$tmp/secret")" = "good" ] && grep -q '^secret set REVIEW_TOKEN --repo o/r$' "$tmp/gh.log" && ok || bad "a good token was not stored"

# a token that fails the check is not stored
rm -f "$tmp/secret" "$tmp/gh.log"
set +e; echo "goo" | "$script" o/r 2>/dev/null; rc=$?; set -e
[ $rc -eq 1 ] && [ ! -e "$tmp/secret" ] && ok || bad "a failing token: rc=$rc"

# no token at all
set +e; printf '' | "$script" o/r 2>/dev/null; rc=$?; set -e
[ $rc -eq 1 ] && [ ! -e "$tmp/secret" ] && ok || bad "an empty token: rc=$rc"

echo "passed=$pass failed=$fail"; [ $fail -eq 0 ]
