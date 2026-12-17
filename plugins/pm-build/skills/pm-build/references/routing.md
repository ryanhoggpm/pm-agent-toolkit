# Build Type Routing

One build, one primary type. Classify by what ships, not by what's used to make it.

| | `code` | `ui` | `agent-asset` | `doc` |
|---|---|---|---|---|
| **Examples** | MCP server, CLI, web app feature, automation module, script | Landing page, UI mock or clickable prototype, interactive demo | New skill, subagent, panel, hook, rule file | Exec deck, partner guide, release notes, brief, battle card |
| **Build home** | Spec-kit repo `~/src/[slug]/` (existing repo: its clone path) | `outputs/builds/[slug]/` (production UI moves to the target repo as `code`) | `.claude/skills/`, `.claude/agents/`, `outputs/panels/` | `outputs/builds/[slug]/`, final copy to the right `outputs/` folder |
| **Why phase** | PRD (solution-level) | PRD (kickoff or solution-level) | Brief in BUILD.md | Brief in BUILD.md |
| **Spec form** | `speckit-specify` + `speckit-clarify` in repo | `spec.md` in build folder | `spec.md` in build folder | `spec.md` in build folder (stories = reader jobs) |
| **Feasibility** | Live read-only check of APIs, versions, permissions, data, reusable code | Design system has the components; the data exists | Tools and permissions the asset needs are available; no installed asset already does it | Sources exist and can be quoted; template and format confirmed |
| **Plan/tasks** | `speckit-plan`, `speckit-checklist`, `speckit-tasks`, `speckit-analyze` | `plan.md`, `tasks.md` | `plan.md`, `tasks.md` | `plan.md` (outline, sources, audience), `tasks.md` |
| **Build skills** | `speckit-implement` | Design system or brand skill named in plan.md | `/create-skill`, `/create-agent`, `/panel-builder` | Deck or document skill, `/html-render`, `/tech-writer` |
| **Converge** | `speckit-converge` loop + test run | Acceptance walk + browser screenshot | Acceptance walk + routing smoke test + one live invocation | Acceptance walk + render check (file opens, HTML renders offline) |
| **Release** | Merge by PR, then the repo's release path (`/repo-release` for a new GitHub repo) | Production UI ships as `code` | Installed and loading in a new session | Final copy delivered |
| **Default review lenses** | Engineering, security, skeptic, + domain expert | Design, end user, engineering | Skeptic, engineering, + the asset's real user | Executive or audience, skeptic, + domain expert |

## Tie-breakers

- **Something that used to work, or never matched its spec:** a repair. Use the repair path in `spec-kit.md`.
- **Clickable demo no one will deploy:** `ui`, not `code`.
- **Skill that wraps a script:** `agent-asset`. The script is a task inside it, not a separate code build.
- **Deck plus a demo app:** two builds. Run the one needed first; log the other in BUILD.md as a follow-on.
- **A repo with its own release process** (a published package, a certified collection): `code`, and that repo's process governs. Skip spec-kit's repo creation and `/repo-release init`; still run specify through tasks for the feature.
- **Marketing copy:** `doc`. `/creative-agency` is its Gate 4 review, with the panel picked for the real reader, in place of a general panel.
- **Changes to another team's product code:** not a pm-build target. Produce a PRD and tickets for that team instead.

Spec-kit commands, extensions, and setup: `spec-kit.md`.
