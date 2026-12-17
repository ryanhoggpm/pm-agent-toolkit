# Feasibility: CM-900 Port Inventory Export

**Date**: 2026-12-16 · **Spec**: [spec.md](spec.md) (approved at commit ab62b7a) · **Method**: read-only GETs against the lab unit (firmware 4.2.1). No writes. Token not recorded here.

**Verdict: feasible with constraints.**

## Verified against the live unit

| Item | Datasheet notes said | Live unit |
|---|---|---|
| `GET /api/v1/version` | no token needed | Confirmed. `{"model": "CM-900", "firmware": "4.2.1", "ports": 48}` |
| `GET /api/v1/ports` auth | Bearer token | Confirmed. No token or a wrong token gives 401 with `{"error": "unauthorized"}` |
| Response shape | "returns all ports" | **Differs.** Envelope `{"ports": [...], "page": N, "pages": M}`, **24 ports per page**, 2 pages for 48 ports |
| Paging | not mentioned | `?page=N` (1-based). `?offset=` is ignored. Page 3 and page 0 return 200 with an empty `ports` list, so an out-of-range page is not an error |
| Port fields | port, label, baud, connected | Confirmed. `port` int, `label` str, `baud` int (9600 or 115200 seen), `connected` bool (JSON true/false) |
| Ordering | unknown | Ascending, 1 to 48, no duplicates, no gaps across both pages |
| Labels | free text | Port 7 has an empty label. Port 12 is `core, rack 12` (comma). No quotes, non-ASCII or leading/trailing spaces seen |
| Speed | under 10 s | Each request under 1 ms on this lab link, so the 10-second signal has wide margin here |

## Constraints for the plan

1. **Paging is required, not optional.** A tool that reads only page 1 exports 24 of 48 ports and looks complete. Spec scenario 1.4 stops being conditional and becomes a P1 gate item (logged as a spec change).
2. **Termination.** Read `pages` from the first response, then fetch pages 2 to `pages`. Because out-of-range pages return 200 with an empty list, do not loop until empty, and cap the page count (plan: 100).
3. **Missing or unexpected fields** (no `ports` list, no `pages`, wrong types) are a malformed response, exit 5.
4. **Error body** for auth failures is JSON with `error`; the tool maps status 401 or 403 to exit 4 and never echoes the token.
5. **Redirects** are not followed (FR-010). Python's `urllib` follows them by default, so the plan needs an explicit no-redirect handler.
6. The server is plain HTTP/1.0 (`BaseHTTP`). Fine for `urllib`.

## Reuse
Nothing in the workspace to reuse. Python 3.12.3 is present; `csv`, `urllib`, `argparse`, `unittest` and `http.server` (for the test mock) are all standard library.

## Open observation (not added to the spec)
`/version` reports `"ports": 48`. The tool could compare that with the number of ports it read, which would catch a short export without `--expect N`. That is a new requirement, so it needs your decision; it is not in the plan.
