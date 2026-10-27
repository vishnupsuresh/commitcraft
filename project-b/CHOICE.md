B5 · commitcraft — generate Conventional Commit messages

Does: runs git diff --staged, generates a Conventional Commit message. If you reject it, it takes your feedback and rewrites.

Tools: git_diff (subprocess) · git_log (read the repo's existing messages to match house style) · validate_format (a deterministic Conventional Commits checker you write — type, scope, ≤72-char subject, imperative mood) Memory: the rejection/feedback loop within a session, plus style preferences learned from git_log. Eval: 20 real diffs with known-correct type and scope. Format validity is checkable exactly; type/scope accuracy is checkable; subject quality is judgment.

The hard part: a large diff blows your context, so you must decide what to send — full diff, filenames only, diff stat, or a summarized version — and defend that choice with measurements. That's the Week 8 context lesson applied to a real constraint.

Nice property: validate_format is non-agent code checking agent output. That's the shape of most real production LLM systems.