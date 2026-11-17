# memory design (lab 8)

## what we measured

two tasks on the same padding (python stdlib source, since commitcraft's context is diffs), 5 trials per length, gemma through chatterbox. plot is context-rot.png

| context | find one value | count lines | median latency (needle run) |
|---|---|---|---|
| 1K | 5/5 | 5/5 | 1.5s |
| 4K | 5/5 | 2/5 | 1.4s |
| 16K | 5/5 | 2/5 | 2.9s |
| 32K | 5/5 | 0/5 | 4.6s |
| 64K | 5/5 | 0/5 | 10.1s |
| 100K | 5/5 | 0/5 | 20.4s |

the first task was finding COMMITCRAFT_RELEASE_PIN with a COMMITCRAFT_RELEASE_PIN_OLD decoy somewhere else in the file. gemma got all 30 right, even at 100K. finding one line isn't the problem.

the second task was counting every line with COMMITCRAFT-TODO in it (3 to 9 of them) while ignoring lowercase versions, same rule as count_matching_lines from lab 6. this broke right away: 100% at 1K, 40% at 4K, nothing right from 32K on.

how it fails matters too. it never counted the lowercase decoys, it just missed real ones. all but two wrong answers were too low (both of those were 9 counted as 10). at 32K and 64K it found about 60% of the lines, at 100K about half (16 of 30).

notes on the data:
- 3 count trials first died with a connection error (empty reply, 11 to 15 minutes). those aren't model answers, so we reran them instead of counting them as wrong
- latency is from the needle run. the count run happened while the machine was busy (a 1K count prompt took 15 to 60s vs 1.5s for the same size in the needle run), so those times say more about the queue than about gemma

## which curve we went with

the counting one. a commit message has to cover every file that changed, which is the counting task, not the needle task. and the way gemma fails at counting (drops some, keeps going) is exactly what happened in transcript-e2e-commitcraft.txt, where the message left out the files at the end of the diff. if we went by the needle curve we'd think 100K was fine.

the number we design around: **counting fell from 100% at 1K to 40% at 4K.** so we never ask gemma to cover more than about 1K tokens of diff in one prompt.

that's way smaller than a real diff, so "just keep less" isn't enough. the model can't be the thing that keeps track of what's covered.

## the design

**code does the coverage, the model does one small piece at a time.**

1. call `git_diff(mode="stat")`. this gives every changed file. that list is the checklist, and it lives in the agent loop, not in the prompt
2. for each file, get just that file's diff in chunks of at most ~3000 characters (under 1K tokens with the question). ask gemma for a one-line summary of the change. a big file gets split by hunk and summarized hunk by hunk
3. write the message from the list of one-line summaries. 20 files is 20 short lines, well under 1K
4. the loop checks that every file from step 1 got a summary before step 3. if one is missing it asks again. gemma never has to notice a gap on its own (in the e2e run it ignored the `[truncated:` line completely)

## what we keep, summarize, drop

keep in full:
- system prompt + tool list (~600 tokens, never changes)
- the file checklist from stat (in the loop, as data)
- the latest rejection and whatever feedback the user gave

summarize:
- each file's diff into one line (step 2 above)
- older rejections, one line each, like "scope should be parser not agent"
- git_log, turned into a few style rules (which types they use, scope or no scope, capitalisation)

drop:
- raw diff chunks once they've been summarized
- tool results we've already used

## cost

more calls, but each one is short. at ~1.5 to 3s per small prompt, 10 files is ~20 to 30s. one 100K prompt is also ~20s, and at that size gemma gets the count right 0 out of 5 times. same wait, much better odds.

this also means the `max_chars` default in commitcraft_mcp.py (12000, a placeholder from week 7) should drop to about 3000. we'll change it along with tools.md and the README.

## things that could be off

- counting lines scattered through code is harder than summarizing one file's diff, where the change is all in one place. lab 9's eval (20 real diffs) should test whether per-file summaries really are better than one big prompt. if one big prompt does fine on real diffs, we can loosen this
- 5 trials per point is small. 2/5 at 4K could really be anywhere from about 12% to 77%. 1K and 4K are the only points that matter for the decision, so those are the ones to rerun with more trials
- token counts are estimated (3.5 chars per token), not measured
- the question always comes after the context. putting it first might change things

## Nov 17 implementation note (local tests only)

`diff_memory.py` now keeps the deterministic staged-file checklist in code,
reads per-file diffs and breaks long output into <=2,800-character chunks.
`mcp_agent.py` uses this path when a full diff is truncated or longer than
10,000 characters. Each chunk gets a short Gemma summary; raw text is not
retained in the final agent context. Summary failures and exceeding a bounded
40-file/64-chunk budget are explicit errors, not silent omissions. The
existing final guard is still responsible for detecting unsafe output.

Three local tests cover lossless chunking, full file inventory including the
last changed file, and secret-file hiding. The complete offline test suite
passes with a FastMCP test substitute. **Gemma's outcome on case 14 remains
unmeasured after this change**. Run `python3 eval/run.py --ids 14` and compare
with the recorded Nov 16 failure before claiming improvement. The prior
context-rot measurements above are unchanged.
