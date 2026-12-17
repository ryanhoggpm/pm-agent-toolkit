# Feature Specification: CM-900 Port Inventory Export

**Feature Branch**: n/a (no git extension; single local branch)

**Created**: 2026-12-16

**Status**: Approved at Gate 2, 2026-12-16

**Input**: A CLI that exports CM-900 port inventory to CSV. Field engineers audit a rack before a migration and copy 48 port labels by hand. PRD: `workspace/prd.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Export all ports to CSV (Priority: P1)

A field engineer points the tool at a CM-900 and gets one CSV with a row for every port, instead of copying labels by hand.

**Why this priority**: This is the whole reason for the tool. Without it nothing else matters.

**Independent Test**: Run the tool against a CM-900 (or a stand-in serving the same data) and compare the CSV to the unit's port list.

**Worked example** (illustrative values taken from the shape in `context/cm-900-api-notes.md`; confirmed by the owner at Gate 2, 2026-12-16). The unit reports these three of its 48 ports:

| port | label | baud | connected |
|---|---|---|---|
| 1 | core-sw1 uplink | 9600 | true |
| 2 | Rack 4, "spare" | 115200 | false |
| 3 | (empty label) | 9600 | true |

The tool writes exactly this text (header, then one line per port, in port order, lines ending CRLF as the CSV standard RFC 4180 specifies):

```
port,label,baud,connected
1,core-sw1 uplink,9600,true
2,"Rack 4, ""spare""",115200,false
3,,9600,true
```

**Acceptance Scenarios**:

1. **Given** a reachable CM-900 reporting 48 ports and a valid token, **When** the engineer runs the export, **Then** the output has one header row and 48 data rows, one per port, in ascending port order.
2. **Given** the three-port example above, **When** the engineer runs the export, **Then** the output is byte-for-byte the CSV shown above (labels containing commas or quotes are quoted, an empty label stays empty).
3. **Given** a reachable unit, **When** the export runs, **Then** every label in the CSV is identical to the label the unit reports (no trimming, no case change, no truncation).
4. **Conditional on Phase 3 evidence:** if the live unit returns ports in more than one page, then the CSV contains all ports from all pages with no duplicates. If the unit returns all ports in one response, this scenario is dropped. Until verified it is not a gate item, and an unrecognised paging signal is treated as a failure.
5. **Given** a 48-port unit on the lab network, **When** the export runs, **Then** it completes in under 10 seconds (a manual timed run on the lab unit, not an automated test).
6. **Given** the engineer gives no output file, **When** the export runs, **Then** the CSV goes to standard output; **Given** `-o FILE`, **Then** it goes to that file.
7. **Given** a successful export, **When** it finishes, **Then** one line on standard error says how many ports were exported (for example `48 ports exported`), so the engineer can compare it with the number they expect.

---

### User Story 2 - Clear failure messages (Priority: P2)

When the unit can't be reached or rejects the token, the engineer sees a plain-language reason and a non-zero exit, and never mistakes a failed run for a complete audit.

**Why this priority**: A silent or truncated export that looks complete is worse than no tool, because the engineer would trust a partial inventory before a migration.

**Independent Test**: Run the tool against a closed port, a stand-in that rejects the token, and a stand-in that fails halfway through paging.

**Acceptance Scenarios**:

1. **Given** nothing is listening at the unit address, **When** the export runs, **Then** the tool prints one line to standard error saying it could not reach the unit at that address, exits non-zero, and writes no CSV rows.
2. **Given** the unit rejects the token (HTTP 401 or 403), **When** the export runs, **Then** the tool says the token was rejected, never prints the token, exits non-zero, and writes no CSV rows.
3. **Given** the token or the unit address is not supplied, **When** the tool starts, **Then** it says which one is missing and exits non-zero before any network call.
4. **Given** the unit fails partway through multi-page results, **When** the export runs, **Then** the tool exits non-zero with a message naming how many ports were read, and with `-o FILE` leaves no partial file behind.
5. **Given** the unit does not answer within the time limit, **When** the export runs, **Then** the tool reports a timeout and exits non-zero rather than hanging.

---

### Edge Cases

- Unit reports zero ports: header row only, exit 0, and a note on standard error saying zero ports were reported.
- Labels with commas, double quotes, leading or trailing spaces, non-ASCII characters: preserved exactly, CSV-quoted as needed, output encoded as UTF-8.
- Label that begins with `=`, `+`, `-` or `@`: kept as the unit reports it. Spreadsheet-formula injection is not mitigated in v1 (see Assumptions).
- Port numbers out of order from the unit: output is sorted by port number.
- A port missing a field (for example no baud): the cell is left empty and the export continues.
- Response is not valid JSON or lacks the expected fields: treated as a failure (US2), not as zero ports.
- `-o FILE` where the file already exists: it is replaced only after a fully successful export.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The tool MUST fetch the port inventory from a CM-900 using read-only requests only.
- **FR-002**: The tool MUST write a CSV with the header `port,label,baud,connected` and one row per port, in ascending port order.
- **FR-003**: The tool MUST preserve each label exactly as the unit reports it, using standard CSV quoting.
- **FR-004**: The tool MUST collect all ports even when the unit returns them in several pages, without duplicates.
- **FR-005**: The tool MUST write the CSV to standard output by default and to a file when `-o FILE` is given.
- **FR-006**: The unit address and token MUST be supplied by the user at run time (command-line option for the address, environment variable for the token). Neither may be stored in the repo, and the token MUST NOT be printed in any output or error.
- **FR-007**: On any failure (unreachable, token rejected, timeout, malformed response, missing configuration) the tool MUST exit non-zero, write a one-line explanation to standard error, and MUST NOT leave partial CSV output.
- **FR-008**: Normal runs MUST write nothing but the CSV to standard output, so output can be piped.
- **FR-009**: A request MUST NOT wait longer than a stated time limit (default 5 seconds per request, adjustable), and the whole run has an overall deadline so a multi-request run cannot hang.
- **FR-010**: The unit address is given with `--unit URL` and the token with the `CM900_TOKEN` environment variable. The tool MUST NOT follow HTTP redirects, so the token is never sent to another address.
- **FR-011**: The tool MUST collect the full result in memory and write output only after every request has succeeded. With `-o FILE` it writes a temporary file beside the target and renames it, so an existing file is untouched on failure.
- **FR-012**: Exit status is 0 on success, 2 for a usage or missing-configuration error, 3 for unreachable or timeout, 4 for token rejected, 5 for a malformed or incomplete response.

### Key Entities

- **Port**: one serial port on the unit. Attributes: port number, label (free text, may be empty), baud rate, connected (yes/no).
- **Export**: one run's CSV of all ports on one unit at one moment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A 48-port export completes in under 10 seconds on the lab network (Gate 1 success signal).
- **SC-002**: The CSV matches the unit's port list exactly: 48 rows for a 48-port unit, every label unchanged.
- **SC-003**: In every failure scenario in User Story 2, the engineer can tell from the message and exit status that the export failed, and no file or output looks like a complete inventory.
- **SC-004**: The tool needs nothing installed beyond Python 3.12.

## Assumptions

- Target is one CM-900 per run; multi-unit export, other device models, scheduling and diffing are out of scope (PRD non-goals).
- The unit address and token come from the user. The lab unit's mock token is not stored in the repo.
- The field list (port, label, baud, connected) and the single endpoint come from a 2025 datasheet and are **unverified against the live unit**. Paging, field names, token handling and response shape are checked in Phase 3 feasibility. A finding that contradicts this spec comes back to Gate 2.
- "Connected" is shown as `true` or `false`.
- Line endings are CRLF (the csv standard). If the owner prefers LF, the worked example changes with it.
- Default output is standard output so the engineer can redirect or pipe it; `-o` is a convenience.
- Spreadsheet-formula injection is out of scope for v1 because labels must match the unit exactly; the audit workflow is the engineer's own unit.
- The tool never changes anything on the unit, so no rollback of unit state is needed.

## Post-ship candidates (not in this build)

- `--expect N`: fail when the port count differs from N.
- `--spreadsheet-safe`: neutralise labels starting with `=`, `+`, `-` or `@`.

## Amendment 1 (2026-12-16, Phase 3 feasibility)

The live lab unit (firmware 4.2.1) returns ports in pages of 24 inside an envelope `{"ports": [...], "page": N, "pages": M}`, read with `?page=N`. The datasheet said "returns all ports" (see feasibility.md). User Story 1 scenario 4 therefore **applies**: the tool MUST read every page and the export is a failure if the pages cannot be read. The word "conditional" in that scenario no longer limits it. No other requirement changes. Pending the owner's acceptance at Gate 3.

## Amendment 2 (2026-12-16, Gate 4 iteration)

Decided by the owner at Gate 4, after the lab run found port 30 reporting `"connected": null`.

1. **`connected` is `true`, `false` or `unknown`.** When the unit reports `"connected": null` the cell contains `unknown`, so a port whose state is not known is never left looking like a blank or a "no". This changes FR-002, the Assumption that "Connected is shown as true or false", and the edge case "A port missing a field": a field the unit leaves out entirely, or reports as null for `label` or `baud`, is still an empty cell. Only `connected: null` becomes `unknown`.
2. **FR-012 gains exit status 1.** Exit status is 0 on success, **1 when the output file cannot be written or an unexpected internal error occurs**, 2 for a usage or missing-configuration error, 3 for unreachable or timeout, 4 for token rejected, 5 for a malformed or incomplete response. The tool never prints a traceback.

Nothing else changes. Still post-ship: `--expect N`, `--spreadsheet-safe`, the `/version` count check, a stderr warning for blank fields, a BOM option, and a README note on where to get the token.
