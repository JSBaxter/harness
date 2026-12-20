#!/usr/bin/env bash
# Tests for bin/mint-review-token.
# Run: bash plugins/jsb-harness/bin/tests/test-mint-review-token.sh
# Offline: stand-ins for `claude` and `gh` play the sign-in, so no account,
# network or repository is touched. The stand-in `claude` draws its screen
# with colour and cursor moves, as the real one does.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
mint="$here/../mint-review-token"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export XDG_RUNTIME_DIR="$tmp/run"; mkdir -p "$XDG_RUNTIME_DIR"
export MINT_CLAUDE="$tmp/claude" MINT_GH="$tmp/gh" FAKE_OUT="$tmp/out"
mkdir -p "$FAKE_OUT"
token="sk-ant-oat01-$(printf 'Ab3_-%.0s' {1..20})"
url="https://claude.ai/oauth/authorize?code=true&client_id=abc&state=$(printf 'x%.0s' {1..300})"

cat >"$tmp/claude" <<FAKE
#!/usr/bin/env bash
if [ "\${1:-}" = "-p" ]; then
  [ "\${CLAUDE_CODE_OAUTH_TOKEN:-}" = "$token" ] && [ ! -e "$tmp/verify-fails" ] && { echo ok; exit 0; }
  echo "401 bad token \${CLAUDE_CODE_OAUTH_TOKEN:-}" >&2; exit 1
fi
[ "\${FAKE_NO_URL:-}" = 1 ] && { echo "Sign-in is unavailable"; exit 1; }
printf '\033[1mBrowser\033[1Cdidn'"'"'t\033[1Copen?\033[0m\r\n\033]8;;$url\007$url\033]8;;\007\r\n\033[2mPaste\033[1Ccode\033[0m\r\n> '
read -r code
if [ "\$code" = short-tail-code ]; then
  printf '\r\nYour token:\r\n${token:0:108}\r\n${token:108}\r\n'; sleep 5
elif [ "\$code" = framed-code ]; then
  printf '\r\n| ${token:0:60} |\r\n| ${token:60} |\r\n'; sleep 5
elif [ "\$code" = joined-code ]; then
  printf '\r\n$token\033[1B\033[GStore\033[1Cthis\033[1Ctoken\r\n'; sleep 5
elif [ "\$code" = split-code ]; then
  printf '\r\nYour token:\r\n${token:0:60}\r\n${token:60}\r\n'; sleep 5
elif [ "\$code" = new-format-code ]; then
  printf '\r\nYour token:\r\nant_oauth_NEWFORMATSECRET1234567890\r\ntail-SECRETTAILSECRET\r\n'; sleep 5
elif [ "\$code" = good-code ]; then
  printf '\r\n\033[32mYour\033[1Ctoken:\033[0m\r\n\r\n$token\r\n\r\nStore it safely.\r\n'; sleep 5
else
  printf '\r\n\033[31mInvalid\033[1Cauthorization\033[1Ccode.\033[1CPlease\033[1Ctry\033[1Cagain\033[0m\r\n'; sleep 5
fi
FAKE
cat >"$tmp/gh" <<'FAKE'
#!/usr/bin/env bash
[ "${FAKE_GH_FAIL:-}" = 1 ] && { echo "HTTP 403: Resource not accessible" >&2; exit 1; }
echo "$*" >"$FAKE_OUT/gh-args"; cat >"$FAKE_OUT/gh-stdin"
FAKE
chmod +x "$tmp/claude" "$tmp/gh"

