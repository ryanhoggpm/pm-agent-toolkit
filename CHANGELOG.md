# Changelog

## Unreleased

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
