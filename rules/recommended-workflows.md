# Recommended workflows

Skill-chain recipes for the toolkit's published skills. Copy into your project's rules and extend as more skills land.

## Before any substantial task

1. `/context-search <topic>`: has this been written already?
2. If yes, read it and build on it. If no, proceed, now knowing the neighbors.

The most expensive failure in a mature workspace is regenerating existing work.

## Build lifecycle

1. `/pm-build <idea or PRD>`: problem, spec, feasibility, plan, build, converge, and as-built, with your decision at each gate. A bug takes its shorter repair path
2. For a new GitHub repo, the plan includes `/repo-release init`, so it has a changelog and a release PR from the start
3. `/delivery-review`: each week, what shipped against what was committed
4. `/tech-writer`: customer-facing docs and release notes

## Release hygiene

1. `/repo-release audit` monthly: which repos have a stale tag or unreleased work
2. Every PR with a change users will notice adds a line under **Unreleased**
3. Merge the standing release PR when it should ship, or `/repo-release cut` in a repo without the kit

## Marketing copy

1. `/guerrilla-marketing-agent`: what competitors and search results changed, and a draft that answers it
2. `/creative-agency audience:"<who reads it>" <draft>`: reactions and a revised draft, from a panel picked for that reader
3. `/html-render` when it ships as a page

## Pressure-testing a decision

- Named practitioners with citations: `/guest-board`
- Your own mix of experts, users, or advisors: `/panel-builder`, with `/create-agent` for a seat nothing covers

## API lifecycle

1. `/api-review <spec>`: severity-tagged findings and requirements gaps
2. Findings become tickets; "Known API quirks" feed the frontend's backend profile
3. `/bolt-dev`: build the connected frontend against the reviewed API
4. Local review pass before each merge to main

## Hiring cycle

1. `/hiring-manager jd`, then post
2. `/hiring-manager screen <candidate>` per applicant
3. `/hiring-manager prep <candidate>` before each interview (screen findings become probes)
4. `/hiring-manager debrief` after, `/hiring-manager advance` when the panel's done
5. Document the final decision for the record

## Capacity management

- Rate-limited or drafting something that should stay local: `/delegate-to-ollama <prompt>`, then refine the draft in a full-context session.

## Workspace maintenance

- A workflow you've pasted twice: `/create-skill` to encode it
- Weekly: read `.claude/logs/skill-usage.log`; heavily edited outputs become skill fixes per `rules/system-learning.md`
