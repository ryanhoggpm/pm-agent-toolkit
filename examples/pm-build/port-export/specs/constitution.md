# port-export Constitution

## Core Principles

### I. Spec Is the Source of Truth
Code changes MUST trace to a story in the spec. A requirement found during the build MUST go back into the spec first, as a logged change.

### II. Secrets Never Enter Git
No tokens, passwords, private-network IPs, absolute home paths or personal emails in tracked files. The unit address and token MUST come from flags or the environment. Test fixtures use obviously fake values.

### III. The Unit Is Read-Only
The tool MUST only issue GET requests. Any mutating call against a live unit needs the owner's explicit approval for that call. Automated tests run against a local mock server, not the lab unit.

### IV. Verify the API, Not Just Its Docs
The datasheet notes can drift from the live unit. The real response shape MUST be confirmed read-only and recorded in plan.md before code depends on it.

### V. Tests Prove Acceptance Criteria
Every P1 and P2 acceptance scenario MUST have an automated test or a recorded manual verification. Expected values come from the worked examples the owner confirmed, not from the code under test. "Converged" requires a passing run.

### VI. Simplicity
Python 3.12 standard library only, no new dependency. Start with the smallest structure that meets P1. Added layers need a written reason in plan.md's Complexity Tracking.

## Repo Constraints

Local repo only: no remote, no push, no GitHub calls. No release process or version bump is in scope. Commit messages follow the workspace attribution rules.

## Governance

Amendments require the build owner's approval and a dated entry in BUILD.md. Plans that violate a principle record the violation and its justification in Complexity Tracking.

**Version**: 1.0.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-16
