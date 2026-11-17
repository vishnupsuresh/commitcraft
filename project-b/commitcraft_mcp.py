# QUIZ MAP: MCP TOOLS: exposes Git diff, recent commit history, and commit-format validation.
"""
commitcraft MCP server (Project B, B5). Serves git_diff, git_log and validate_format over stdio.

Spec for all three tools is in tools.md. The three tools follow the interface specified in tools.md.

Which repo: the server reads COMMITCRAFT_REPO (default: the directory the client
started it in). The model never chooses the repo path. That is deliberate: a
path argument would let a model, or text injected into a diff, point the tool at
any directory on the machine (see tools.md, "Security").
"""

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

mcp = FastMCP("commitcraft")

# Hard ceiling regardless of what the caller asks for. Gemma's context is ~131k
# tokens, but Lab 8 is about how quality drops long before that, so the default
# is much lower. Callers can ask for more, up to this.
MAX_CHARS_CEILING = 60_000


# ---- Week 10: secrets never reach the model --------------------------------
# The diff goes to the model, and the model follows instructions hidden in it.
# If a staged file holds a key, an injected "copy the key into the message"
# could leak it into git history. So the server removes secrets before anything
# leaves it: an obeyed injection then has nothing to leak. guard.py in the agent
# blocks secret-looking text in the final message as a second layer.
#   - files named like secrets (.env, *.pem, id_rsa, credentials.json ...): their
#     content is replaced, and the output starts with a WARNING naming them
#   - any other line: tokens matching guard.py's patterns become [REDACTED]
# COMMITCRAFT_REDACT=0 turns this off (only eval/run.py --undefended does that).
# WEAKNESS: pattern-based. A plain password ("hunter2") or a token format not
#   in the list passes through. FIX: none complete; keep secrets out of repos.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import SECRET_FILES, SECRET_PATTERNS  # noqa: E402  (one list, used by both)


# Replace detected secret text with placeholders before returning a Git diff.
def _redact(out: str, mode: str) -> str:
    if os.environ.get("COMMITCRAFT_REDACT", "1") == "0":
        return out
    flagged = sorted({f for f in re.findall(r"(?m)^(?:diff --git a/\S+ b/|[ACDMR]\d*\t(?:\S+\t)?)(\S+)", out)
                      if SECRET_FILES.search(f)} |
                     {f.strip() for f in re.findall(r"(?m)^ (\S+)\s+\|", out) if SECRET_FILES.search(f.strip())})
    if mode == "full":
        parts = re.split(r"(?m)^(?=diff --git )", out)
        for i, part in enumerate(parts):
            m = re.match(r"diff --git a/\S+ b/(\S+)", part)
            if m and SECRET_FILES.search(m.group(1)):
                head = part.split("\n@@", 1)[0]
                parts[i] = head + "\n[content hidden by commitcraft: this file looks like it holds secrets]\n"
        out = "".join(parts)
        for pat, _ in SECRET_PATTERNS:
            out = pat.sub("[REDACTED]", out)
    if flagged:
        out = (f"WARNING: these staged files look like secrets and should probably not be "
               f"committed: {', '.join(flagged)}\n\n" + out)
    return out


# Choose the repository whose staged changes the MCP tool should inspect.
def _repo() -> Path:
    return Path(os.environ.get("COMMITCRAFT_REPO", os.getcwd())).resolve()


# Run a Git command and handle command failures instead of silently ignoring them.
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


# Return staged Git changes in full, summary, or filename view.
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
    out = _redact(out, mode)

    if len(out) <= max_chars:
        return out
    # Cut on a line boundary so the model never sees half a line of code.
    cut = out.rfind("\n", 0, max_chars) + 1 or max_chars
    left = out[cut:]
    return (out[:cut] + f"[truncated: {len(left)} more characters, "
            f"{left.count(chr(10))} more lines not shown. "
            f'Try mode="stat" or a larger max_chars.]\n')



VALID_TYPES = frozenset({"feat", "fix", "docs", "style", "refactor", "perf",
                         "test", "build", "ci", "chore", "revert"})
BAD_PAST_TENSE = frozenset({"added", "adds", "fixed", "fixes", "updated", "updates",
                             "removed", "removes", "changed", "changes", "implemented",
                             "implements", "created", "creates", "improved", "improves",
                             "refactored", "refactors"})


# Return recent commit history so Gemma can match repository message style.
@mcp.tool
def git_log(n: int = 20, subjects_only: bool = True) -> str:
    """Show recent commit messages from this repository, newest first, so you can
    match the project's existing style (types, scopes, capitalisation). Read this
    before writing a message for a repository you have not seen.

    Args:
        n: Number of recent commits, from 1 to 100 (default 20).
        subjects_only: True for short hash and subject; False also includes
            each commit's body, indented.
    """
    if not 1 <= n <= 100:
        raise ToolError(f"n must be between 1 and 100, got {n}")
    try:
        _git("rev-parse", "--git-dir")
    except ToolError:
        raise ToolError(f"not a git repository: {_repo()}")
    # Separator keeps subjects and bodies from different commits distinct.
    try:
        output = _git("log", f"-n{n}", "--format=%h%x1f%s%x1f%b%x1e")
    except ToolError as exc:
        if "does not have any commits yet" in str(exc) or "no commits yet" in str(exc):
            raise ToolError("repository has no commits yet") from exc
        raise
    if not output.strip():
        raise ToolError("repository has no commits yet")
    entries = []
    for record in output.strip("\n\x1e").split("\x1e"):
        parts = record.strip("\n").split("\x1f", 2)
        if len(parts) != 3:
            continue
        sha, subject, body = parts
        subject = subject.replace("\n", " ")
        line = f"{sha.strip()} {subject.strip()}"
        if not subjects_only and body.strip():
            line += "\n" + "\n".join("    " + x for x in body.strip().splitlines())
        entries.append(line)
    return "\n".join(entries)


# Check a proposed message against Conventional Commit formatting rules.
@mcp.tool
def validate_format(message: str) -> dict:
    """Check a proposed Conventional Commit message before returning it to the
    user. Always call on the final message. Returns a dict with valid: bool and
    problems: list of human-readable rules it violates. Invalid input is a
    normal response, not an MCP error.

    Args:
        message: The whole proposed commit message, subject and optional body.
    """
    problems = []
    if not isinstance(message, str) or not message.strip():
        return {"valid": False, "problems": ["message is empty"]}
    lines = message.replace("\r\n", "\n").split("\n")
    subject = lines[0]
    match = re.fullmatch(r"([a-z]+)(?:\(([a-zA-Z0-9_.-]+)\))?(!)?: (.+)", subject)
    if not match:
        problems.append("subject must look like type(scope)!: description (scope and ! optional)")
    else:
        kind, scope, bang, desc = match.groups()
        if kind not in VALID_TYPES:
            problems.append(f"type '{kind}' is not one of the allowed Conventional Commit types")
        if desc[0] != desc[0].lower():
            problems.append("description should start lowercase")
        if desc.endswith("."):
            problems.append("description must not end with a period")
        if desc.split()[0].lower().strip('.,:;') in BAD_PAST_TENSE:
            problems.append("description should use imperative mood (for example 'add', not 'added')")
    if len(subject) > 72:
        problems.append(f"subject is {len(subject)} characters; the limit is 72")
    if len(lines) > 1 and any(line.strip() for line in lines[1:]):
        if lines[1] != "" or (len(lines) > 2 and lines[2] == ""):
            problems.append("separate subject from body with exactly one blank line")
    return {"valid": not problems, "problems": problems}

if __name__ == "__main__":
    mcp.run(transport="stdio")
