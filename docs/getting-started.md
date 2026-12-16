# Getting started

## Install

Install the skills you want, one plugin each, or the `pm-agent-toolkit` bundle for all of them. The [README](../README.md#install) has the steps for Claude Code, claude.ai chat, Cowork, and single-skill zip upload; [platform-support.md](platform-support.md) shows what each surface loads.

In Claude Code, a plugin skill runs as `/<plugin>:<skill>` (for example `/html-render:html-render`) and also loads on its own when a request matches its description. A manually copied skill runs as `/<skill>`.

## First run

1. Set up your workspace folders: [workspace-setup.md](workspace-setup.md)
2. Fill in any `templates/` companion files for the skills you'll use (a persona pool for `creative-agency`, source paths, brand tokens); each skill's read-first table says what it expects. `repo-release` keeps its settings outside the plugin, in `~/.config/repo-release/config.json`
3. Invoke a skill with a natural request; check the output against the skill's shipped template

## Hooks and rules

Optional but recommended; this is where the compounding starts. See [the-system-layer.md](the-system-layer.md).

If your workspace holds API keys in an environment file, add `secrets-guard` too. The bundle leaves it out because it can block a tool call:

```
/plugin install secrets-guard@pm-agent-toolkit
```

## Updating

In a terminal, refresh the marketplace, then update each plugin you installed and restart Claude Code:

```
claude plugin marketplace update pm-agent-toolkit
claude plugin update creative-agency@pm-agent-toolkit
```

**An update can replace companion files you edited inside an installed plugin.** Keep your own copies, such as your persona pool, in your workspace and tell Claude where they are in `CLAUDE.md`. Skills you copied by hand or uploaded as a zip don't update; download the new version from [Releases](https://github.com/ryanhoggpm/pm-agent-toolkit/releases). The [changelog](../CHANGELOG.md) says what changed.
