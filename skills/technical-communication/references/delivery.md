# Code delivery and completion notes

Use this reference for implementation summaries, pull-request descriptions, review responses, and handoff notes.

## Required content

- What changed, at the level of behavior and interfaces.
- Which files or components changed and why.
- What was verified: tests, type checks, builds, manual checks, or commands.
- The exact result of each verification.
- What was not run or could not be verified.
- Remaining risks, migration concerns, and rollback steps when relevant.

## Discipline

- Do not claim a check passed if it was not executed.
- Distinguish a passing targeted test from a passing full suite.
- Mention behavior changes that could affect callers or operators.
- Keep unrelated implementation history out of the final summary.
- If the change is incomplete, say precisely what remains.
