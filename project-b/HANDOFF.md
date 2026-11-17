# Project B — completion and verification handoff

## Implemented in this working copy

- `git_log(n, subjects_only)` and `validate_format(message)` MCP tools.
- Tests for tool behavior (including an empty-history repo and invalid messages).
- Agent prompt guidance to inspect all staged files, check commit style,
  recognize breaking changes, and validate the final message.
- Agent-side deterministic validation with bounded retry when the tool
  reports an invalid Conventional Commit message.
- Interactive approval/rejection flow (`--interactive`), retaining recent
  user feedback within the current process's sequence of suggestions.
- Updated tool schemas, README, a source-grounded decision log, and clearer
  distinction between historical and new test results.

## Still requires the class/team environment — not safe to claim completed

1. Install `fastmcp`, then review and regenerate `tools.lock.json` using
   `python project-b/mcp_agent.py --approve --server project-b/commitcraft_mcp.py`.
   The historical lock pins only `git_diff`, so strict mode will refuse to run
   until approved. Confirm the new schema matches your installed FastMCP.
2. Stage a real test change and run an end-to-end CommitCraft proposal through
   Chatterbox; exercise accept/reject feedback and a breaking API change.
3. Rerun all 20 core cases plus 7 security cases with defenses enabled.
   Keep `eval/baseline.json` as the 0.95 historical reference. Add actual run
   identifiers and scores to `eval-report.md`, including any regressions.
4. Implement and evaluate the full per-file/hunk summarization design from
   `memory-design.md` if it remains a project deliverable. The current agent
   does not guarantee full coverage of a diff larger than 60,000 characters.
5. Run **the same agent and same fixtures** on a frontier model. Record model,
   version, settings, observed metrics, cases and mechanisms, not just a rating.
6. Verify the MCP server's class-registry publication and demonstrate that your
   agent consumes an MCP tool **from another group**, recording the schema and
   integration transcript. A local file alone does not prove publication.
7. Have the team verify and amend `decision-log.md`, finalize at least three
   failure modes and one unfixed failure in `eval-report.md`, then prepare the
   7-minute demo and individual code-tracing quiz.

## Testing in the editing environment

`fastmcp` was unavailable and could not be installed because network access
was disabled. A lightweight FastMCP import stub was used solely for offline
unit tests of Python tool functions, guards, and descriptions. **This does not
prove that the MCP transport, schema handshake, Chatterbox calls, or evaluation
harness runs successfully.** The existing self-test of `eval/score.py` also
passes 27/27. No new model score has been measured.

## Suggested merge process

Make a new branch in VS Code, copy these project-b updates into that branch,
inspect the diff, install dependencies, approve new tool descriptions and
record the new lockfile, run unit tests and full eval, then open a pull request.
Do not overwrite teammates' concurrent changes or commit secrets.
