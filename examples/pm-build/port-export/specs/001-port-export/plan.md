# Implementation Plan: CM-900 Port Inventory Export

**Branch**: `001-port-export` (single local branch) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md) (approved at commit ab62b7a) | **Feasibility**: [feasibility.md](feasibility.md), feasible with constraints

## Summary

A small Python CLI, run as `python3 -m port_export --unit URL`, reads the CM-900 port list with read-only GETs, follows the unit's paging, and writes a 4-column CSV. Nothing is written until every page has been read, so a failure never leaves something that looks like a full inventory.

## Technical Context

**Language/Version**: Python 3.12 (3.12.3 on this machine)
**Primary Dependencies**: none, standard library only (`argparse`, `urllib`, `json`, `csv`, `os`, `tempfile`)
**Storage**: none; optional `-o FILE`
**Testing**: `unittest` (`python3 -m unittest discover -s tests`), against a local mock unit built on `http.server`; no test touches the lab unit
**Target Platform**: Linux and macOS laptops with Python 3.12
**Project Type**: CLI
**Performance Goals**: 48 ports in under 10 s (measured by hand on the lab unit; each request took under 1 ms there)
**Constraints**: read-only, no redirects followed, token only from `CM900_TOKEN`, per-request timeout 5 s (`--timeout`), overall deadline 30 s (fixed, not an option)
**Scale/Scope**: one unit per run, 48 ports (2 pages), page cap 100

## Verified API contract (from feasibility.md, 2026-12-16)

- `GET {unit}/api/v1/ports?page=N` with `Authorization: Bearer <token>`. Page numbers start at 1.
- 200 body: `{"ports": [{"port": int, "label": str, "baud": int, "connected": bool}, ...], "page": N, "pages": M}`, 24 ports per page.
- 401 for a missing or wrong token. A page above `pages` or below 1 returns 200 with an empty list, so the tool reads `pages` from page 1 and fetches pages 2 to `pages`; it never loops until empty.
- `/api/v1/version` is not used.

## Decisions on points the spec left open

| Point | Decision | Reason |
|---|---|---|
| Envelope missing `ports` (list) or `pages` (int ≥ 1), `pages` above the cap, or `page` not equal to the page asked for | exit 5 | Spec FR-007 and the panel: never mistake a failed read for an inventory |
| A port entry with no int `port`, or the same port number twice across pages | exit 5 | Duplicates and unnumbered ports would corrupt the audit |
| A port entry missing `label`, `baud` or `connected` | empty cell, export continues | Spec edge case |
| Fewer or more ports than `pages` implies | not checked | Needs `--expect` or the `/version` count; post-ship candidates |
| Exit codes | 2 usage or missing config (argparse's own exit), 3 unreachable or timeout, 4 HTTP 401 or 403, 5 anything malformed | Spec FR-012 |
| Output bytes | UTF-8, CRLF line ends, `true` / `false`, written as bytes so Python does not translate newlines | Confirmed worked example |
| `-o FILE` | temp file in the same directory, `os.replace` on success, removed on failure | FR-011 |
| URL scheme | `http://` or `https://` required; anything else exits 2 | Avoids `file://` surprises from urllib |
| Redirects | custom `HTTPRedirectHandler` that refuses; a 3xx exits 3 with "unexpected redirect" | FR-010 |

## Constitution Check

| Principle | Status |
|---|---|
| I. Spec is the source of truth | Pass. Each task names a story and FR. The paging change is logged as a spec amendment |
| II. Secrets never enter git | Pass. Token from the environment only; tests use a fake token string; no lab address in tracked files other than loopback test servers |
| III. Read-only | Pass. Only GET is ever sent; one test asserts the mock saw no other method |
| IV. Verify the API | Pass. Contract above comes from live reads, not the datasheet |
| V. Tests prove acceptance criteria | Pass. Each scenario maps to a test (see tasks.md). The 10-second check is a recorded manual run |
| VI. Simplicity | Pass. Three small modules, no dependency, no config file |

Re-check after design: pass. No Complexity Tracking entries.

## Project Structure

```text
specs/001-port-export/       spec.md, feasibility.md, plan.md, tasks.md, checklists/
port_export/
├── __init__.py
├── __main__.py              calls cli.main()
├── cli.py                   argument parsing, exit codes, output writing
├── client.py                paged read, redirect refusal, timeouts, error classes
└── render.py                ports to CSV bytes
tests/
├── mock_unit.py             local http.server that serves the verified shape
├── test_render.py           worked example, quoting, empty label
├── test_client.py           paging, malformed responses, auth, redirects, timeout
└── test_cli.py              stdout, -o, exit codes, token never printed
```

**Structure decision**: flat package at the repo root. `render.py` is separate from `client.py` so the worked example is tested without a network.

## Complexity Tracking

None.
