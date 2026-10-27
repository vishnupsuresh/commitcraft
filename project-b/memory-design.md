# commitcraft memory design (Lab 8)

Numbers marked [[ ]] come from `python project-b/context-rot.py plot`
(the `FOR memory-design.md:` line) and `context-rot.png`.

## What we measured

Needle retrieval in Python source with a near-duplicate decoy, 5 trials per
length, Gemma via Chatterbox.

| | value |
|---|---|
| Baseline accuracy at 1K | [[A]]% |
| Last safe length (within 15 points of baseline) | [[SAFE]] tokens, [[S]]% |
| Knee (first length 15+ points below baseline) | [[KNEE]] tokens, [[K]]% |
| Median latency at SAFE / at KNEE | [[t1]] s / [[t2]] s |

**Rule we derive:** keep every prompt at or under **[[SAFE]] tokens**. Accuracy
fell [[A minus K]] points between [[SAFE]] and [[KNEE]]. Our task is easier
than writing a commit message (one fact versus understanding a whole change),
so the real limit is probably lower. We treat [[SAFE]] as a ceiling, not a
target.

## Budget

Total budget B = [[SAFE]] tokens, about [[SAFE × 3.5]] characters of code.

| Part of the prompt | Policy | Budget |
|---|---|---|
| System prompt + tool list | kept in full, fixed | ~600 tokens |
| `git_diff(mode="stat")` result | kept in full, it is small | ≤ 500 tokens |
| Latest rejection + user feedback | kept in full | ≤ 300 tokens |
| Older rejection rounds | **summarized**, one line each ("scope should be `parser`, not `agent`") | ≤ 300 tokens |
| `git_log` style | **summarized** to a short rule list (types used, scope style, case) | ≤ 200 tokens |
| `git_diff(mode="full")` result | whatever is left | B minus the above |
| Earlier full diffs, tool results already used | **dropped** | 0 |

## Diff policy

1. Always call `git_diff(mode="stat")` first. It costs a few hundred tokens and
   gives the size of the full diff (lines changed ≈ chars / 40).
2. If the estimated full diff fits the remaining budget, request it with
   `max_chars` = remaining budget × 3.5. This replaces the 12,000 placeholder.
3. If it does not fit, request `mode="names"` and then the files most likely to
   carry the commit type (source over tests and docs), one at a time, each
   summarized to a line before the next.
4. If a result ends with `[truncated:`, the agent loop (not the model) records
   it, and the final answer must not claim to cover the whole change. In
   `transcript-e2e-commitcraft.txt` Gemma ignored the truncation line, so we do
   not rely on the model to notice.

## Why not keep everything

Gemma accepts ~128K tokens, but our curve says accuracy past [[KNEE]] is
[[K]]%. A full diff of a large refactor easily exceeds that, so "send it all"
gives worse messages, not better ones. Latency also grew from [[t1]] s to
[[t2]] s, which matters for a tool a person waits on before every commit.

## Limits of this design

- Our measure is retrieval. Summarizing a change is harder, so the Lab 9 eval
  (20 real diffs) should check that messages from near-budget prompts are not
  worse than those from short prompts. If they are, lower B.
- Token counts are estimated at 3.5 characters per token, so B is approximate.
- 5 trials per point means each trial is 20 points of accuracy. The knee could
  move one length step with more runs.
