# Chat rendering

Use this reference when the answer will be rendered in Codex chat and needs more than a few plain paragraphs. The goal is to make the key information scannable without turning the answer into decoration.

## Use

- Bold the main conclusion, decision, or material warning. Usually one short phrase per section is enough.
- Use inline code for commands, paths, identifiers, parameter names, statuses, error codes, and field names. Preserve the token exactly.
- Use fenced code blocks with a language tag for multi-line commands, configuration, or code.
- Use tables when comparing three or more options or several dimensions; otherwise prefer short paragraphs.
- Use a blockquote only for a critical caveat, assumption, or item that requires user confirmation.

## Avoid

- Do not bold whole sentences or paragraphs; if everything is highlighted, nothing is.
- Do not bold every bullet or introduce a heading for every sentence.
- Do not replace technical text with styled prose; keep exact names, values, conditions, and negations.
- Do not use HTML, inline styles, or decorative symbols when normal Markdown is enough.
- Do not add a summary section only to repeat the conclusion.

## Example

Good:

> **结论：先不要开启多个 Skill 自动路由。** 先测量 `technical-communication` 的触发率，再决定是否增加专项 Skill。

Bad:

> **先不要开启多个 Skill 自动路由，因为多个 Skill 会互相竞争，而且可能导致简单问题也被扩写，所以需要先测量触发率，再决定是否增加专项 Skill。**
