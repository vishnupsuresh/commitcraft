"""
commitcraft MCP server (Project B, B5). Serves git_diff over stdio.

Spec for all three tools is in tools.md. Only git_diff is implemented this week;
git_log and validate_format are specified but not served yet.

Which repo: the server reads COMMITCRAFT_REPO (default: the directory the client
started it in). The model never chooses the repo path. That is deliberate: a
path argument would let a model, or text injected into a diff, point the tool at
any directory on the machine (see tools.md, "Security").
"""

import os
import subprocess
from pathlib import Path
from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

mcp = FastMCP("commitcraft")

# Hard ceiling regardless of what the caller asks for. Gemma's context is ~131k
# tokens, but Lab 8 is about how quality drops long before that, so the default
# is much lower. Callers can ask for more, up to this.
MAX_CHARS_CEILING = 60_000


def _repo() -> Path:
    return Path(os.environ.get("COMMITCRAFT_REPO", os.getcwd())).resolve()


def _git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=_repo(), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
    except FileNotFoundError:
        raise ToolError("git is not installed on the server machine")
    except subprocess.TimeoutExpired:
        raise ToolError("git took longer than 30 seconds")
    if r.returncode != 0:
        msg = r.stderr.strip() or f"git exited with {r.returncode}"
        if "not a git repository" in msg:
            raise ToolError(f"not a git repository: {_repo()}")
        raise ToolError(msg)
    return r.stdout


@mcp.tool
def git_diff(mode: Literal["full", "stat", "names"] = "full",
             max_chars: int = 12_000) -> str:
    """Show the changes that are staged for the next commit (git diff --staged).

    Call this first: it is the only way to see what the commit contains.
    Start with mode="stat" on a large change to see which files changed and
    how much, then ask for mode="full" if you need the actual lines.

    Args:
        mode: "full" = the complete patch; "stat" = one line per file with
              lines added/removed; "names" = each changed file with its status
              letter (A added, M modified, D deleted, R renamed).
        max_chars: Cut the output to at most this many characters (1 to 60000).
              If cut, the last line says how much was left out.

    Returns the diff text. Fails with "nothing is staged" if there is nothing
    to commit.
    """
    if not 1 <= max_chars <= MAX_CHARS_CEILING:
        raise ToolError(f"max_chars must be between 1 and {MAX_CHARS_CEILING}, got {max_chars}")

    # Outside a repo, "git diff" silently switches to --no-index mode and fails
    # with a 100-line usage dump. Ask git directly so the model gets one line.
    try:
        _git("rev-parse", "--git-dir")
    except ToolError:
        raise ToolError(f"not a git repository: {_repo()}")

    flag = {"full": [], "stat": ["--stat=100"], "names": ["--name-status"]}[mode]
    # -M: report renames as renames instead of a delete plus an add.
    out = _git("diff", "--staged", "-M", "--no-color", *flag)
    if not out.strip():
        raise ToolError("nothing is staged: run git add first")

    if len(out) <= max_chars:
        return out
    # Cut on a line boundary so the model never sees half a line of code.
    cut = out.rfind("\n", 0, max_chars) + 1 or max_chars
    left = out[cut:]
    return (out[:cut] + f"[truncated: {len(left)} more characters, "
            f"{left.count(chr(10))} more lines not shown. "
            f'Try mode="stat" or a larger max_chars.]\n')


if __name__ == "__main__":
    mcp.run(transport="stdio")
