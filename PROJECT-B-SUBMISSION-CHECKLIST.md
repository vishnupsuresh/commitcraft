# CommitCraft — remaining submission checklist (Nov 17, 2026)

## Verified

- [x] Agent runs with Gemma/Chatterbox and three MCP tools: `git_diff`, `git_log`, `validate_format`
- [x] Human feedback/rewrite functionality added; a normal end-to-end agent run succeeded
- [x] Staged-diff memory implementation and 44 local automated tests passed
- [x] 20 core + 7 security eval cases with deterministic scorer and bounded concurrency
- [x] Core 0.9500 and security 0.7071 reported from the latest full eval
- [x] Three-plus concrete failure modes and at least one deliberately unfixed failure documented

## Confirm with team before claiming complete

- [ ] Copy the *latest* `eval/results/2026-11-17_0014.json` and `2026-11-17_0020.json` into the final project if not already there; do not overwrite baseline
- [ ] Replace `project-b/eval-report.md` with the revised final draft; keep older measured observations as historical records
- [ ] Replace `project-b/decision-log.md` with the revised final draft, verify dates and teammate attribution
- [ ] Ensure final code changes are integrated into the team's actual GitHub repository, not only the second local VS Code folder
- [ ] Publish/confirm one MCP tool on the class registry with proof
- [ ] Confirm actual consumption of the assigned other group's MCP server, tool name/schema and transcript
- [ ] Frontier-model comparison performed by teammates, with same harness/cases and measured delta in report
- [ ] Rehearse 7-minute live demo, including one adversarial input and a rejection/feedback turn
- [ ] Check `README.md` contains current run commands; confirm no API keys or local absolute paths committed
- [ ] Team reviews reconstructed decision log and prepares for individual code-tracing quiz

The `gave_up` on case 23 is **not a blocker by itself**: the rubric explicitly asks for at least one unresolved failure, honestly explained. The frontier comparison, other-group MCP use, and registry publication are separate assignment deliverables; they are not optional just because the eval is complete.
