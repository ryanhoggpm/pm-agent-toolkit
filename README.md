# pm-agent-toolkit

Skills for the technical PM: the workflows generic PM packs don't cover. Each one installs on its own in Claude Code, Cowork, or claude.ai chat.

## The problem

Every PM skill collection covers the same ground: PRDs, meeting notes, daily plans. None of them cover the work that actually distinguishes a technical PM at a B2B or infrastructure company: reviewing an OpenAPI spec against requirements, auditing engineering delivery against committed scope, proving a knowledge agent can read its whole corpus, or pressure-testing marketing copy against a simulated buyer panel before it ships.

I built these skills for my own job running a network infrastructure product line. They run my actual weeks. This repo is the generalized version.

## What's inside

*18 skills, all live, each its own plugin. More land as they're generalized from daily use.*

| Skill | What it does |
|---|---|
| `api-review` | OpenAPI spec review: structure, security, requirements coverage |
| `bolt-dev` | Bolt.new frontend against a real API, graduating to production code |
| `context-search` | Searches your prior work before you duplicate it |
| `create-agent` | Design working agents (Claude Code subagents or Managed Agents) that double as panel members |
| `create-skill` | Scaffolds new skills to this repo's authoring standard |
| `creative-agency` | Simulated buyer focus group for marketing drafts, with a panel picked for each audience |
| `delegate-to-ollama` | Route drafting work to a local LLM |
| `delivery-review` | AI product owner: engineering delivery vs committed scope |
| `guerrilla-marketing-agent` | Weekly market sweep + content drafting on zero budget |
| `guest-board` | Review board of Growth Podcast guests on your doc: cited, third-person, every quote verified |
| `hiring-manager` | Full-cycle hiring: JDs, screens, interview kits, decisions |
| `html-render` | Renders finished content as self-contained branded HTML |
| `panel-builder` | Composable expert panels: charter a team once, run it forever |
| `pm-build` | Spec-driven builds on GitHub's spec-kit, for code and for everything else: why, spec, feasibility, team, build, converge, as-built, with your decision at each gate ([full example run](examples/pm-build/)) |
| `rag-agent-builder` | Knowledge agents that can actually read their corpus: split, scan, verify reach, eval |
| `repo-release` | Versioning hygiene for your git repos: audit stale tags, apply a release kit, cut releases |
| `sales-analyst` | Multi-year sales data analysis with portfolio recommendations |
| `tech-writer` | Workflow-focused technical docs: release notes, guides, demo scripts |

Plus the system layer most skill collections skip:

