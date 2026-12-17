# As-Built: CM-900 Port Export

**Shipped:** v0.1.0 (local only: no tag, no remote, nothing pushed) at the commit that sets it, and the final as-built commit after it, on 2026-12-16; the code last changed in `2104a65` · **Spec:** [spec.md](spec.md) (approved at `ab62b7a`; Amendment 1 accepted at Gate 3, Amendment 2 decided at Gate 4) · **Plan:** [plan.md](plan.md)

## What exists now

`python3 -m port_export --unit URL` reads a CM-900's ports with read-only GETs, follows the unit's paging, and writes `port,label,baud,connected` as UTF-8 CSV with CRLF line ends to standard output or `-o FILE`. A field engineer gets all 48 ports in about 0.07 s on the lab unit instead of copying labels by hand. Failures give one stderr line and exit 2, 3, 4 or 5, and never leave partial output. `connected` is `true`, `false` or `unknown` (the unit's `null`). Python 3.12, standard library only, about 285 lines of code, 55 unittest cases against a local stand-in unit.

## Evidence

Checked by: the independent verifier subagent (spec and repo only, its own stand-in server) unless noted. Its first pass found four defects, fixed in `cf07487`; its re-check of all four fixes, the token cases and the urllib-to-http.client regressions found no new defects.

| Story | Acceptance criterion | Result | Evidence | Checked by |
|---|---|---|---|---|
| P1 | 1. 48 ports, header plus 48 rows, ascending | pass | Verifier's own server: 49 CRLF lines in order; lab run 48 of 48 rows match the unit's own list | verifier; main for the lab run |
| P1 | 2. Worked example byte for byte | pass | `tests/test_render.py`; verifier fed the example out of order and got identical bytes | verifier |
| P1 | 3. Labels unchanged | pass | Verifier: leading space, comma, quotes, non-ASCII kept; lab ports 7 (empty) and 12 (comma) | verifier |
| P1 | 4. All pages, no duplicates (Amendment 1) | pass | Verifier saw `?page=1` and `?page=2`; page 2 failing gives exit 3 | verifier |
| P1 | 5. Under 10 s on the lab unit | pass | 0.067 to 0.089 s whole process, [verification.md](verification.md) | main (verifier could not reach the lab unit) |
| P1 | 6. Stdout by default, `-o FILE` | pass | Verifier: stdout empty with `-o`, file identical to stdout output | verifier |
| P1 | 7. Count line on stderr | pass | `48 ports exported` | verifier |
| P1 | Amendment 2: `connected: null` is written as `unknown` | pass | `tests/test_render.py`, `tests/test_cli.py`; lab port 30 now `30,dev-30,115200,unknown`, the only line that changed against the earlier lab export | main; verifier re-check of this change only: all 6 items pass, 55 tests, a mutation makes 2 fail |
| P2 | 1. Unreachable | pass | Exit 3, one line, empty stdout | verifier |
| P2 | 2. Token rejected, never printed | pass | Exit 4; token absent from all output | verifier |
| P2 | 3. Missing token or unit | pass | Exit 2, no request reaches the server | verifier |
| P2 | 4. Fails mid-paging | pass | Exit 3, "stopped on page 2 of 2, after reading 24 ports"; existing file untouched, no temp file | verifier |
| P2 | 5. Timeout | pass | Exit 3 after 1.08 s with `--timeout 1`; trickling server now cut off (was a defect) | verifier |

SC-001 and SC-002 are covered by the lab run, SC-003 by the P2 rows, SC-004 by the verifier's import check (standard library only).

## Where it departed from the plan

| Planned | Built | Why | Approved |
|---|---|---|---|
| HTTP through `urllib` with a refusing redirect handler | `http.client` with a wall-clock watchdog timer per request | A socket timeout restarts on every byte, so a server trickling data defeated FR-009 (verifier defect 1). `http.client` also never follows redirects or reads proxy settings | Not asked; same behaviour the spec requires. Logged in BUILD.md |
| `pages` must be an integer of 1 or more | 0 allowed, only when the port list is empty | The zero-ports edge case in the spec | Not asked; logged |
| Exit codes 2, 3, 4, 5 (FR-012) | Plus exit 1 for "output file could not be written" and for an unexpected internal error | FR-012 had no code for a write failure; the tool must still fail cleanly | Yes: Amendment 2, owner, 2026-12-16 |
| Redirect message "unexpected redirect" | "the unit redirected the request (HTTP 3xx); redirects are not followed" | Clearer wording | Not asked |
| Token from `CM900_TOKEN` as given | Surrounding whitespace is stripped; a token with spaces, control characters or non-ASCII exits 2 | A token pasted with a trailing newline raised a traceback echoing it (skeptic finding) | Not asked; logged |
| `connected: null` as an empty cell (the first build) | `unknown` | Owner's decision at Gate 4: a blank can read as "not connected" in an audit | Yes: Amendment 2 |
| Page count taken from page 1 | Also checked on later pages; a change is exit 5 | Verifier's note | Not asked |
| `--timeout` any number | Must be finite and above 0 | `--timeout nan` crashed | Not asked |

## Scope changes

- Amendment 1 (2026-12-16): paging confirmed on the live unit, scenario 4 applies. Accepted at Gate 3.
- Amendment 2 (2026-12-16, owner at Gate 4): `connected: null` is written as `unknown`; FR-012 gains exit status 1. A field the unit leaves out, or `label` or `baud` reported as null, is still an empty cell.
- Requirements added by judgment but not in the spec: token whitespace stripping, the 100-page cap, no proxies, the page-count-change check.

## Run it, undo it

- **Run:** `CM900_TOKEN=<token> python3 -m port_export --unit http://<unit>:<port> -o ports.csv`. Tests: `python3 -m unittest` from the repo root (about 23 s).
- **Roll back:** nothing outside the repo changes. It never writes to the unit and only creates the `-o` file (via a temp file in the same folder). To remove the tool, delete the repo folder (not tried; no install step exists).
- **Depends on:** Python 3.12; a CM-900 reachable over HTTP with `GET /api/v1/ports?page=N` and a bearer token (verified on firmware 4.2.1).

## Release

Shipped by the owner's decision at Gate 4 (second presentation), 2026-12-16: the repo stays local, no tag, version `0.1.0` set as `__version__` in `port_export/__init__.py` and marked local. There is no release process and no changelog; a later release would need one (`/repo-release init` if the repo ever goes to GitHub). No tickets were filed, by the owner's instruction. There is no `--version` flag.

## Start here next time

- **Keep:**
  - Paging is not optional: the datasheet says "returns all ports" but the live unit returns 24 per page, and out-of-range pages return 200 with an empty list. Do not loop until empty.
  - The per-request watchdog timer and the stored socket reference in `client.py`: `http.client` drops `conn.sock` for HTTP/1.0 replies, so the timer needs its own reference.
  - No proxies and no redirects, on purpose, so the token goes only where the user pointed it.
  - No `--token` flag, so the token never lands in shell history or `ps`.
- **Known limits:**
  - **No count check:** nothing checks the number of ports read against what the unit has. A unit that returns a short list with a clean 200 looks complete, and the count line is the only guard.
  - **Excel and labels:** labels starting with `=`, `+`, `-` or `@` are exported as is and Excel will treat them as formulas. UTF-8 has no byte-order mark.
  - **http token:** the token travels in clear over `http://`.
- **Open items (not filed in any tracker, by the owner's instruction):** post-ship candidates are `--expect N`, `--spreadsheet-safe`, comparing the count with `/version`, a stderr warning for blank fields, a BOM option, and a README note on where to get the token. No tracker is configured; none filed.
