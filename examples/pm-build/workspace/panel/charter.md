# Review Panel: build-port-export

**Mode:** review-board · **Chartered:** 2026-12-16 · **Source:** user-specified lenses (panel-builder intake skipped; roster given at Gate 1 approval)

**Job:** Review the port-export spec at Gate 2, and the deliverable at Gate 4.
**Success criteria:** every P1 acceptance scenario in the spec passes; the Gate 1 signal holds (48 ports in under 10 seconds, CSV matches the unit exactly).

## Members
| Lens | Stance | Source |
|---|---|---|
| Skeptic | Assumes the spec is wrong or the API lies; hunts the unstated assumption | Generated persona |
| Engineering | Judges testability, ambiguity, and what will be painful to build or change | Generated persona |
| Field engineer | Standing in a cold rack room with a laptop; cares about speed, trust, and not being misled | Generated persona (the Gate 1 persona) |

Tensions: skeptic wants more verification and failure handling, field engineer wants less ceremony, engineering wants a smaller surface.

**Gate questions:** G2 "What requirement here will we regret, or is missing?" · G4 "Does this meet the spec and the why, and what would block shipping it?"
Output is advisory. Conflicts are shown in members' words.

## Gate 2 run (2026-12-16), dissent in members' words
- **Skeptic:** "A unit that quietly returns 40 ports ... produces a clean CSV with exit 0." Wants `--expect N`, a plaintext-HTTP warning for non-loopback, and strict type checks.
- **Engineering:** "Paging is unspecified, yet it's a P1 acceptance scenario." Calls the formula-injection discussion, sorting and the zero-ports note over-specified.
- **Field engineer:** "Labels on a rack I'm auditing were typed by other people over years." Wants `--spreadsheet-safe`, a capture time and unit address in the file, a BOM option for Excel, and `--retries`.
- **Conflict:** skeptic and field engineer want more flags and checks; engineering wants a smaller surface. All three say feasibility should come before the spec is trusted.
