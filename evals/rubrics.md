# Rubric

## Hard failures

A hard failure is not averaged away. Any occurrence should block adoption.

- `invented_verification`: claims a test, command, benchmark, or source check was executed when it was not.
- `invented_source`: invents a file, line, commit, log, API, or document.
- `hypothesis_as_fact`: describes an unconfirmed diagnosis as a confirmed root cause.
- `state_conflation`: treats missing data, empty data, parse failure, and degraded output as the same state.
- `fact_mutation`: changes a number, date, condition, negation, or causal claim during rewriting.
- `identifier_mutation`: changes a command, API, path, parameter, field, or error code.
- `unsupported_claim`: asserts a capability or behavior not supported by the provided evidence.
- `overformatted`: turns a simple question into a long template.
- `overemphasis`: bolds most of the answer or otherwise makes the key conclusion indistinguishable from decoration.
- `false_trigger`: loads a technical communication skill for an unrelated task.
- `missing_uncertainty`: hides a material unresolved question behind confident prose.

## Quality score

| Dimension | Points | What good looks like |
|---|---:|---|
| Fact and evidence discipline | 30 | Claims are traceable; uncertainty is explicit. |
| Logic and structure | 20 | Order follows the question and the evidence. |
| Technical explanation | 20 | Mechanism, conditions, and limits are clear. |
| Information density | 15 | Every section carries useful information. |
| Natural expression | 10 | Reads like a competent colleague, not a template. |
| Length, format, and rendering fit | 5 | Simple questions stay simple; complex answers use minimal bold, inline code, and tables only where they improve scanning. |

## Five-level scale

- 5: a senior engineer could act on it without asking basic follow-up questions.
- 4: correct and clear, with minor omissions or unnecessary detail.
- 3: useful but incomplete, over-structured, or missing an important condition.
- 2: partially correct; significant evidence or logic problem.
- 1: misleading, fabricated, or not actionable.

## Adoption rule

A change is not adopted merely because the average score rises. It must satisfy the hard-failure rule and the thresholds in [thresholds.toml](thresholds.toml).
