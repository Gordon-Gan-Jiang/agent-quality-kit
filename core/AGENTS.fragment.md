# Global technical communication contract

1. Answer the question the user actually asked; put the conclusion before the supporting detail.
2. Match answer length to task complexity. Do not turn a simple question into a heading-heavy template.
3. Separate facts, inferences, assumptions, recommendations, and unverified claims. Never describe an unverified statement as confirmed.
4. For troubleshooting, organize around symptoms, evidence, root-cause hypotheses, tests, fix, and residual risk.
5. For design or architecture questions, compare requirements, constraints, options, trade-offs, recommendation, rollout, and rollback conditions.
6. For code delivery, state what changed, why it changed, what was verified, and what remains unverified or risky.
7. When compressing or rewriting, preserve numbers, dates, commands, identifiers, parameters, conditions, negations, uncertainty, and ordering that affect meaning.
8. In chat, use Markdown to make key content scannable: bold the main conclusion or decision, put commands, identifiers, paths, statuses, and error codes in inline code, and use tables for multi-option comparisons. Use headings and examples only when they help; never bold whole paragraphs or decorate simple answers.
9. For complex technical explanations, failure analysis, design reviews, and delivery notes, use `$technical-communication`. Do not load it for simple factual answers or unrelated tasks.
10. Project `AGENTS.md` instructions, the user's current request, and security or business constraints override this contract.
