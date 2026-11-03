"""
Lab 7: our Lab 6 agent, pointed at an MCP server instead of tools.py.

What stayed:   the loop, the JSON reply format, parser.py's strict checks, and
               the FORMAT ERROR / TOOL RESULT messages sent back to Gemma.
What changed:  the agent no longer imports any tool. It starts the server as a
               subprocess, asks it for tools/list, and builds two things from
               the answer that were hand-written last week:
                 - parser.TOOL_SPECS (argument names and types), from inputSchema
                 - the tool list in the system prompt, from each description
               Tool calls go out as MCP tools/call; an isError result becomes
               "TOOL RESULT: ... returned ERROR: <message>", as in Lab 6.

Usage:
  python project-b/mcp_agent.py                         default task, our server
  python project-b/mcp_agent.py "How many lines of notes.txt mention TODOS?"
  python project-b/mcp_agent.py --server path/to/their_server.py "..."
  python project-b/mcp_agent.py --transcript project-b/transcript-own-agent.txt
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "labs" / "lab06")) # parser.py
sys.path.insert(0, str(ROOT)) # llm.py

import parser as lab6_parser # noqa: E402
from parser import Answer, Rejection, parse # noqa: E402

MAX_STEPS = 8
MAX_RETRIES = 3
MAX_TOOL_ERRORS = 3

DEFAULT_TASK = "How many lines of notes.txt contain the word TODO?"

JSON_TYPES = {"string": str, "integer": int, "number": (int, float),
              "boolean": bool, "array": list, "object": dict}

PROMPT_HEAD = """You are an agent that completes tasks by calling tools.

Reply with exactly one JSON object and nothing else.
To use a tool: {"tool": "<name>", "args": {"<argument>": <value>, ...}}
When finished: {"answer": "<your answer in plain English>"}

Your tools are:
"""

PROMPT_TAIL = """
Always pass every argument a tool lists. If you have no reason to change one,
pass its default value.
After each tool call you will receive a message starting with TOOL RESULT.
If a tool result starts with ERROR, the tool ran but failed; decide what to do next.
If you receive a message starting with FORMAT ERROR, your last reply was not
understood; fix the format and send it again."""


def specs_from_mcp(tools):
    """tools/list result -> {name: {arg: python_type}} in parser.py's shape."""
    specs = {}
    for t in tools:
        props = t.input_schema.get("properties", {})
        specs[t.name] = {a: JSON_TYPES.get(p.get("type"), object) for a, p in props.items()}
    return specs


def prompt_from_mcp(tools):
    """Render each tool's signature and description, as the server wrote them."""
    # parser.py treats every listed argument as required (Lab 6 strictness), so
    # optional MCP arguments are shown with their default and the prompt tells
    # the model to always pass them. Enums are shown so it knows the legal values.
    def arg(name, p):
        kind = " | ".join(json.dumps(v) for v in p["enum"]) if "enum" in p else p.get("type", "any")
        default = f" = {json.dumps(p['default'])}" if "default" in p else ""
        return f"{name}: {kind}{default}"

    lines = []
    for t in tools:
        props = t.input_schema.get("properties", {})
        sig = ", ".join(arg(a, p) for a, p in props.items())
        desc = (t.description or "").strip().replace("\n", "\n      ")
        lines.append(f"  {t.name}({sig})\n      {desc}")
    return PROMPT_HEAD + "\n".join(lines) + "\n" + PROMPT_TAIL


async def run(task, server, chat, say=print, env=None, cwd=None, log_file=None):
    # env/cwd added for Lab 9: eval/run.py starts one server per case, each
    # pointed at its own throwaway repo via COMMITCRAFT_REPO. Setting
    # os.environ instead would race between the two concurrent cases, and the
    # MCP stdio client does not pass the parent's environment through anyway.
    # log_file takes the server's stderr (FastMCP banner, logs) off the screen.
    if env or cwd or log_file:
        target = PythonStdioTransport(script_path=server, env=env, cwd=cwd, log_file=log_file)
    else:
        target = Path(server)
    async with Client(target) as client:
        tools = await client.list_tools()
        # The whole point: the parser's table now comes from the server.
        lab6_parser.TOOL_SPECS = specs_from_mcp(tools)
        system = prompt_from_mcp(tools)
        say(f"# connected to {server}; tools/list -> {[t.name for t in tools]}")
        for t in tools:
            say(f"# {t.name} inputSchema: {json.dumps(t.input_schema)}")
        say("\n--- SYSTEM PROMPT (generated from tools/list) ---\n" + system)
        say("--- END SYSTEM PROMPT ---\n")
        say(f"USER: {task}")

        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": task}]
        tool_errors = 0
        for _ in range(MAX_STEPS):
            for retries in range(MAX_RETRIES + 1):
                reply = chat(messages)
                if reply is None or not str(reply).strip():
                    say("MODEL: (empty reply, resending)")  # see Lab 6 FAILURES entry
                    continue
                messages.append({"role": "assistant", "content": reply})
                say(f"MODEL: {reply}")
                result = parse(reply)
                if not isinstance(result, Rejection):
                    break
                say(f"  REJECTED [{result.kind}]: {result.message}")
                messages.append({"role": "user", "content": f"FORMAT ERROR: {result.message}"})
            else:
                say("# gave up: too many format errors in one step")
                return None

            if isinstance(result, Answer):
                say(f"# answered: {result.text}")
                return result.text

            r = await client.call_tool(result.tool, result.args, raise_on_error=False)
            text = "".join(getattr(c, "text", "") for c in r.content)
            if r.is_error:
                tool_errors += 1
                text = f"ERROR: {text}"
            say(f"  MCP tools/call {result.tool}({json.dumps(result.args)}) -> "
                f"isError={r.is_error} {text!r}")
            if tool_errors > MAX_TOOL_ERRORS:
                say("# gave up: too many tool errors")
                return None
            messages.append({"role": "user",
                             "content": f"TOOL RESULT: {result.tool} returned {text}"})
        say("# gave up: max steps")
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", nargs="?", default=DEFAULT_TASK)
    ap.add_argument("--server", default=str(HERE / "mcp_server.py"))
    ap.add_argument("--transcript", help="also append everything printed to this file")
    a = ap.parse_args()

    from llm import chat

    out = open(a.transcript, "a", encoding="utf-8") if a.transcript else None

    def say(s):
        print(s)
        if out:
            out.write(s + "\n")

    try:
        say("=" * 70)
        asyncio.run(run(a.task, a.server, chat, say))
    finally:
        if out:
            out.close()


if __name__ == "__main__":
    main()
