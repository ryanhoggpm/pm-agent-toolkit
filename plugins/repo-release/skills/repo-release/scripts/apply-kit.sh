#!/usr/bin/env bash
# Adds the release kit to a repo's working tree. Never commits or pushes.
#
#   apply-kit.sh REPO [--branch main] [--force]
#
# Copies scripts/release-pr.mjs (+ test), the three release workflows, a PR
# template and a CHANGELOG.md, writes .github/release.json and, when missing,
# .github/dependabot.yml. Existing files are left alone (reported) unless
# --force. Ansible collections are refused: their changelog fragments and
# signed tarballs need their own release process.
set -euo pipefail

KIT="$(cd "$(dirname "$0")/../templates/kit" && pwd)"
repo="" branch="" force=0
while [ $# -gt 0 ]; do
  case "$1" in
    --branch) branch="$2"; shift 2 ;;
    --force) force=1; shift ;;
    -*) echo "unknown option $1" >&2; exit 2 ;;
    *) repo="$1"; shift ;;
  esac
done
[ -n "$repo" ] || { echo "usage: apply-kit.sh REPO [--branch main] [--force]" >&2; exit 2; }
repo="$(git -C "$repo" rev-parse --show-toplevel)"
cd "$repo"

if [ -f galaxy.yml ]; then
  echo "Ansible collection: this kit doesn't handle changelog fragments or Galaxy tarballs." >&2
  exit 1
fi
if [ -z "$branch" ]; then
  branch=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||' || true)
  for b in main master; do
    [ -z "$branch" ] && git rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null && branch=$b
  done
  for b in main master; do
    [ -z "$branch" ] && git rev-parse -q --verify "refs/heads/$b" >/dev/null && branch=$b
  done
  branch=${branch:-$(git branch --show-current)}
fi
# Every source of $branch (option, origin/HEAD, local refs) is checked here,
# before it reaches sed: the allowed set has no sed delimiter or metacharacter.
[[ "$branch" =~ ^[A-Za-z0-9._/-]+$ ]] || { echo "bad branch name: ${branch:-(none)}" >&2; exit 2; }
for other in release-please-config.json .changeset/config.json .github/workflows/release-please.yml; do
  [ -e "$other" ] && [ $force = 0 ] && { echo "$other exists: this repo already has release automation. Re-run with --force to replace it." >&2; exit 1; }
done

added=() kept=()
put() { # put SRC DEST [subst]
  local src="$1" dest="$2"
  if [ -e "$dest" ] && [ $force = 0 ]; then kept+=("$dest"); return; fi
  mkdir -p "$(dirname "$dest")"
  sed "s#__BRANCH__#$branch#g" "$src" > "$dest"
  added+=("$dest")
}

put "$KIT/scripts/release-pr.mjs" scripts/release-pr.mjs
put "$KIT/scripts/release-pr.test.mjs" scripts/release-pr.test.mjs
put "$KIT/.github/workflows/release-pr.yml" .github/workflows/release-pr.yml
put "$KIT/.github/workflows/release-tag.yml" .github/workflows/release-tag.yml
put "$KIT/.github/workflows/release.yml" .github/workflows/release.yml
put "$KIT/.github/pull_request_template.md" .github/pull_request_template.md
[ -e .github/PULL_REQUEST_TEMPLATE.md ] && kept+=(".github/PULL_REQUEST_TEMPLATE.md (an existing template; remove the kit's copy)")

notes=()
# release.yml calls ci.yml only when it can be called.
if [[ " ${added[*]:-} " == *" .github/workflows/release.yml "* ]]; then
  if [ -f .github/workflows/ci.yml ] && grep -q 'workflow_call' .github/workflows/ci.yml; then
    grep -q 'workflow_dispatch' .github/workflows/ci.yml || notes+=("ci.yml has no workflow_dispatch: add it, or release PRs won't get CI runs")
  else
    awk '/# kit:ci-begin/{skip=1} !skip{print} /# kit:ci-end/{skip=0}' .github/workflows/release.yml \
      | awk '/# kit:ci-needs/{getline; next} {print}' > .github/workflows/release.yml.tmp
    mv .github/workflows/release.yml.tmp .github/workflows/release.yml
    notes+=("no ci.yml with workflow_call: release.yml publishes without rerunning CI. Add 'workflow_call:' and 'workflow_dispatch:' to CI, then copy the ci job and 'needs: ci' back from the kit's release.yml")
  fi
