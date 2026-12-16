# Skill authoring

The full authoring standard lives inside the `create-skill` skill, where it's enforced rather than just documented:

- **The 10 rules:** [plugins/create-skill/skills/create-skill/references/authoring-standard.md](../plugins/create-skill/skills/create-skill/references/authoring-standard.md). Routing-engineered descriptions, imperative bodies, read-first tables, line caps, shipped templates, worked examples, anti-rationalization tables, exit checklists, handoffs, existence checks.
- **The scaffold:** [plugins/create-skill/skills/create-skill/templates/skill-template.md](../plugins/create-skill/skills/create-skill/templates/skill-template.md)
- **A worked example:** [plugins/create-skill/skills/create-skill/references/worked-example.md](../plugins/create-skill/skills/create-skill/references/worked-example.md)

To author a new skill, run `/create-skill` and it walks the whole standard. To contribute one here, the same standard is the PR bar, and CI enforces the mechanical parts (`scripts/lint-skills.sh`) plus three repo-specific gates: no company-internal markers (`scripts/check-markers.sh`), no name collisions with non-redistributable commercial content (`scripts/check-provenance.sh`; see the README's Credits section for why), and no private session links in commits or PRs (`scripts/check-session-urls.sh`).

**Descriptions name situations, not phrases.** Claude routes on meaning, so "when a PRD needs engineering tickets" beats a list of things someone might type. The lint gate fails a description with two or more quoted phrases. Keep the phrases: they're your routing test prompts.

## Before you open a PR

```
bash scripts/lint-skills.sh
python -m unittest discover -s tests
```

The tests need Python 3.12 and the packages in `plugins/rag-agent-builder/skills/rag-agent-builder/requirements.txt`. The release-kit tests also need Node 20+, and skip without it.

Add a line to [CHANGELOG.md](../CHANGELOG.md) under **Unreleased** for anything users will notice, and leave version numbers alone. They change together in a release PR; the tag that follows it builds the skill zips.

Fictional companies only in examples. This repo's examples share one fictional universe (Coppermine Systems, a B2B device-management company); reusing it keeps examples consistent, but any clearly fictional company works.
