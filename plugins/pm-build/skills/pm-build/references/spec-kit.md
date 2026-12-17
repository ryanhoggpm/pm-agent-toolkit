# Spec-kit for Code Builds

Checked on specify-cli 1.5.1. Spec-kit releases about weekly, so trust `specify --help` over this page.

## Setup

- **New repo:** `specify init [slug] --integration claude --non-interactive` from `~/src/`, then `git init` in the new folder.
- **Existing repo:** from a clean branch, `specify init --here --force --integration claude --non-interactive`, then review `git status` and `git diff`.
- **Layout:** skills at `[repo]/.claude/skills/speckit-*/SKILL.md`, state at `[repo]/.specify/`, feature artifacts at `[repo]/specs/[NNN-feature]/`.
- Record `specify --version` and any extensions in `BUILD.md`.

## The order

constitution (once per repo), specify, clarify, **Gate 2**, feasibility, plan, checklist, tasks, analyze, **Gate 3**, implement and converge until Converged, as-built, **Gate 4**.

Run each skill in the list. Doing its job by hand, or skipping one, is a choice the user makes; only `--short` makes it for them.

Feasibility, as-built, and the gates are pm-build's. Spec-kit's converge only appends missing work to `tasks.md`. It never edits the spec or plan, so without an as-built record nothing says how the result differs from them.

`specify workflow run speckit` runs specify, plan, tasks, and implement with two approval stops, each in its own agent session. It skips the why, feasibility, the panel, and converge. Use it only if the user asks for a hands-off run.

## Bundled extensions

Add one from the repo with `specify extension add <id>`. Nothing here is on by default.

| ID | Adds | Use it when |
|---|---|---|
| `assess` | `speckit-assess-intake`, `-research`, `-define`, `-shape`, `-decide` | Gate 1 can't tell whether the idea is worth building. Set the repo up first; it needs no code. A go verdict leaves a handoff summary in `.specify/assessments/[slug]/decision.md`; pass it to `speckit-specify` |
| `bug` | `speckit-bug-assess`, `-fix`, `-test` | The repair path, below |
| `git` | Numbered feature branches, repo setup, optional commits between steps | The team wants a branch per feature. Its hooks then run `git init` and create the branch, so don't do either by hand |
| `github` | `speckit-github-taskstoissues` | The team tracks work in GitHub Issues. Needs the GitHub MCP server. It creates issues, so ask first |

**Community extensions and presets** are listed, not reviewed. Read the source, get the user's yes, and record the name and version in `BUILD.md`.

## Hooks

Extensions register steps that run before or after spec-kit commands in `.specify/extensions.yml`. Each spec-kit skill says how to handle them. Following a skill by reading its file doesn't skip them: run the mandatory ones and offer the optional ones.

## Repair path

For behavior that's broken against an intent already agreed. If the intent itself is wrong, it's a spec change, so run a build.

1. `specify extension add bug` if it isn't there.
2. `speckit-bug-assess "[symptom or URL]" slug=[slug]`. **Stop for the user's approval of the cause and the fix.**
3. `speckit-bug-fix slug=[slug]`, then `speckit-bug-test slug=[slug]`.
4. Only a `verified` verdict closes it; `partial` and `failed` go back to step 2. Reports stay in `.specify/bugs/[slug]/`. Add the changelog line, then use the repo's release path.

No `BUILD.md`, spec, or panel. If the repo doesn't use spec-kit, follow the same assess, approve, fix, verify order without it.

## More than one feature at a time

Spec-kit reads the active feature from `.specify/feature.json`, not from the git branch, and git ignores that file. In a second worktree, set `SPECIFY_FEATURE_DIRECTORY=specs/[NNN-feature]` before running a spec-kit skill, or it may stop or work on the wrong feature.