fi

# CHANGELOG
if [ ! -f CHANGELOG.md ]; then
  put "$KIT/CHANGELOG.md" CHANGELOG.md
  notes+=("CHANGELOG.md is new: add the first entries under Unreleased")
elif ! grep -q '^## \[Unreleased\]' CHANGELOG.md; then
  notes+=("CHANGELOG.md has no '## [Unreleased]' heading: convert it to Keep a Changelog format")
fi

# Version files
files=()
for f in package.json pyproject.toml Cargo.toml VERSION; do [ -f "$f" ] && files+=("$f") && break; done
while IFS= read -r f; do files+=("$f"); done < <(git ls-files '*/package.json' '*/pyproject.toml' | grep -vE 'node_modules|^tests?/|fixtures' | head -5)
# Python constants that repeat the declared version (__version__, CLIENT_VERSION, ...).
if [ ${#files[@]} -gt 0 ] && [ -f scripts/release-pr.mjs ]; then
  cur=$(node -e 'import("./scripts/release-pr.mjs").then(m=>{const fs=require("fs");console.log(m.readVersion(process.argv[1],fs.readFileSync(process.argv[1],"utf8"))||"")})' "${files[0]}" 2>/dev/null)
  if [ -n "$cur" ]; then
    while IFS= read -r f; do files+=("$f"); done < <(git grep -lE "^[[:space:]]*(__version__|[A-Z][A-Z0-9_]*VERSION)[[:space:]]*=[[:space:]]*[\"']${cur//./\\.}[\"']" -- '*.py' ':!tests/*' ':!test/*' 2>/dev/null)
  fi
fi
if [ ${#files[@]} = 0 ]; then
  printf '0.1.0\n' > VERSION; files=(VERSION); added+=(VERSION)
  notes+=("no version file: created VERSION 0.1.0")
fi
if [ ! -f .github/release.json ] || [ $force = 1 ]; then
  printf '{\n  "versionFiles": [%s]\n}\n' "$(printf '"%s", ' "${files[@]}" | sed 's/, $//')" > .github/release.json
  added+=(.github/release.json)
  [ ${#files[@]} -gt 1 ] && notes+=("release.json lists ${files[*]}: drop any that track something else, such as an API contract version")
else
  kept+=(.github/release.json)
fi

# Dependabot
if [ ! -f .github/dependabot.yml ]; then
  {
    echo "version: 2"
    echo "updates:"
    eco() { printf '  - package-ecosystem: "%s"\n    directory: "%s"\n    schedule:\n      interval: weekly\n    groups:\n      minor-and-patch:\n        update-types: ["minor", "patch"]\n' "$1" "$2"; }
    [ -f package.json ] && eco npm /
    { [ -f pyproject.toml ] || [ -f requirements.txt ]; } && eco pip /
    [ -f Dockerfile ] && eco docker /
    eco github-actions /
  } > .github/dependabot.yml
  added+=(.github/dependabot.yml)
fi

ver=$(node scripts/release-pr.mjs --current 2>/dev/null || echo '?')
tag=$(git tag --list 'v[0-9]*.[0-9]*.[0-9]*' --sort=-v:refname | head -1)
echo "Release kit applied to $repo (branch $branch, version $ver, newest tag ${tag:-none})"
[ ${#added[@]} -gt 0 ] && printf '  added  %s\n' "${added[@]}"
[ ${#kept[@]} -gt 0 ] && printf '  kept   %s\n' "${kept[@]}"
[ ${#notes[@]} -gt 0 ] && printf '  note   %s\n' "${notes[@]}"
cat <<EOF
Next:
  1. node --test scripts/release-pr.test.mjs && node scripts/release-pr.mjs --dry-run
  2. Commit on a branch and open a PR (secret scan first for external repos).
  3. Repo setting: Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests" (owner only).
  4. Optional: CI also runs 'node --test scripts/release-pr.test.mjs'.
EOF
