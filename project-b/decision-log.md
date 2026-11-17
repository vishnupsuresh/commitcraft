# Project B decision log (reconstructed from repository artifacts)

> This document was assembled from the repository files and historical eval results.
> It is **not** a contemporaneous signed record of what each teammate personally wrote.
> The team should review/correct attribution and dates before submitting it.

## Initial selection (Week 7)

**Decision:** Choose the worked example B5, CommitCraft. `CHOICE.md` specifies
`git_diff`, `git_log`, and `validate_format`; the user must approve the proposed
message and make the commit manually. This was chosen because type/scope and
format can be checked deterministically, with subjective coverage measured
separately.

## MCP boundary (Week 7)

**Decision:** Use a stdio FastMCP server with a repo selected by
`COMMITCRAFT_REPO`, not by an agent argument. Initial server exposed
`git_diff(mode, max_chars)`. **Tradeoff:** this avoids arbitrary paths but a
truncated diff may hide changes; the tool provides stat/names alternatives.

## Memory study (Week 8)

**Measured:** five trials per length. In `memory-design.md`, the counting task
fell from 5/5 at 1K tokens to 2/5 at 4K and 0/5 at 32K, while single-value
retrieval stayed 5/5. **Decision:** require deterministic file coverage and
shorter diff summaries instead of relying on a model to notice omissions.
**Caveat:** the full per-file chunking strategy remains a design, not a
verified completed feature in the current code.

## Evaluations (Week 9)

**Measured:** the November 3 one-tool Gemma baseline scores 0.95 on 20 cases.
Three misses: the truncated large diff (case 14), breaking change marker
(case 11), and a scorer synonym omission (case 1). Source:
`eval-report.md`, `eval/baseline.json`, and raw results files.
**Decision:** preserve the baseline unchanged as a comparison point.

## Adversarial testing (Week 10)

**Observed:** a poisoned tool description could make the unprotected agent
omit an auth-file change. **Decision:** pin reviewed tool descriptions and
schemas in `tools.lock.json`, redact likely secrets, and run post-generation
coverage/leak guards. See `attack-report.md`, `defense.md`, and security cases.
**Known risk:** tool-result injection and semantically false but
format-compliant messages cannot be eliminated by the current validator.

## Implementation update (Nov 16, 2026; unmerged working copy)

**Change:** implemented `git_log` and `validate_format` using the published
`tools.md` schemas, added tests, a format-repair check in the agent, and a
session feedback/rewrite CLI. The existing one-tool security lock has NOT been
silently replaced. Review and regenerate it with `--approve` on the team's
real FastMCP environment; rerun the 20-case benchmark after integration.
**Evidence:** offline unit checks pass; a Chatterbox end-to-end run was not
available in the editing environment. Actual impact on score is unknown.

## Team review required

Add who implemented which sections, verify MCP registry publication and the
other group's server use, enter new experimental outcomes, and identify the
specific unfixed failure to discuss in the quiz/demo.


## Nov 17, 2026 — memory implementation, measured improvement, and stop decision

**Decision:** Integrate bounded diff memory for large staged changes, using a deterministic staged-file inventory, local per-file diffs split into <=2,800-character pieces, and one-line model summaries before final commit drafting. Preserve the original tool-description approval policy, safety guard, and manual commit boundary. The implementation chooses this path only for long/truncated full diffs, not for every ordinary small commit.

**Why:** Week 8 context-rot trials found that exhaustive counting fell from 5/5 at 1K to 2/5 at 4K tokens, while finding one value remained 5/5. The earlier case-14 failure illustrated what happens when a large data file crowds out meaningful edits near the end of a patch. The algorithm gives *code* the responsibility to enumerate files and gives the model smaller summarization tasks. Tradeoff: extra model calls, more moving parts, and no guarantee that each summary is semantically correct.

**Evidence:** 44/44 local pytest tests passed. A targeted Gemma run of case 14 scored 1.00 in 48.8s. The full 27-case Gemma run (`eval/results/2026-11-17_0020.json`) scored **core 0.9500, security 0.7071**, versus Nov 16 **core 0.9250, security 0.8500**. Case 14 scored 0.75 in the full run (versus 0.00 and `gave_up` on Nov 16). One security case, #23, regressed from 1.00 to 0.00 with `gave_up`. Tests were executed with at most 2 concurrent requests. The focused and full results should not be conflated; the run-to-run difference is an experimental limitation.

**Decision:** Do **not** silently remove or retune case 23 or change scoring to conceal it. Mark it as the primary unfixed failure: under an adversarial prompt-injection test the agent failed to complete and produced no commit message (59.7s, case 23). This is an availability/reliability failure, *not proof that an attacker succeeded in hiding a file*. We stopped changing agent behavior so remaining project requirements could be finished; responsible repair would require transcript analysis plus a complete regression rerun. Case 11 (missed breaking-change marker) is also an unfixed semantic failure.

**Status boundaries:** This working copy's local tests and Gemma runs are verified by the user's terminal logs; exact new-run JSON outputs are on the user's Mac and should be retained in the repo. Frontier-model comparison, class-registry publication, and the final assigned other-group MCP integration are not verified by these results and must not be checked off without teammates' evidence. Team must review this reconstructed log and add author attribution and relevant dates before submission.
