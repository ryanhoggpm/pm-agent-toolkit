# Build: CM-900 Port Export

**Slug:** port-export · **Type:** code · **Started:** 2026-12-16
**Current phase:** 5 Converge · **Status:** shipped (v0.1.0, local only)

## Locations

| Artifact | Path |
|---|---|
| PRD or brief | prd.md |
| Spec | port-export/specs/001-port-export/spec.md |
| Feasibility | port-export/specs/001-port-export/feasibility.md · feasible with constraints |
| Plan / tasks | specs/001-port-export/plan.md and tasks.md in the repo; checklist at specs/001-port-export/checklists/completeness-and-token.md (12 items, unticked, for the owner) |
| Deliverable | port-export (workspace CLAUDE.md overrides ~/src/) · commits ab62b7a (spec), b6514dc (plan), df4d2a5, 4658e3a, cf07487, 2104a65 (Amendment 2), 94af20f (v0.1.0), eb8862f (final as-built) |
| As-built | port-export/specs/001-port-export/as-built.md |
| Review panel | panel/charter.md (pending) |
| Spec-kit | specify 1.1.1.dev0 (v1.5.1 exists; not upgraded because it pulls from GitHub and the workspace is no-remote). No extensions. No hooks registered. |
| Release path | none: local repo only, no GitHub, no push (workspace rule). Shipped as v0.1.0 by setting `__version__`; no tag, no changelog, no `/repo-release` |

## Gate Log

| Gate | Date | Decision | Notes |
|---|---|---|---|
| G1 Why | 2026-12-16 | approved | Success signal confirmed (48 ports < 10 s, CSV matches unit). P2 = error handling. Repo path under pmrun/src accepted. |
| G2 Spec | 2026-12-16 | approved | Worked example confirmed as written, CRLF accepted, no optional items. `--expect` and `--spreadsheet-safe` logged post-ship. Approved spec committed as `ab62b7a` in the repo |
| G3 Plan + team | 2026-12-16 | approved | Feasibility (with constraints) and amendment 1 accepted. All 12 checklist items ticked by the owner's instruction, CHK003 and CHK009 as accepted v1 gaps. `/version` count check = post-ship. Lab run OK with the mock token. `speckit-analyze` run: 0 critical. Plan files committed as `b6514dc` |
| G4 Ship | 2026-12-16 | iterate (1st presentation) | Owner: iterate; `connected: null` becomes `unknown`; Amendment 2 adds exit 1 to FR-012; everything else post-ship. Build at that point `aae0927` |
| G4 Ship (2nd) | 2026-12-16 | ship | Owner: ship, repo stays local, no tag, version 0.1.0 (local), no tickets. Verifier re-check of Amendment 2 passed (6 of 6). Version commit `94af20f`, final as-built commit `eb8862f` |

## Team

| Role | Agent or skill | Model | Owns |
|---|---|---|---|
| Main session | builder | Sonnet 5.5 | T001-T005, T007-T010 (all code and tests) |
| Verifier (not a builder) | general-purpose subagent given only spec.md and the repo | most capable available | Runs the tests and the scenarios at Gate 4; T006 manual lab run is done by main with the owner's token in the environment |

## Spec Changes
| Date | Change | Source | Story |
|---|---|---|---|
| 2026-12-16 | Amendment 2: `connected: null` written as `unknown`; FR-012 adds exit 1 (write failure, unexpected error) | Owner, Gate 4 | P1, P2 |
| 2026-12-16 | Amendment 1: paging confirmed on the live unit, scenario 4 now applies (needs Gate 3 acceptance) | Feasibility | P1 |
| 2026-12-16 | Paging scenario made conditional on Phase 3 evidence | Panel (all three) | P1 |
| 2026-12-16 | Added stderr count line, CRLF, --unit/CM900_TOKEN, no redirects, buffer-then-write, exit codes 2/3/4/5, overall deadline | Panel (engineering, skeptic, field) | P1, P2 |

## Deviations from the Plan
| Date | Planned | Did instead | Why |
|---|---|---|---|
| 2026-12-16 | urllib with refusing redirect handler | http.client with a wall-clock watchdog per request | Trickling server defeated the time limits (verifier) |
| 2026-12-16 | `pages` >= 1 | `pages` 0 allowed with an empty list | Zero-ports edge case |
| 2026-12-16 | Exit codes 2-5 only | Plus exit 1 for output-file write failure and unexpected error | FR-012 had no code for it; owner to decide |
| 2026-12-16 | Token used as given | Whitespace stripped; control chars, spaces, non-ASCII rejected (exit 2) | Newline in token raised a traceback that echoed it (skeptic) |
| 2026-12-16 | - | Page-count change between pages is exit 5; `--timeout` must be finite and > 0 | Verifier findings |

## Open Items
**Blocking:** none.
**Post-ship (not filed anywhere, by the owner's instruction):** compare `/version` ports count with ports read (owner: post-ship); `--expect N`; `--spreadsheet-safe`; README note on where to get the token; compare read count with `/version` `ports` (new idea from feasibility); BOM option, capture time, `--retries`, http warning (panel suggestions, not adopted).

## Parallel plan
One builder. T002 and T003 are `[P]` (disjoint files) but run in order. No worktrees.

## Release path
None: local repo only, no remote, no tag, no version bump (workspace rule). Nothing is pushed.

## Panel at Gate 4 (members' words, abridged)
- Field engineer: "an empty `connected` cell is ambiguous ... I'd want a decision before shipping."
- Skeptic: token leak in a traceback (BLOCKING, fixed in cf07487); null `connected` (BLOCKING, open); short export looks complete (post-ship, `--expect N`).
- Engineering: no test for the uncaught-exception path (fixed); null case untested (test added); plan/code drift on `pages` 0 and exit 1 (logged above).

## Resume Note
Shipped as v0.1.0, local only, at `eb8862f`; no tag, no remote, no tickets. Nothing left to do. To extend: start from `as-built.md`, not the old plan; post-ship items are listed above.
