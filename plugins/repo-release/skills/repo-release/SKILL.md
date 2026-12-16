---
name: repo-release
description: Keep version tags honest across the git repos you own. Audits for stale tags, version files that disagree with tags, and missing changelogs, then adds a release kit that turns an Unreleased changelog section into a standing release PR, a tag, and a GitHub Release. Use when checking whether release tags are current, setting up releases for a new or existing repo, or cutting a release. Do NOT use for writing customer-facing release notes; use /tech-writer instead.
compatibility: Claude Code or Cowork with git and Python 3.9+. The release kit targets GitHub Actions and needs Node 20+, bash, and the gh CLI.
---

# Repo Release

Every repo you own ends up with a `vX.Y.Z` tag that matches its default branch, an open release PR that would make it match, or a recorded reason it doesn't version at all. The failure this prevents: work merges for weeks while the newest tag stays put, so anyone who installs by tag never gets it.

## Hard rules

1. **An audit changes nothing.** It proposes one action per repo. Each `init` or `cut` is its own approval.
2. **The user merges, tags, and pushes.** Stop for an explicit yes before any of the three; approval for one repo never carries to the next.
3. **Version files change only in a release PR**, never in a feature PR.
4. **Don't replace release automation that works.** release-please, Changesets, or a release script stays unless the user says to swap it.

## Read first

| Source | Path | What to extract |
|---|---|---|
| Versioning policy | `references/versioning-policy.md` | Which changelog heading sets which bump, when to release |
| Audit config | `~/.config/repo-release/config.json` (user-filled; start from `templates/config.example.json`) | Folders to scan, owners whose repos count, exempt repos and why |
| Report format | `templates/audit-report.md` | Verdicts and the action each one calls for |
| The target repo | its `CHANGELOG.md`, workflows, and version files | What exists already, so the kit doesn't duplicate it |

No config yet: run `status` on one repo, or ask for the folders and owners and write the config.

## Modes

```
/repo-release audit [--fetch]   every owned repo, worst first
/repo-release status [path]     one repo, the current one by default
/repo-release init <path>       add the release kit to a repo
/repo-release cut <path>        walk a manual release for a repo without the kit
```

`${CLAUDE_SKILL_DIR}` below is this skill's folder; Claude Code fills it in.

### audit and status

1. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/audit.py"`, with a path for `status`. Add `--fetch` to refresh remotes first. It reads each repo's remote default branch, not the working tree, so a stale checkout can't cause a false mismatch.
2. Report per `templates/audit-report.md`, worst first. Say which rows were "fetched Nd ago"; those may be out of date.

### init

1. Confirm the user owns the repo's releases. Check for existing automation; the script stops if it finds some.
2. Branch from the fresh remote default branch, then run `bash "${CLAUDE_SKILL_DIR}/scripts/apply-kit.sh" <path>`. It edits the working tree only and prints `added`, `kept`, and `note` lines. Resolve every note:
   - **No callable CI:** add `workflow_call:` and `workflow_dispatch:` to `ci.yml` and copy the `ci` job back into `release.yml`, or accept releases that don't rerun CI.
   - **Several version files:** confirm in `.github/release.json` that they move together. Any JSON file with a top-level `version` works, including a plugin's `plugin.json`.
   - **Changelog in another format:** convert it to Keep a Changelog, keeping released history under versioned headings.
3. Add the first **Unreleased** entries. A repo that has never been tagged ships the version it already declares.
4. Verify: `node --test scripts/release-pr.test.mjs`, then `node scripts/release-pr.mjs --dry-run`.
5. Scan for secrets, commit, and open a PR. Tell the user to turn on **Settings > Actions > General > Allow GitHub Actions to create and approve pull requests**. That grants a permission, so it's theirs to do.
6. After merge, confirm the release PR opened as `chore(release): X.Y.Z` and that CI ran on `release/next`.

From then on: merge work with a changelog line, and merge the release PR when it should ship. The kit tags the merge commit and publishes the release.

### cut

Pick X.Y.Z from the policy's bump table. Bump every version file, rename **Unreleased** to `[X.Y.Z] - YYYY-MM-DD` under a fresh **Unreleased**, and open a PR. After the user merges it, tag the merge commit, push the tag, and confirm the release published. Then offer `init`, so the next one takes a single merge.

## Worked example (fictional)

A PM at Coppermine Systems asks whether the team's release tags are current. The audit finds five repos:

> | Repo | Verdict | State | Proposed action |
> |---|---|---|---|
> | `port-export` | MISMATCH | `pyproject.toml` 0.4.0, newest tag v0.5.0 | The v0.5.0 bump was never committed. Set the file to 0.5.0 |
> | `fleet-cli` | RELEASE-DUE | 11 commits since v1.2.0 (2026-04-02), Unreleased has entries | Cut 1.3.0, then `init` |
> | `rack-labels` | NO-TAGS | `package.json` 0.1.0, never tagged | `init` before anyone installs it |
>
> Two more are current. `rack-labels` was last fetched 34 days ago, so rerun with `--fetch` before acting on it.

The PM approves `init` on `fleet-cli` only. The kit goes in on a branch, and after merge a release PR titled `chore(release): 1.3.0` appears, because Unreleased has an **Added** entry.

## Don't rationalize

| If you're thinking | Do this instead |
|---|---|
| "The tag is obviously just behind, I'll push one" | A pushed tag publishes. Propose it and wait. |
| "The version file is wrong, I'll fix it in this feature PR" | That's how tags and files drift apart. Put it in a release PR. |
| "It's only a dependency update, skip the changelog" | Right for Dependabot and Renovate PRs, since the kit lists them. Anything users notice gets a line. |

## Exit checklist

- [ ] Audit read remote default branches, and stale rows are called out
- [ ] Every flagged repo has one concrete proposed action, and nothing changed without approval
- [ ] `init`: every `note` line resolved, kit tests and dry run pass, the Actions setting handed to the user
- [ ] `cut`: the version files, changelog heading, and tag all say the same X.Y.Z
- [ ] No secrets in the commits being pushed

## Handoff

- **Before this:** `/context-search` for past decisions on how a repo releases.
- **After this:** `/tech-writer` when a release needs notes for customers rather than a changelog. `/pm-build` runs `init` for new code repos when this skill is installed.
