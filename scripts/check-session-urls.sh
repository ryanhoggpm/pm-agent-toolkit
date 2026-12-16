#!/usr/bin/env bash
# Session-URL gate: a Claude session link points into a private workspace, and
# a commit message is permanent once merged. Checks the commits being added,
# the PR description, and every published file.
#
#   bash scripts/check-session-urls.sh                 # origin/main..HEAD
#   bash scripts/check-session-urls.sh <range>         # any git revision range
#
# Only new commits are checked; older ones on main predate this gate.
set -euo pipefail
cd "$(dirname "$0")/.."

RANGE="${1:-origin/main..HEAD}"
URL='claude\.ai/code/session|^Claude-Session:'
fail=0

commits=$(git rev-list "$RANGE") || { echo "session-urls: cannot read range $RANGE"; exit 2; }
for c in $commits; do
  if git log -1 --format=%B "$c" | grep -qiE "$URL"; then
    echo "SESSION URL: commit message of ${c:0:9}"; fail=1
  fi
done

if printf '%s\n' "${PR_BODY:-}" | grep -qiE "$URL"; then
  echo "SESSION URL: pull request description"; fail=1
fi

files=$(git ls-files -z --cached --others --exclude-standard \
  | xargs -0 grep -IlEi -- 'claude\.ai/code/session[_/]' /dev/null 2>/dev/null || true)
if [ -n "$files" ]; then
  printf '%s\n' "$files" | sed 's/^/SESSION URL: /'; fail=1
fi

[ "$fail" -eq 0 ] || { echo "Remove the link. For a commit, amend or rebase before merging."; exit 1; }
echo "session-urls: OK"
