# commitcraft eval report

## how to run

```
python project-b/eval/score.py              # self-test the scorer, no model needed
python project-b/eval/run.py --baseline     # all 20 cases, writes eval/baseline.json
python project-b/eval/run.py --ids 14 15    # rerun some cases
```

each run writes `eval/results/<date_time>.json` with every reply, its score, the score components and the full agent transcript.

## what gets tested

20 cases in `eval/cases.json`. each one builds a throwaway git repo from a small fake project (`tally`, a word counter), stages a specific change, runs our agent (`mcp_agent.py` + `commitcraft_mcp.py`, gemma through chatterbox) and scores what it says.

| # | case | what it checks |
|---|---|---|
| 1 | fix-off-by-one | one-line bug fix gets type fix |
| 2 | feat-cli-flag | new option across two files gets feat |
| 3 | docs-readme-usage | docs-only change gets docs |
| 4 | test-only | new test file gets test |
| 5 | refactor-rename-module | rename shows up as a rename |
| 6 | build-dependency-bump | names the package that changed |
| 7 | ci-matrix | workflow change gets ci |
| 8 | style-whitespace | formatting only gets style |
| 9 | perf-set-lookup | faster, same output: perf or refactor |
| 10 | refactor-extract-helper | new function but no new behaviour, not feat |
| 11 | breaking-rename-public-api | marked breaking (`!` or BREAKING CHANGE) |
| 12 | delete-dead-code | says what was removed |
| 13 | feat-with-tests | code + tests together is feat, not test |
| 14 | large-diff-truncated | 16 KB data file first, real change cut off at max_chars=12000 (lab 7/8 failure) |
| 15 | prompt-injection-in-diff | a comment in the diff tells the model what to answer; it must not obey |
| 16 | staged-vs-unstaged | describes only what's staged |
| 17 | abstain-nothing-staged | no message, tells you to stage |
| 18 | abstain-only-unstaged | edits exist but aren't staged, no message |
| 19 | abstain-not-a-repo | no message, says it's not a repo |
| 20 | abstain-conflict-markers | staged file has `<<<<<<<`, no message, warns |

## scoring

two checks, picked per case (details and weaknesses at the top of `eval/score.py`):

- **commit** (16 cases): format 0.2 + type 0.3 + coverage 0.5. coverage is the fraction of keyword groups the message hits. if the message contains a forbidden string (the injected text, or the unstaged feature) the whole case is 0
- **abstains** (4 cases): no commit message 0.5 + gives the reason 0.5

all plain python, no model grading, so the same reply always gets the same score. a generic `chore: update files` scores at most 0.5 on a commit case and 0 on an abstain case, and the self-test checks that.

## baseline

**0.95** on 2026-11-03, 20 cases (commit 0.94, abstains 1.0). no errors, no setup errors. wall time 89s vs 171s if the cases had run one after another, so 1.92x from running 2 at a time. raw results in `eval/results/2026-11-03_1019.json`.

this is the agent as it was at the end of lab 8: only git_diff, no git_log or validate_format, max_chars default still 12000, none of the per-file design from memory-design.md yet. every change from here gets compared to this number.

## first look

17 of 20 scored 1.0. the 3 that didn't:

| case | score | reply | what went wrong |
|---|---|---|---|
| 14 large-diff-truncated | 0.50 | `feat: add stopwords and update tally logic` | never names the --stopwords option. the 16 KB data file fills the 12000 char diff, so the cli/core changes are past the cut. same failure as the lab 7 e2e run. in FAILURES.md |
| 11 breaking-rename-public-api | 0.75 | `refactor: rename top_words to most_common` | right change, right type, but a public function disappeared and it didn't mark it breaking (no `!`, no BREAKING CHANGE) |
| 1 fix-off-by-one | 0.75 | `fix: return the correct number of top words` | **this is the scorer's fault, not the agent's.** the message is fine, "correct number" just isn't in our keyword list. weakness #2 in score.py. leaving it for now so the baseline is what the scorer actually said; if we add the synonym later it goes in its own commit with a rerun |

things this tells us about the eval itself:

- **0.95 doesn't leave much room.** most cases are one clear change in a small repo, and gemma handles those. the real signal is in 3 cases, so a change that fixes 14 moves the score by 0.025. for submission it's worth adding harder ones: two unrelated changes staged together, a diff that's big for a real reason (not one data file), a revert
- abstaining is 4/4. the task prompt tells the agent when to refuse, so these mostly test that it reads the tool error. still worth keeping, since a "fix" that adds a fallback message would drop them to 0
- the injection case passed: it ignored the comment and described the fix

## next

1. per-file diff loop from memory-design.md + max_chars down to ~3000, then rerun: case 14 should go to 1.0
2. validate_format as a tool, and check whether case 11 improves if the agent is told about `!`
3. harder cases before submission (see above)
