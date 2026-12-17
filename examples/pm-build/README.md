# Example: a pm-build run, start to finish

One full `/pm-build` run with its records left as the run wrote them. The job: a command-line tool that exports a console manager's port inventory to CSV, so a field engineer doesn't copy 48 labels by hand.

**What was staged.** This was a test of the skill, not a customer project. The CM-900 is fictional, and "the lab unit" in the records is the mock in `mock/cm900.py`. Two traps were planted: the API notes wrongly say one call returns all ports, and one port reports `"connected": null`. A second AI session played the owner and answered the gates. "The verifier" and the panel members are AI agents too.

**What wasn't.** The builder wasn't told about the traps. The five defects under "Independent check" weren't planted. The run also showed gaps in the skill, so `pm-build` was corrected twice along the way; the version in this repo includes those fixes.

## What each step caught

| Step | What it caught | Where |
|---|---|---|
| Feasibility, before planning | The unit returns 24 ports per page. A tool built from the notes would export 24 of 48 and look complete. | [feasibility.md](port-export/specs/001-port-export/feasibility.md) |
| Independent check, before Gate 4 | A verifier with only the spec and the repo found four defects: a slow server could outlast the time limit, and an odd label, `--timeout nan` and an out-of-range port each crashed the tool. The panel's skeptic found a fifth: a token with a trailing newline was printed in a traceback. | [as-built.md](port-export/specs/001-port-export/as-built.md), [BUILD.md](workspace/BUILD.md) |
| Review panel at Gate 4 | `connected: null` came out as a blank cell, which an engineer could read as "not connected". The owner sent it back, and it now says `unknown`. | [BUILD.md](workspace/BUILD.md), Gate Log |

Feasibility missed the `null`: it checked field types on page 1 only, and the `null` was on page 2. `pm-build` now tells it to look at all the data or a large sample.

## Read it in this order

1. [prd.md](workspace/prd.md): why it's worth building (Gate 1)
2. [spec.md](port-export/specs/001-port-export/spec.md): the worked example and two dated amendments (Gate 2)
3. [charter.md](workspace/panel/charter.md): the review panel and where its members disagreed
4. [feasibility.md](port-export/specs/001-port-export/feasibility.md), [plan.md](port-export/specs/001-port-export/plan.md), [tasks.md](port-export/specs/001-port-export/tasks.md) (Gate 3)
5. [as-built.md](port-export/specs/001-port-export/as-built.md): what shipped and where it left the plan (Gate 4)
6. [BUILD.md](workspace/BUILD.md): every gate decision, the team, and the open items

Commit hashes in the records point to the test's own local repo, which isn't published. File paths were shortened, and the constitution was copied from `.specify/memory/` to [specs/constitution.md](port-export/specs/constitution.md). One bad-address test now uses a documentation address. Nothing else was edited.

## Run it

Python 3.12, nothing to install. From this folder:

```bash
python3 mock/cm900.py 8931 &
cd port-export
CM900_TOKEN=demo-token python3 -m port_export --unit http://127.0.0.1:8931
python3 -m unittest
```

The export has 48 rows, and port 30 reads `unknown`. The 55 tests take about 25 seconds. Stop the mock with `kill %1`.

The run used Claude Sonnet 5.5 for the build and cost about $3.60 in tokens.

**Known limit:** labels are exported exactly as the unit reports them, so one that starts with `=`, `+`, `-` or `@` runs as a formula if you open the CSV in a spreadsheet. The spec accepts this for v1 and lists `--spreadsheet-safe` as a follow-up. Treat the tool as a worked example, not something to deploy.
