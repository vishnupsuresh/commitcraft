# line-counter: an MCP server

Group: Vishnu Suresh, Benny Young, Rithik Trehan

One tool, `count_matching_lines`, served over MCP on **stdio**. It is the Lab 6
tool that our own agent used to answer "how many lines of notes.txt contain
TODO?", now wrapped so any MCP client can call it.

You do not need anything else from our repo. Copy this folder (or point at it in
place) and you have everything.

## Requirements

- Python 3.10+ (we tested on 3.13)
- `pip install "fastmcp>=2.0"`. This is the **standalone** `fastmcp` package, not
  `mcp.server.fastmcp`. We tested on fastmcp 4.1.2.

## Running it

You do not run it yourself: your client starts it as a subprocess and talks to
it over stdin/stdout. No port, no hosting. To check it starts:

```bash
python project-b/mcp_server.py
```

It prints a FastMCP banner to **stderr** and then waits silently on stdin. That
is correct. Press Ctrl-C to stop it.

### Client config

Antigravity CLI (`.agents/mcp_config.json` in the directory you start `agy` from),
and most other clients, use the same shape:

```json
{
  "mcpServers": {
    "line-counter": {
      "command": "python",
      "args": ["project-b/mcp_server.py"]
    }
  }
}
```

`args` is resolved relative to the directory the client starts in. If your
client starts somewhere else, use an absolute path to `mcp_server.py`.

From Python with fastmcp:

```python
from pathlib import Path
from fastmcp import Client

async with Client(Path("project-b/mcp_server.py")) as c:
    r = await c.call_tool("count_matching_lines", {"path": "notes.txt", "word": "TODO"})
    print(r.data)   # 5
```

From the MCP Inspector, no model needed:

```bash
npx @modelcontextprotocol/inspector --cli python project-b/mcp_server.py --method tools/list
```

## The tool

### `count_matching_lines(path, word) -> integer`

Counts how many lines of a text file contain `word`.

| Argument | Type   | Required | Meaning |
|----------|--------|----------|---------|
| `path`   | string | yes | File path **relative to the server's workspace**, e.g. `"notes.txt"`. |
| `word`   | string | yes | The exact text to look for on each line. |

No other arguments are accepted (`additionalProperties: false`).

**Returns** an integer, the number of matching lines (0 if none). It arrives
twice in the result, as the MCP spec allows: as text in `content[0].text`
(`"5"`) and as `structuredContent: {"result": 5}`.

### Matching rules (read these, they are the quiz-able part)

- **Case-sensitive.** `"TODO"` does not match `todo` or `ToDo`.
- **Substring, not whole word.** `"TODO"` matches a line containing `TODOS`.
- **Counts lines, not occurrences.** A line with `TODO` twice counts once.
- The file is read as UTF-8. A binary or non-UTF-8 file is an error.
- There is no case-insensitive option. To count every capitalisation you must
  call once per spelling, and a line with two spellings would then be counted
  twice. We left this out on purpose to keep the Lab 6 behaviour identical.

### The workspace

Every `path` is resolved inside one directory, by default
`project-b/workspace/` next to the server. It ships with `notes.txt` (20 lines).
Ground truth for checking your client:

| Call | Result |
|------|--------|
| `{"path": "notes.txt", "word": "TODO"}` | `5` |
| `{"path": "notes.txt", "word": "todo"}` | `1` |
| `{"path": "notes.txt", "word": "ToDo"}` | `1` |

To serve a different folder, set an environment variable when the client starts
the server (most configs accept an `"env": {...}` key):

```
LINECOUNT_WORKSPACE=/absolute/path/to/folder
```

The server cannot list files. Your agent has to know the filename already.

### Errors

Failures are **MCP tool errors**: the result has `"isError": true` and the reason
in `content[0].text`. The server does not crash and the connection stays open,
so your agent can read the message and try something else.

| Input | `isError` | `content[0].text` |
|-------|-----------|-------------------|
| absolute path, or any `..` component (`"../README.md"`) | true | `path not allowed: ../README.md` |
| symlink that resolves outside the workspace | true | `path not allowed: <path>` |
| file does not exist, or path is a directory | true | `no such file: missing.txt` |
| file is not readable UTF-8 text | true | `could not read file: <path>` |
| missing argument, wrong type (e.g. `word: 5`), extra argument | true | a pydantic validation message naming the argument |

Note for agent builders: in Lab 6 these came back as strings starting with
`ERROR:`. Over MCP they do **not** start with `ERROR:`. Check `isError`. Our
own agent prepends `ERROR: ` itself before showing the result to the model.

## Known weakness

Gemma, given `../README.md`, was told `path not allowed`. It then guessed paths
that do not exist and tried `..` again until our agent's error cap stopped it
(see `transcript-own-agent.txt` and the Lab 7 entry in `FAILURES.md`). The
server is safe, but the description alone does not stop a model from guessing.
Cap tool errors in your loop.

## Files

| File | What it is |
|------|------------|
| `mcp_server.py` | the server |
| `workspace/notes.txt` | sample file the tool reads |
| `mcp_agent.py` | our Lab 6 agent, rewritten as an MCP client (Gemma via Chatterbox) |
| `transcript-own-agent.txt` | client 1: our agent + Gemma calling the server |
| `transcript-inspector.txt` | client 2: the official MCP Inspector calling the same server |
| `../.agents/mcp_config.json` | Antigravity CLI config |
| `lab7-reflection.md` | the start-of-class reflection |
