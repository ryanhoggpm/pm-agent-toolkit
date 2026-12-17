# Tasks: CM-900 Port Inventory Export

**Spec**: [spec.md](spec.md) · **Plan**: [plan.md](plan.md) · **Tests**: `python3 -m unittest discover -s tests`
**Format**: `[ID] [P?] [Story] Description (files)`. `[P]` means the task touches files no other `[P]` task in the same phase touches. All tasks are owned by the main session; the Gate 4 verifier is a separate agent and builds nothing.

## Phase 1: Setup

- [x] T001 Create the package skeleton: `port_export/__init__.py`, `port_export/__main__.py` (calls `cli.main()`), empty `tests/__init__.py`, a `.gitignore` for `__pycache__/` (owner: main)

## Phase 2: Foundation (blocks both stories)

- [x] T002 [P] Write `tests/mock_unit.py`: a local `http.server` on an ephemeral port that serves the verified envelope, 24 ports per page, checks the Bearer token, returns 401 otherwise, records every request method and path, and can be set to misbehave (redirect, hang, bad JSON, missing `pages`, duplicate port, fail on page 2) (owner: main)
- [x] T003 [P] [US1] Test then write `port_export/render.py` and `tests/test_render.py`: the confirmed 3-port worked example must match the spec byte for byte (CRLF, `"Rack 4, ""spare"""`, empty label, `true`/`false`); also non-ASCII labels as UTF-8, missing baud as an empty cell (FR-002, FR-003)

## Phase 3: User Story 1, export all ports (P1)

- [x] T004 [US1] Test then write `port_export/client.py` happy path and `tests/test_client.py`: read page 1, take `pages`, fetch the rest, 48 ports sorted by port number, labels unchanged, a single-page unit works, only GET is sent, redirects refused (scenarios 1, 3, 4; FR-001, FR-004, FR-010)
- [x] T005 [US1] Test then write `port_export/cli.py` and `tests/test_cli.py`: `--unit`, `CM900_TOKEN`, `--timeout`, `-o FILE`; CSV to stdout by default and nothing else on stdout; `48 ports exported` on stderr (scenarios 1, 2, 6, 7; FR-005, FR-006, FR-008)
- [x] T006 [US1] Manual check against the lab unit: run the tool read-only, time it, compare all 48 rows with the unit's own port list, record the result in `specs/001-port-export/verification.md` (scenario 5, SC-001, SC-002). The lab token goes in the environment only and is not written to any file

**Checkpoint**: User Story 1 works alone and could ship.

## Phase 4: User Story 2, clear failures (P2)

- [x] T007 [US2] Test then extend `port_export/client.py`: unreachable (exit 3), timeout (3), overall deadline (3), HTTP 401 or 403 (4), bad JSON, missing `ports` or `pages`, `pages` above the cap, wrong `page` echoed, duplicate or unnumbered port (5), redirect (3) (scenarios US2 1, 2, 5; FR-007, FR-009, FR-012)
- [x] T008 [US2] Test then extend `port_export/cli.py`: missing `--unit` or `CM900_TOKEN`, bad URL scheme (exit 2, before any network call); one-line stderr message per failure; the token never appears in any output (scenario US2 3; FR-006, FR-012)
- [x] T009 [US2] Test then extend `port_export/cli.py`: failure on page 2 gives exit 5 or 3 with the count of ports read, writes nothing to stdout, leaves no file with `-o`, and leaves an existing `-o` file untouched (scenario US2 4; FR-007, FR-011)

## Phase 5: Close-out

- [x] T010 Write `README.md` (what it is, one usage example, exit codes, "read-only") and `specs/001-port-export/as-built.md` (owner: main, as-built per the pm-build template)

## Dependencies

T001 → T002, T003 → T004 → T005 → T006. T006 needs T005. T007 needs T004, T008 needs T005, T009 needs T005 and T007. T010 is last. T002 and T003 are the only `[P]` pair and touch disjoint files, but there is one builder, so they run in order.

## Traceability

| Story | Scenarios | Tasks |
|---|---|---|
| US1 (P1) | 1, 2, 3, 4, 5, 6, 7 | T003, T004, T005, T006 |
| US2 (P2) | 1, 2, 3, 4, 5 | T007, T008, T009 |