pass=0; fail=0
ok()  { pass=$((pass+1)); }
bad() { fail=$((fail+1)); echo "FAIL: $*"; }
check() { local what="$1"; shift; if "$@"; then ok; else bad "$what"; fi; }
reset() { "$mint" cancel --repo o/r >/dev/null; rm -rf "$FAKE_OUT"/* "$XDG_RUNTIME_DIR"/* "$tmp/verify-fails"; }
no_leak() { ! grep -rqsE "sk-ant-oat01|Ab3_-Ab3|NEWFORMATSECRET|SECRETTAIL" "$XDG_RUNTIME_DIR" "$tmp/stdout" "$tmp/stderr"; }

# 1. The whole flow: link out, code in, token checked and stored.
reset
got=$("$mint" start --repo o/r)
check "start prints the link unbroken" [ "$got" = "$url" ]
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "finish exits 0 (rc=$rc: $(cat "$tmp/stderr"))" [ $rc -eq 0 ]
check "finish reports the secret" grep -q "CLAUDE_CODE_OAUTH_TOKEN set on o/r" "$tmp/stdout"
check "gh got the exact token" [ "$(cat "$FAKE_OUT/gh-stdin")" = "$token" ]
check "gh was told the secret and repo" [ "$(cat "$FAKE_OUT/gh-args")" = "secret set CLAUDE_CODE_OAUTH_TOKEN --repo o/r" ]
check "the token is not printed or left on disk" no_leak
check "the state is cleaned up" [ ! -e "$XDG_RUNTIME_DIR/mint-review-token/o__r" ]

# 2. A wrong code: exit 1, nothing stored, the reason passed on.
reset
"$mint" start --repo o/r >/dev/null
set +e; echo bad-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a wrong code exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "a wrong code says why, words intact" grep -q "Invalid authorization code. Please try again" "$tmp/stderr"
check "a wrong code is not echoed back" bash -c "! grep -q bad-code '$tmp/stderr'"
check "a wrong code stores nothing" [ ! -e "$FAKE_OUT/gh-stdin" ]

# 3. A token that fails its check is not stored, and is not shown.
reset
touch "$tmp/verify-fails"
"$mint" start --repo o/r >/dev/null
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a failed check exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "a failed check stores nothing" [ ! -e "$FAKE_OUT/gh-stdin" ]
check "a failed check does not show the token" no_leak

# 4. --secret.
reset
"$mint" start --repo o/r --secret OTHER >/dev/null
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "--secret exits 0 (rc=$rc)" [ $rc -eq 0 ]
check "--secret names the secret" grep -q "secret set OTHER" "$FAKE_OUT/gh-args"

# 5. gh refusing: exit 1 with gh's reason.
reset
FAKE_GH_FAIL=1 "$mint" start --repo o/r >/dev/null
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a gh refusal exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "a gh refusal passes on the reason" grep -q "403" "$tmp/stderr"

# 6. No link: start fails at once with what claude said.
reset
set +e; FAKE_NO_URL=1 "$mint" start --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "no link exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "no link passes on what claude said" grep -q "unavailable" "$tmp/stderr"

# 7. A token cut by a line break is refused, never stored short.
reset
"$mint" start --repo o/r >/dev/null
set +e; echo split-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a split token exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "a split token says so" grep -q "split across lines" "$tmp/stderr"
check "a split token stores nothing" [ ! -e "$FAKE_OUT/gh-stdin" ]
check "a split token is not shown" no_leak

# 8. A token in a format this script does not know is not quoted back.
reset
"$mint" start --repo o/r >/dev/null
set +e; echo new-format-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "an unknown token format exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "an unknown token format still quotes the screen" grep -q "Your token" "$tmp/stderr"
check "an unknown token format is not shown" no_leak
check "the code is not shown" bash -c "! grep -q new-format-code '$tmp/stderr'"

# 8b. A token misread from the screen is never stored: the check stops it.
for shape in short-tail-code framed-code; do
  reset
  "$mint" start --repo o/r >/dev/null
  set +e; echo $shape | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
  check "$shape exits 1 (rc=$rc)" [ $rc -eq 1 ]
  check "$shape stores nothing" [ ! -e "$FAKE_OUT/gh-stdin" ]
  check "$shape shows no token" no_leak
done
# A token followed by text placed with cursor moves is still read whole.
reset
"$mint" start --repo o/r >/dev/null
set +e; echo joined-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a token run up against other text is read whole (rc=$rc: $(cat "$tmp/stderr"))" [ "$(cat "$FAKE_OUT/gh-stdin" 2>/dev/null)" = "$token" ]

# 8c. gh echoing the secret in an error does not put it in the message.
reset
cat >"$tmp/gh-echo" <<'FAKE'
#!/usr/bin/env bash
echo "error: could not store $(cat)" >&2; exit 1
FAKE
chmod +x "$tmp/gh-echo"
MINT_GH="$tmp/gh-echo" "$mint" start --repo o/r >/dev/null
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "a gh error exits 1 (rc=$rc)" [ $rc -eq 1 ]
check "a gh error that echoes the token does not show it" no_leak

# 8d. Starts at the same moment: one goes ahead, cancel stops everything.
reset
for i in 1 2 3 4 5 6; do "$mint" start --repo o/r >"$tmp/race-$i" 2>/dev/null & done; wait
check "one of six parallel starts wins" [ "$(cat "$tmp"/race-* | grep -c authorize)" -eq 1 ]
"$mint" cancel --repo o/r >/dev/null; sleep 0.5
check "nothing is left after cancel" bash -c "! pgrep -f '[m]int-review-token start --repo o/r' >/dev/null && ! pgrep -f '$tmp/claude [s]etup-token' >/dev/null"

# 8e. The background process dying mid-finish is noticed, and the code removed.
reset
"$mint" start --repo o/r >/dev/null
( sleep 1; kill -9 "$(cat "$XDG_RUNTIME_DIR/mint-review-token/o__r/pid")" ) &
cat >"$tmp/slow-code" <<<"never-answered-code"
set +e; SECONDS=0; "$mint" finish --repo o/r <"$tmp/slow-code" >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; took=$SECONDS; set -e
check "a dead background process ends finish quickly (rc=$rc, ${took}s)" [ $rc -eq 1 -a $took -lt 20 ]
check "no code is left on disk" [ ! -e "$XDG_RUNTIME_DIR/mint-review-token/o__r" ]
pkill -f "$tmp/claude [s]etup-token" || true

# 9. A pid file left by a dead sign-in is not trusted.
reset
mkdir -p "$XDG_RUNTIME_DIR/mint-review-token/o__r"
sleep 300 & bystander=$!
echo "$bystander" >"$XDG_RUNTIME_DIR/mint-review-token/o__r/pid"
echo x >"$XDG_RUNTIME_DIR/mint-review-token/o__r/url"
"$mint" cancel --repo o/r >/dev/null
check "cancel leaves an unrelated process alone" kill -0 "$bystander"
mkdir -p "$XDG_RUNTIME_DIR/mint-review-token/o__r"; echo "$bystander" >"$XDG_RUNTIME_DIR/mint-review-token/o__r/pid"; echo x >"$XDG_RUNTIME_DIR/mint-review-token/o__r/url"
set +e; echo good-code | "$mint" finish --repo o/r >"$tmp/stdout" 2>"$tmp/stderr"; rc=$?; set -e
check "finish on a dead sign-in exits 1 at once (rc=$rc)" [ $rc -eq 1 ]
check "finish on a dead sign-in leaves no code on disk" [ ! -e "$XDG_RUNTIME_DIR/mint-review-token/o__r" ]
mkdir -p "$XDG_RUNTIME_DIR/mint-review-token/o__r"; echo "$bystander" >"$XDG_RUNTIME_DIR/mint-review-token/o__r/pid"
got=$("$mint" start --repo o/r)
check "start replaces a dead sign-in" [ "$got" = "$url" ]
check "start leaves an unrelated process alone" kill -0 "$bystander"
kill "$bystander"
set +e; "$mint" start --repo o/r --secret=--body >/dev/null 2>"$tmp/stderr"; rc=$?; set -e
check "a bad --secret exits 2 (rc=$rc)" [ $rc -eq 2 ]

# 10. Order and usage.
reset
set +e; echo x | "$mint" finish --repo o/r >/dev/null 2>"$tmp/stderr"; rc=$?; set -e
check "finish before start exits 2 (rc=$rc)" [ $rc -eq 2 ]
"$mint" start --repo o/r >/dev/null
set +e; "$mint" start --repo o/r >/dev/null 2>"$tmp/stderr"; rc=$?; set -e
check "a second start is refused (rc=$rc)" [ $rc -eq 2 ]
pid=$(cat "$XDG_RUNTIME_DIR/mint-review-token/o__r/pid")
"$mint" cancel --repo o/r >/dev/null
sleep 1
check "cancel stops the background process" bash -c "! kill -0 $pid 2>/dev/null"
check "cancel stops the sign-in program" bash -c "! pgrep -f '$tmp/claude [s]etup-token' >/dev/null"
set +e; "$mint" start --repo not-a-repo >/dev/null 2>"$tmp/stderr"; rc=$?; set -e
check "a bad --repo exits 2 (rc=$rc)" [ $rc -eq 2 ]

echo "passed $pass, failed $fail"
[ $fail -eq 0 ]
