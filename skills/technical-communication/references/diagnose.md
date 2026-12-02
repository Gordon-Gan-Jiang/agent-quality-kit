# Failure analysis

Use this reference for debugging, incident analysis, failing tests, and performance regressions.

## Structure

1. State the observed symptom and the scope of impact.
2. List the evidence already available, including commands, logs, test output, versions, and timestamps when relevant.
3. Generate plausible root-cause hypotheses and explain what evidence supports or contradicts each one.
4. Define the smallest verification step that distinguishes the hypotheses.
5. Recommend the fix or the next diagnostic step.
6. State how to verify the fix and what residual risk remains.

## Discipline

- Do not call a hypothesis a confirmed root cause.
- Do not treat missing data and parse failure as the same condition.
- Do not invent stack traces, test results, metrics, or reproduction steps.
- If the available evidence is insufficient, say what must be collected next.
