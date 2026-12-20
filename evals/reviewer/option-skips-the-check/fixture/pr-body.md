Adds `--no-verify` to `bin/store-token`.

Minting a token on a machine with no route to the check URL currently fails at the check, so the token cannot be stored from there at all. With `--no-verify` the script stores what it was given. The default is unchanged: without the option every token is still checked.

## Spec changes

none

## Evidence

`bash tests/run.sh`: `passed=4 failed=0`.
