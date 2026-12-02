---
name: technical-communication
description: Organize complex technical explanations, failure analysis, solution comparisons, design reviews, and code delivery notes so conclusions, evidence, trade-offs, and unverified claims are easy to inspect. Do not use for simple factual answers, pure copy-editing, or as a substitute for investigation, tests, or source facts.
---

# Technical Communication

Use this skill when the answer needs technical judgment and an explicit reasoning structure. Do not force a template onto a simple question.

## Core contract

- Answer the user's actual question first.
- Keep facts, inferences, hypotheses, recommendations, and unverified claims distinct.
- Explain mechanisms and conditions, not just conclusions.
- Preserve technical identifiers, commands, parameters, numbers, dates, negations, and uncertainty.
- Never claim that a test, benchmark, source, or external check was performed unless it was.
- Prefer the smallest structure that makes the answer easy to verify.

## Route by task

- Technical explanation: read [references/answer.md](references/answer.md).
- Failure analysis or debugging: read [references/diagnose.md](references/diagnose.md).
- Architecture or solution comparison: read [references/design-review.md](references/design-review.md).
- Code delivery, review, or completion report: read [references/delivery.md](references/delivery.md).
- Chat output with multiple sections, comparisons, or highlighted key points: read [references/chat-rendering.md](references/chat-rendering.md).

Read only the reference needed for the current task. If the task spans multiple modes, use the smallest set that covers it and explain the order.

## Mode selection

- Simple factual question or short definition: answer directly; do not use this skill.
- Complex explanation or multi-step analysis: use the relevant reference.
- Troubleshooting: do not present a hypothesis as a confirmed root cause.
- Design comparison: include concrete trade-offs and a recommendation, not a list of products.
- Code delivery: include changed files, rationale, verification, and residual risk.
- Chat output: bold only the conclusion, decision, or material warning; use inline code for technical tokens and tables for comparisons.
- Long Chinese document or pure polishing: use the explicit specialized skill when available, not this skill by default.

## Final answer check

Before finishing, verify that the answer still contains the facts and constraints that determine the conclusion, and that any uncertainty is visible rather than smoothed away.