- **[pm-system-layer](plugins/pm-system-layer/)**: hooks for skill-usage logging, session-start context injection, post-compaction recovery
- **[secrets-guard](plugins/secrets-guard/)**: a hook that stops Claude from printing a secrets file into the conversation. It blocks tool calls, so you install it separately
- **rules/**: writing style enforcement, path-scoped rules, a data-sensitivity workflow
- **docs/**: workspace setup, skill authoring standard, the self-learning loop, and the [platform-diagnostic pattern](docs/platform-diagnostic-pattern.md), a design for read-only state-of-the-platform skills you build against your own stack

These skills get sharper with the right plugins, MCP servers, and agent libraries alongside them; [docs/companions.md](docs/companions.md) maps which companion unlocks what, skill by skill.

**On `panel-builder`:** GitHub has no shortage of repos shipping 80, 163, or 500 agents. What none of them ship is the composition layer: a way to assemble a few of those agents, plus personas no library can define for you (your users, your advisors), around one question with defined success criteria. `panel-builder` is that layer. It charters a panel through a guided intake, sources members from whatever agent libraries you've installed before generating anything, and runs sessions in one of five interaction modes, from parallel specialist consults to a chaired board of directors that's required to argue with you. Panels it builds pair well with member libraries like [K-Dense-AI/scientific-agents](https://github.com/K-Dense-AI/scientific-agents) (500+ practitioner profiles, plugin-installable) and [K-Dense-AI/mimeographs](https://github.com/K-Dense-AI/mimeographs) (famous-expert voices; adapt rather than install-and-trust). Neither is vendored here; they're sourcing pools, not dependencies. And when no library covers a seat, `create-agent` builds the missing specialist to a standard (least-privilege tools, output contract with a failure shape, self-verification) that makes it useful standalone and as a panel member, one definition for both.

**Pairs well with:** [PleasePrompto/notebooklm-skill](https://github.com/PleasePrompto/notebooklm-skill) (third-party, MIT) for source-grounded Q&A over document sets you've loaded into NotebookLM. Install it from upstream; it's not vendored here because it isn't my work and it manages its own local auth state.

## Install

Pick only the skills you want. Every skill is its own plugin in this repo's marketplace, and `pm-agent-toolkit` installs the whole set except `secrets-guard`, which you add yourself.

| Where you use Claude | How to install | What loads |
|---|---|---|
| **Claude Code** (terminal, IDE, desktop Code tab) | `/plugin marketplace add ryanhoggpm/pm-agent-toolkit`, then `/plugin install <skill>@pm-agent-toolkit` (or `pm-agent-toolkit@pm-agent-toolkit` for every skill plus `pm-system-layer`) | Skills, hooks |
| **claude.ai chat and Cowork** (web or desktop app) | **Customize > Plugins > Add > Add marketplace**, enter `ryanhoggpm/pm-agent-toolkit`, then add the plugins you want. Anything added here also syncs to Claude Code. | Chat: skills. Cowork: skills and hooks. Details in [platform-support.md](docs/platform-support.md) |
| **One skill, no marketplace** | Download `<skill>.zip` from [Releases](https://github.com/ryanhoggpm/pm-agent-toolkit/releases), then **Customize > Skills > Add > Upload skill** | Skills |
| **Manual copy** (Claude Code) | Copy `plugins/<skill>/skills/<skill>/` into your project's `.claude/skills/` | Skills |

Each skill's `compatibility` line says where it works and what it needs; some need a workspace folder, code execution, or a local network host. Rules and CLAUDE.md are Claude Code features, so they install by copying (see [docs/workspace-setup.md](docs/workspace-setup.md)). The full matrix is in [docs/platform-support.md](docs/platform-support.md).

Then set up your workspace folders per [docs/workspace-setup.md](docs/workspace-setup.md). What changed in each version is in the [changelog](CHANGELOG.md); [how to update](docs/getting-started.md#updating) is in the getting-started guide.

## Tradeoffs and decisions

- **Depth over coverage.** Fewer skills, each with routing-engineered descriptions, read-first tables, output templates, worked examples, and exit checklists. A small toolkit that routes correctly beats a 50-skill dump that doesn't.
- **Companion files over monoliths.** Anything you'd customize (personas, brand tokens, source paths, gate criteria) lives in `templates/` or `references/` next to the SKILL.md, never hardcoded in the workflow.
- **The system layer ships too.** Hooks and rules are half the leverage of a skill workspace and almost nobody publishes theirs.

## What I learned

Building this in public, out of a private workspace, taught me more than the skills themselves:

- **Routing is the product.** A skill that doesn't trigger on the right request, and stay quiet on the wrong one, is dead weight no matter how good its workflow is. Every description here follows a what / when / when-NOT structure, names situations instead of phrases to match, and gets smoke-tested against five prompts before it ships.
- **Generalizing is the hard part.** Extracting a skill from daily use means separating the workflow, which is portable, from your company's facts, which aren't. The fictional companies in the worked examples aren't decoration; they're how internal specifics stay out of a public repo, and a CI marker check enforces it.
- **The best sections describe what the skill can't do.** Failure shapes, blind-spot disclosures, "do NOT use for" lists. Reliability comes from designed failure, not from hoping the happy path holds.
- **Dogfooding beats design.** panel-builder's sharpest rule, that a counter-case assigned to break a unanimous panel must end with a falsifiable test, came out of its first real session, not the drawing board. Ship the first version, run it on a real question, fold the friction back in.
- **Treat prose like code.** Skills are instructions a model executes, so they get the same treatment code does: lint gates on descriptions and structure, provenance checks, marker scans, CI on every push.

## Credits

The workspace conventions here (context-first skills, slash-command workflows) were shaped by running [Aakash Gupta's PM OS](https://www.news.aakashg.com/p/pm-os) daily since March 2026. None of his paid content is included in this repo; everything here is my own work, built for the technical-PM problems his system doesn't cover. If you want the generic PM lifecycle covered well, buy his.

`pm-build` runs on GitHub's [spec-kit](https://github.com/github/spec-kit). Its feasibility check and as-built record follow the model in Itential's [spec-driven development guides](https://www.itential.com/resource/guide/spec-driven-development/).

## License

MIT. Use it, fork it, ship it.

`rag-agent-builder`'s PDF conversion uses [PyMuPDF](https://pymupdf.readthedocs.io/), which you install yourself and which is licensed AGPL-3.0 or commercial. Check that fits before you build a product on it.

---

Ryan Hogg · [GitHub](https://github.com/ryanhoggpm) · [LinkedIn](https://www.linkedin.com/in/ryan-hogg-product-manager/)
