# Verification: manual run against the lab unit (T006)

**Date**: 2026-12-16 · **Unit**: lab CM-900, firmware 4.2.1 · **Method**: `CM900_TOKEN=<mock token> python3 -m port_export --unit <lab address> -o <file>`, read-only. The token was set in the environment for the command only and is not recorded here.

| Check | Result |
|---|---|
| Exit status | 0 |
| Stderr | `48 ports exported to <file>` |
| Wall-clock time (whole process, including Python start-up) | 0.089 s, against a 10 s limit (SC-001, scenario 5) |
| Header and row count | header plus 48 rows, CRLF line ends |
| Rows against the unit's own list (both pages fetched separately, compared field by field) | 48 of 48 match, labels unchanged (SC-002, scenario 3) |
| Port 7 (empty label) | `7,,9600,true` |
| Port 12 (comma in label) | `12,"core, rack 12",115200,true` |
| Stdout run vs `-o` run | byte-identical |

## Finding
Port 30 comes back from the unit with `"connected": null`, not true or false. The tool writes an empty cell (`30,dev-30,115200,`), the same as for any missing value. The spec says "connected" is shown as `true` or `false` and does not cover null. Page 1 only held booleans, so feasibility.md did not see this. It is logged in BUILD.md as an open item for the owner.
