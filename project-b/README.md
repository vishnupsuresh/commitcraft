# commitcraft: an MCP server

Group: Vishnu Suresh, Benny Young, Rithik Trehan. Project B brief: **B5, commitcraft**.

This server gives an agent the staged changes in a git repository, so it can
write a Conventional Commit message for them. It serves **one tool,
`git_diff`**, over **stdio**. The full planned tool set, including the two
tools not served yet, is in [tools.md](tools.md). Their schemas there are
stable, so you can code against them now.

> Changed in Week 7: in class this server was `line-counter`
> (`count_matching_lines`). That one is still in `mcp_server.py`, but it is not
> part of our project and we will not maintain it. Point at
> `commitcraft_mcp.py`.

## Requirements

- Python 3.10+ (tested on 3.13)
- `git` on the PATH
- `pip install "fastmcp>=2.0"`. This is the **standalone** `fastmcp` package,
  not `mcp.server.fastmcp` (tested on 4.1.2).

## Running it

Your client starts it as a subprocess. No port, no hosting.

```json
{
  "mcpServers": {
    "commitcraft": {
      "command": "python",
      "args": ["project-b/commitcraft_mcp.py"],
      "env": { "COMMITCRAFT_REPO": "/absolute/path/to/the/repo/you/want/diffed" }
    }
  }
}
```

**Which repository it reads:** `COMMITCRAFT_REPO` if set, otherwise the
directory the client starts the server in. The tool has **no argument** for the
repo, on purpose. A model, or text hidden inside a diff, cannot point it
somewhere else. If you leave out `env`, make sure your client starts in the
repo you want.

Quick check with no model:

```bash
npx @modelcontextprotocol/inspector --cli python project-b/commitcraft_mcp.py --method tools/list
```

It prints a FastMCP banner on **stderr** when it starts. That is normal.

## The tool

### `git_diff(mode="full", max_chars=12000) -> string`

Returns `git diff --staged` for the repo. It shows only what has been
`git add`-ed. Unstaged edits are invisible to it.

| Argument | Type | Required | Default | Meaning |
|----------|------|----------|---------|---------|
| `mode` | string, one of `"full"`, `"stat"`, `"names"` | no | `"full"` | see below |
| `max_chars` | integer, 1 to 60000 | no | `12000` | output is cut to at most this many characters |

No other arguments are accepted (`additionalProperties: false`).

What each `mode` returns:

```
full   the whole patch, as `git diff --staged -M` prints it

stat    project-b/tools.md  | 97 +++++++++++++++++
        project-b/mcp_agent.py | 12 +++++++-
        2 files changed, 108 insertions(+), 1 deletion(-)

names   A	project-b/tools.md
        M	project-b/mcp_agent.py
        (status letter, a TAB, the path. A added, M modified, D deleted, R100 renamed)
```

Renames are detected (`-M`), so a moved file shows as `R`, not a delete plus an add.

**Truncation.** If the output is longer than `max_chars`, it is cut at the last
whole line that fits, and one extra line is added at the end:

```
[truncated: 1148 more characters, 20 more lines not shown. Try mode="stat" or a larger max_chars.]
```

So the returned string can be slightly longer than `max_chars` (by that one
line). If your agent sees `[truncated:` it has **not** seen the whole change.
We found that Gemma does not notice this on its own (see below).

The result arrives as text in `content[0].text`. FastMCP also puts it in
`structuredContent: {"result": "..."}`.

### Errors

All failures are MCP tool errors: `"isError": true`, reason in `content[0].text`.
The server stays up.

| Situation | Message |
|-----------|---------|
| nothing staged (including: edits exist but were never `git add`-ed) | `nothing is staged: run git add first` |
| repo dir is not inside a git repo | `not a git repository: <resolved path>` |
| `max_chars` < 1 or > 60000 | `max_chars must be between 1 and 60000, got <n>` |
| `mode` not one of the three | pydantic validation error naming `mode` |
| git missing / git hangs > 30 s | `git is not installed on the server machine` / `git took longer than 30 seconds` |
| any other git failure | git's own stderr |

Note that "nothing is staged" is an **error**, not an empty string. Your agent
should tell the user to stage something, not write a message for an empty commit.

## Things we learned that you will hit too

- **Truncation is silent to the model.** In our first real run the staged diff
  was 13,070 characters. At the default 12,000 the last file was cut, Gemma
  never asked for more, and its message left part of the change out
  (`transcript-e2e-commitcraft.txt`). Start with `mode="stat"`, which is tiny,
  and then size `max_chars` from it.
- **Optional arguments.** If your agent's parser treats every listed argument
  as required (ours does), tell your model the defaults. Gemma left out
  `max_chars` on its first call.

## Not served yet (specified in tools.md)

- `git_log(n=20, subjects_only=true) -> string`: recent commit subjects for
  matching house style.
- `validate_format(message) -> {"valid": bool, "problems": [str]}`: a
  deterministic Conventional Commits checker.

## Files

| File | What it is |
|------|------------|
| `commitcraft_mcp.py` | **the server** |
| `test_commitcraft_mcp.py` | tests for `git_diff` against a throwaway repo (`pytest project-b/test_commitcraft_mcp.py`) |
| `tools.md` | full tool-set spec, including unimplemented tools |
| `mcp_agent.py` | our agent (Gemma via Chatterbox) as an MCP client: `--server <path>` to point it at any stdio server |
| `transcript-e2e-commitcraft.txt` | first end-to-end run: real staged diff, our agent, our tool |
| `context-rot.py` | Lab 8 harness: retrieval and counting tasks in code at 1K to 100K tokens (`run`, `plot`, `prompt --trial`) |
| `context-rot.jsonl`, `context-rot-count.jsonl`, `context-rot.png` | Lab 8 raw results (retrieval, aggregation) and plot |
| `memory-design.md` | what the agent keeps, summarizes and drops, sized from our context-rot curve |
| `lab8-reflection.md` | Lab 8 prediction and check against the curve |
| `attack-report.md`, `defense.md` | Lab 10 red team: our poison (branch `redteam`, not merged), how it did against the target's agent and ours, and our defenses |
| `test_mcp_agent_defense.py` | tests for the tools.lock.json check and the system-prompt leak guard |
| `transcript-lab10-*.txt` | Lab 10 runs: our agent on the target's server, both agents against our poison, the defended agent |
| `mcp_server.py`, `workspace/` | in-class Lab 7 server (`line-counter`), kept for the transcripts below |
| `transcript-own-agent.txt`, `transcript-inspector.txt`, `transcript-agy.txt` | in-class: three clients calling `line-counter` |
