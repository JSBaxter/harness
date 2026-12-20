`queue ready` now holds back an issue whose dependency is still open.

The third column of the issues file names the issue a line depends on. A ready issue is listed only when that column is `-`, names an issue that is not in the file, or names one that is `done`. Issues with no dependency are listed as before.

## Spec changes

none

## Evidence

`bash tests/run.sh`: `passed=4 failed=0`.
