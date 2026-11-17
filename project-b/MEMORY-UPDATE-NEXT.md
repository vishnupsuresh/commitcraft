# Next steps for the per-file memory update

The files changed here are `mcp_agent.py`, new `diff_memory.py`, new
`test_diff_memory.py`, and documentation in `README.md` and `memory-design.md`.
No changes were made to the MCP server's tool schema or the tool-approval lock.

1. Preserve your Nov 16 result `eval/results/2026-11-16_2347.json` and your existing report.
2. Replace the three Python files in your local `project-b` with these versions.
3. From `project-b` run `python3 -m pytest -q` (expect 44 tests on the project copy).
4. Run `python3 eval/run.py --ids 14` with the Chatterbox key set in your environment.
5. Inspect case 14's `score`, `status`, and transcript in the newly written JSON.
6. If it improves and has acceptable runtime, rerun `python3 eval/run.py` and update
   `eval-report.md` with new **actual** numbers. Do not overwrite the old baseline.

Caution: the chunk-summary workflow makes more model calls on large diffs. The
class's under-60-second target and large-diff quality have not yet been
verified with the live model. The model can still misunderstand a chunk; the
post-generation guard does not prove semantic correctness. If it exceeds the
budget or fails to summarize a chunk, the agent should not claim coverage.
