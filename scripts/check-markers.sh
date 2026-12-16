#!/usr/bin/env bash
# Company-marker gate: published content must contain no employer-specific
# names, products, internal paths, or private network addresses.
#
# Generic patterns live here. Employer-specific patterns never do: they come
# from a gitignored .markers.local (one extended regex per line, # comments)
# or, in CI, from the MARKER_PATTERNS secret. See .markers.example.
#
# Scans every file git would publish, this script and the workflows included.
set -euo pipefail
cd "$(dirname "$0")/.."

# The one-letter brackets keep each pattern from matching its own source line.
GENERIC='\b10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\b|\b192\.168\.|\b172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3}\b|/home/[a-z]|/mnt/c/User[s]|context-librar[y]|reference-file[s]'

LOCAL=""
if [ -n "${MARKER_PATTERNS:-}" ]; then
  LOCAL=$(printf '%s\n' "$MARKER_PATTERNS" | grep -vE '^\s*(#|$)' | paste -sd'|' - || true)
elif [ -f .markers.local ]; then
  LOCAL=$(grep -vE '^\s*(#|$)' .markers.local | paste -sd'|' - || true)
else
  echo "markers: no .markers.local or MARKER_PATTERNS; checking generic patterns only"
fi

PATTERN="$GENERIC"
[ -n "$LOCAL" ] && PATTERN="$GENERIC|$LOCAL"

# An invalid regex makes grep fail on every file, which would read as no hits.
rc=0
printf '' | grep -E "$PATTERN" >/dev/null 2>&1 || rc=$?
if [ "$rc" -gt 1 ]; then
  echo "MARKER GATE BROKEN: a marker pattern is not a valid extended regex"
  exit 2
fi

# -i so a name can't slip through on case.
# marker-patterns.yaml defines scanner regexes, so it matches by design.
hits=$(git ls-files -z --cached --others --exclude-standard -- ':!*marker-patterns.yaml' \
  | xargs -0 grep -InEi -- "$PATTERN" /dev/null 2>/dev/null || true)

if [ -n "$hits" ]; then
  if [ -n "${CI:-}" ]; then
    # CI logs on a public repo are public: name the place, not the text.
    printf '%s\n' "$hits" | cut -d: -f1,2
  else
    printf '%s\n' "$hits"
  fi
  echo "MARKER VIOLATION: employer-specific or private content found (lines above)"
  exit 1
fi
echo "markers: OK"
