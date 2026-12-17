# Changelog

## Unreleased

## 0.5.0 (2026-12-16)

### Added

- `pm-build` checks feasibility after the spec is approved and before planning. It looks at the real APIs, versions, and permissions, read-only, and a requirement that can't be met goes back to you.
- `pm-build` closes every build with an as-built record: what shipped, where it departed from the plan and why, and how to roll it back. The next build starts from it.
- `pm-build` uses more of spec-kit 1.5: idea assessment before Gate 1, a requirements checklist you tick before implementation, extension hooks, and a repair path for bugs that skips the full build.
- `examples/pm-build/`: one complete `pm-build` run with every gate record, the code it built, and a mock unit to run it against.

### Changed

- `pm-build`: each P1 story needs a worked example you confirmed, so tests don't repeat the code's misunderstanding. Verification is done by someone other than the builder, and the roster records which model does what.
- `pm-build` asks spec-kit's clarify questions one at a time before the review panel sees the spec, and commits what you approved at each gate, with the commit recorded in the gate log.

## 0.4.2 (2026-12-16)

### Security

- `secrets-guard`: closes gaps that 0.4.1 opened while allowing safe uses of a loaded value. It now blocks reading the value back from the file it was just written to, redirects that reach the terminal by another path (`//dev/stderr`), printers behind `sudo -S -u USER`, and loaded values placed in a Python or shell heredoc.

## 0.4.1 (2026-12-16)

### Fixed

- `secrets-guard` no longer blocks three safe ways to use a value after loading a secrets file: passing shell variables to a program through a heredoc, writing a value to a file, and piping it to `sudo -S` or a command run over `ssh`.
- `secrets-guard` now blocks a heredoc sent to the terminal with `>&2`, which it used to take for a file.

## 0.4.0 (2026-12-16)

### Added

- **New skill:** `repo-release` keeps versioning honest across the git repos you own. `audit` ranks them by stale tags, version files that disagree with the tag, and missing changelogs. `init` adds a release kit: a changelog, a standing release PR that works out the next version from it, and a tag and GitHub Release on merge.
- **New plugin:** `secrets-guard` denies Bash, Read, and Grep calls that would print a secrets file into the conversation. Install it on its own; the `pm-agent-toolkit` bundle leaves it out because it blocks tool calls.
- `creative-agency` picks the panel for each draft from your persona pool, based on who will read it, and prints the weights first. New arguments: `audience:`, `panel:`, and `weights:`. The example pool gains two personas and four presets. A personas file you've already filled in still works, as a single preset.

### Changed

- Every skill description now names the situations it's for instead of listing phrases to match, so requests worded differently still find the skill.
- `create-skill` teaches the same: the phrases you'd type become its test prompts, not description text. The lint gate fails a description that lists quoted phrases.
- `pm-build` plans how a code build will ship: new GitHub repos get a `/repo-release init` task, changelog lines are checked before Gate 4, and the release path is recorded in `BUILD.md`. Marketing copy gets its final review from `/creative-agency`.
- Docs: how to update, how to contribute, command-line companions, and workflow recipes for building, releasing, marketing copy, and pressure-testing a decision.

### Fixed

- `pm-build`: the spec-kit setup works in an existing repo, where it needs `--force`, and creates the git repo for a new one, which spec-kit doesn't do.

## 0.3.1 (2026-12-16)

### Security

- `rag-agent-builder`: `scan.py` no longer reports "clean" over files it never opened. It used to skip anything outside a short list of extensions, so a credential in a `.log` or `.docx` passed. It now reads every file by content, and any file it can't read as text is listed as `NOT SCANNED` and fails the gate. **If a scan that passed before now fails, read the listed files**, then convert them or pass `--exclude`.
- `pm-system-layer`: skill arguments are flattened to one line before they're logged, so their text can't add lines to the context later sessions start with.

### Fixed

- `pm-system-layer`: the after-compaction reminder now reaches Claude. It ran on `PostCompact`, whose output Claude never sees, and now runs on `SessionStart` with the `compact` matcher. If you wired the hooks by hand, copy the new block from the plugin's README.
- `rag-agent-builder`: requires `pymupdf>=1.24.3`, the first release that provides the module name the converter imports.
- `create-agent`, `panel-builder`, `pm-build`: new subagent files load within a few seconds, not at the next session.
- `create-agent`: the Managed Agents template is valid YAML as shipped; an unquoted placeholder broke it.
- Full marketplace descriptions for `create-agent` and `panel-builder`, which were cut off.

### Changed

- `create-agent`: the Managed Agents template uses `ant apply`, turns the web tools off by default, and shows the current `multiagent` shape. Model guidance now matches the template: start on the current Opus with `effort` set, then step down when the quality bar still holds.
- `sales-analyst`: market events reviewed through December 2026 (tariff changes, memory shortage, Cyber Resilience Act, CMMC Phase 2 suspension).
- Docs: the README describes only skills that ship, and notes PyMuPDF's AGPL or commercial license. Platform support rechecked.

## 0.3.0 (2026-12-07)

### Added

- **New skill:** `guest-board` seats a review board of guests from [The Growth Podcast with Aakash Gupta](https://www.news.aakashg.com) on your PRD, strategy or pricing doc, using the [free transcripts](https://github.com/aakashg/growth-podcast-transcripts). Seats speak in third person from what each guest said, the chair names where they disagree, and `board.py verify` checks every quote against the transcript. Worked example in `examples/guest-board/`.

## 0.2.0 (2026-10-09)

**Install only what you need.** Every skill is now its own plugin, so the marketplace lists each one separately in Claude Code (`/plugin`) and in claude.ai and Cowork (Customize > Plugins). `pm-agent-toolkit` remains as a bundle that installs everything, so existing installs keep working. Each release also attaches one zip per skill for Customize > Skills > Upload.

- **New skill:** `pm-build`, a gated orchestrator from why to a converged deliverable.
- **New plugin:** `pm-system-layer` carries the hooks, which now wire themselves on install in Claude Code and Cowork.
- **Portable frontmatter:** skills use only Agent Skills spec keys, so every one uploads to claude.ai. `aliases` and `argument-hint` are gone; invoke skills by their names. Each skill gains a `compatibility` line.
- **Standalone skills:** no skill depends on files outside its own folder.
- **Current models:** the Managed Agent template defaults to `claude-opus-5-5` with the `auto` permission policy.
- **Layout:** skills moved from `skills/<name>/` to `plugins/<name>/skills/<name>/`; hooks moved to `plugins/pm-system-layer/hooks/`.

## 0.1.0 (2026-08-18)

Initial release.
