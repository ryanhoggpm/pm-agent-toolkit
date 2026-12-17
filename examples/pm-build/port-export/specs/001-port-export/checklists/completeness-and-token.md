# Requirements Checklist: Export completeness and token handling

**Purpose**: Check that the requirements are clear and complete in the riskiest area: an incomplete export that looks complete, and the bearer token. The owner ticks these; Claude does not.
**Created**: 2026-12-16 · **Spec**: [spec.md](../spec.md) · **Plan**: [plan.md](../plan.md)

## Completeness of the export

- [x] CHK001 - Is it clear that reading only the first page would be a failure, and is paging a required behaviour rather than an option? [Clarity, Spec §US1 scenario 4, Feasibility §1]
- [x] CHK002 - Is the rule for deciding that all pages were read defined without relying on an empty page? [Clarity, Plan §API contract]
- [x] CHK003 - Is a count mismatch (unit returns fewer ports than it has) explicitly accepted as a known gap for v1, with `--expect N` recorded as post-ship? [Assumption, Spec §Post-ship]
- [x] CHK004 - Are duplicate or unnumbered ports defined as failures, and does the spec say so, not just the plan? [Gap, Plan §Decisions]
- [x] CHK005 - Is the difference between "missing field gives an empty cell" and "malformed response fails" stated unambiguously? [Ambiguity, Spec §Edge Cases, Plan §Decisions]
- [x] CHK006 - Is "no partial output" defined for stdout, for `-o` with a new file, and for `-o` replacing an existing file? [Completeness, Spec §FR-007, FR-011]

## Token handling

- [x] CHK007 - Is it stated that the token is never printed, including in error messages for a rejected token and for unexpected redirects? [Completeness, Spec §FR-006, US2 scenario 2]
- [x] CHK008 - Is the token's only source (the `CM900_TOKEN` environment variable) stated, and is the absence of a `--token` flag deliberate? [Clarity, Spec §FR-010]
- [x] CHK009 - Is sending the token over plain `http://` accepted for v1, given the lab unit uses it? [Assumption, panel skeptic finding]
- [x] CHK010 - Is it clear what happens when the unit redirects to another address? [Completeness, Spec §FR-010]

## Failure behaviour

- [x] CHK011 - Are exit codes and the one-line message format defined for every failure class in User Story 2? [Completeness, Spec §FR-012]
- [x] CHK012 - Does the overall deadline (30 s) conflict with the per-request timeout and the 10-second success signal? [Consistency, Spec §FR-009, SC-001]
