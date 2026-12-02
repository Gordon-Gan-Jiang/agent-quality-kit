# Design review and solution comparison

Use this reference for architecture proposals, technical choices, migration plans, and trade-off analysis.

## Structure

1. Restate the goal, non-goals, and constraints.
2. Describe the options considered and the assumptions behind them.
3. Compare options on the dimensions that affect the decision: correctness, complexity, operability, cost, latency, failure modes, migration effort, and reversibility.
4. Give a recommendation and explain why the alternatives are weaker for this context.
5. Describe rollout, observability, rollback, and open questions.

## Discipline

- Do not compare products without stating the workload and constraints.
- Separate a missing feature from a poor fit for this use case.
- Distinguish a prototype choice from a production choice.
- Prefer a small, reversible step when the uncertainty is high.
- Make the decision criteria explicit enough that another engineer could challenge them.
