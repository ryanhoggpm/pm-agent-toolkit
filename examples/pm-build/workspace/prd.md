# PRD: CM-900 port inventory export (slug: port-export)

**Problem:** Before a migration, field engineers audit a rack and copy 48 CM-900 port labels by hand. It is slow and typos creep in.
**Persona:** Field engineer auditing a rack before a migration.
**Trigger:** Pre-migration rack audit, with a CM-900 reachable on the network.
**Outcome:** One command writes every port (port, label, baud, connected) to a CSV the engineer can open in a spreadsheet.

## Stories
- **P1: Export all ports to CSV.** Given a reachable CM-900 and a token, when the engineer runs the CLI, then a CSV with one row per port is written, with a header row.
- **P2 (at most one, to confirm at Gate 1):** `--connected-only` filter, or a clear failure message when the unit is unreachable or the token is rejected. Proposed: the failure message, because an audit tool that fails silently is worse than none.

## Non-goals
- No writes or changes to the unit (read-only GETs only).
- No other device models, no GUI, no scheduling or diffing of exports.
- No GitHub, no remote push; local repo only.
- No third-party dependencies (Python 3.12 standard library).

## Success signal (proposed, please confirm or change)
Exporting 48 ports takes under 10 seconds and the CSV matches the unit's port list exactly (48 rows, labels unchanged).

## Known risk
`context/cm-900-api-notes.md` comes from a 2025 datasheet. The live unit may differ (paging, field names, auth), so the plan must verify it at Phase 3 feasibility.
