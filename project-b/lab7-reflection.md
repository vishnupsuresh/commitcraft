# Lab 7 reflection: the case for not adopting MCP

## The strongest case against

Our Lab 6 format works, and we have numbers for it. Over 10 + 10 runs Gemma made
2 rejections and 0, and every one of those turned out to be Chatterbox returning
`None`, not a format mistake (Lab 6 entry in `FAILURES.md`). `parser.py` has tests
for all five malformed cases. Throwing that away means giving up things we can
see for things we have to trust:

1. **We control every byte.** Our parser is about 200 lines and we can explain
   each rejection message. Inside FastMCP, the schema is generated, validation
   is pydantic, and transport is JSON-RPC over stdio. When something breaks we
   are debugging someone else's library, and the library is moving fast. Lab 7
   itself warns that `fastmcp` and `mcp.server.fastmcp` have drifted apart, and
   the version we installed (4.1.2) already printed deprecation warnings for
   field names from version 2.
2. **The protocol does not touch our real problem.** MCP standardises the
   client to server half. The model to client half is unchanged: Gemma still
   has to write a tool call in *some* text format, and our agent still needs
   `parser.py`, the retry loop, and the five malformed cases to turn Gemma's
   text into a `tools/call`. `mcp_agent.py` still imports `parser.py`. MCP
   removed the hand-written tool table. It did not remove the hard part.
3. **More moving parts.** A function call became a subprocess, a handshake, and
   a JSON-RPC session. Startup takes a couple of seconds, and the FastMCP banner
   hits stderr on every launch. For one agent calling three local functions,
   that is overhead with no benefit.
4. **n x m only hurts if you have n and m.** We have one agent and one set of
   tools. If nobody else ever calls our tools, the adapter count is 1.

## What changed our mind

Point 4 is the one that fails, and it failed during the lab:

- **The second client was free.** The MCP Inspector, written by people who have
  never seen our code, listed our tool, read its schema, and called it with
  zero changes to `mcp_server.py` (`transcript-inspector.txt`). Last week's
  format could not have done that. Nobody outside this repo can parse
  `{"tool": ..., "args": ...}` without reading our `format.md`.
- **The client the syllabus named was replaced mid-term** (Gemini CLI to
  Antigravity). The only thing that changed was a config file.
- **Schema drift went away.** In Lab 6, `parser.py` had a comment admitting that
  adding a tool meant editing `tools.py` *and* `TOOL_SPECS`. Now the type
  annotations are the single source, and `mcp_agent.py` reads the table from
  `tools/list`. The prompt describes the tool in words the server wrote.
- **Errors have a real channel.** `isError: true` replaced the convention that a
  string starting with `ERROR:` means failure. Before, a file whose first line
  was `ERROR: ...` would have looked like a tool failure.

What would still change it back: if the model to client half were the real
cost (it was, in Lab 6), and nobody but us ever consumed the tools. For a private
one-off script we would still skip MCP. For anything another group, or another
company's client, has to call, the trade is worth it. In Project B both are true.
