# Versioning policy

The rules the audit and the release kit assume. Copy them into a repo's contributing guide, or into `.claude/rules/`, and change what doesn't fit.

## Versions

[Semantic Versioning](https://semver.org/), with a `vX.Y.Z` tag on the default branch and one GitHub Release per tag. The release notes are that version's changelog section.

`CHANGELOG.md` follows [Keep a Changelog](https://keepachangelog.com/). Each user-visible change adds a line under **Unreleased**, and the heading it goes under sets the next version:

| Heading | Bump |
|---|---|
| **Breaking**: users must act (new required config, a one-way migration, a removed command) | major |
| **Added**, **Removed** | minor |
| **Changed**, **Fixed**, **Deprecated**, **Security** | patch |

The highest bump wins. A repo still on 0.x follows the same table, so a **Breaking** entry takes it to 1.0.0. If you aren't ready for 1.0.0, put the change under **Changed** and say plainly what breaks.

CI, tests, and internal docs get no line. Dependabot and Renovate PRs get none by hand; the release PR lists them.

## When to release

- A security fix, or a fix someone is waiting on: now.
- Dependency updates alone: in batches.
- Anything else user-visible: within about two weeks, unless there's a reason to hold it.

## Pull requests

Changes reach the default branch through a PR with CI green. The description says what changed and why, how it was checked, and either the changelog line or "not user-visible".
