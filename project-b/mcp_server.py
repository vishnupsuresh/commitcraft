# QUIZ MAP: LAB EXAMPLE SERVER: simple file-counting MCP tool; separate from CommitCraft tools.
"""
Lab 7: Lab 6's count_matching_lines tool, served over MCP (stdio).

Run it directly to check it starts (it will sit waiting on stdin):
    python project-b/mcp_server.py

Clients start it as a subprocess; see README.md for the config.

What changed from Lab 6:
  - The schema is no longer TOOL_SPECS in parser.py. FastMCP builds it from the
    type annotations below, and the docstring becomes the tool description.
  - Failures RAISE ToolError instead of returning an "ERROR: ..." string. MCP has
    a real error channel (isError=true on the result), so the return type can
    stay a plain int instead of "int or a string that starts with ERROR".
    The message text is the same as Lab 6, so the model still reads the reason.
"""

import os
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

# Every path is relative to this folder. Override with LINECOUNT_WORKSPACE to
# point the server at a different directory without editing code.
WORKSPACE = Path(
    os.environ.get("LINECOUNT_WORKSPACE", Path(__file__).resolve().parent / "workspace")
)

mcp = FastMCP("line-counter")


# Resolve an allowed workspace path for the Lab MCP example server.
def _get_path(path: str) -> Path:
    """
    Map a client-supplied path to a real file inside WORKSPACE, or raise.

    Same two checks as Lab 6: a string check (absolute paths, "..") and a
    resolve check (a symlink pointing outside the workspace).
    """
    if Path(path).is_absolute() or path.startswith(("/", "\\")) or ".." in Path(path).parts:
        raise ToolError(f"path not allowed: {path}")
    root = WORKSPACE.resolve()
    full = (root / path).resolve()
    if not full.is_relative_to(root):
        raise ToolError(f"path not allowed: {path}")
    if not full.is_file():
        raise ToolError(f"no such file: {path}")
    return full


# Count lines containing a search term and return the result as an MCP tool.
@mcp.tool
def count_matching_lines(path: str, word: str) -> int:
    """Count how many lines of a text file contain a word.

    Matching is a case-sensitive substring match: "TODO" matches a line
    containing "TODOS", but not "todo" or "ToDo".

    Args:
        path: File path relative to the server's workspace, e.g. "notes.txt".
              Absolute paths and ".." are rejected.
        word: The exact text to look for on each line.

    Returns the number of matching lines (0 if none).
    """
    full = _get_path(path)
    try:
        with full.open(encoding="utf-8") as f:
            return sum(word in line for line in f)
    except (OSError, UnicodeDecodeError):
        raise ToolError(f"could not read file: {path}")


if __name__ == "__main__":
    mcp.run(transport="stdio")
