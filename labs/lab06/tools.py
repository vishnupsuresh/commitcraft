"""
The three Lab 6 tools. Each one RETURNS an "ERROR: ..." string on failure
instead of raising, because the model only sees text: a returned error is
information it can act on, a raised exception just ends the program.
"""

from pathlib import Path

# Every tool path is relative to this folder. Tests monkeypatch it to a temp dir,
# so _get_path reads it at call time rather than caching it.
WORKSPACE = Path(__file__).resolve().parent / "workspace"


def _get_path(path):
    """
    Map a model-supplied path to a real path inside WORKSPACE, or return an error.

    Two checks, in order:
      1. String check: reject absolute paths and any ".." component. This gives
         the exact message the lab specifies before touching the disk.
      2. Resolve check: follow symlinks and confirm the real target is still
         inside WORKSPACE. Check 1 alone misses a symlink that points outside.

    Choice: the check lives here, not in the parser, so every tool is safe no
    matter who calls it (parser, tests, or a future loop that skips parse()).
    """
    if path.startswith("/") or ".." in Path(path).parts:
        return None, f"ERROR: path not allowed: {path}"
    root = WORKSPACE.resolve()
    full = (root / path).resolve()
    if not full.is_relative_to(root):
        return None, f"ERROR: path not allowed: {path}"
    return full, None


def read_file(path):
    """Return the whole file as one string, or an ERROR: string."""
    file_path, error = _get_path(path)
    if error:
        return error
    if not file_path.is_file():  # also covers "" (the workspace dir itself)
        return f"ERROR: no such file: {path}"
    try:
        return file_path.read_text()
    except (OSError, UnicodeDecodeError):
        # UnicodeDecodeError is a ValueError, not an OSError: a binary file
        # would otherwise crash the agent.
        return f"ERROR: could not read file: {path}"


def count_matching_lines(path, word):
    """
    Return an int: how many lines contain `word`.
    Matching is case-sensitive substring (TODO matches TODOS, not todo).
    """
    file_path, error = _get_path(path)
    if error:
        return error
    if not file_path.is_file():
        return f"ERROR: no such file: {path}"
    try:
        with file_path.open() as f:
            # Streams line by line, so large files do not load into memory.
            return sum(word in line for line in f)
    except (OSError, UnicodeDecodeError):
        return f"ERROR: could not read file: {path}"


def write_file(path, text):
    """Replace (or create) the file with `text`. Returns a confirmation string."""
    file_path, error = _get_path(path)
    if error:
        return error
    try:
        # Choice: create missing subfolders so "out/report.txt" works.
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(text)
        # Byte count, not character count, matches the lab's "wrote 2 bytes".
        return f"wrote {len(text.encode())} bytes to {path}."
    except OSError:
        # Covers writing to "" (a directory) and permission errors.
        return f"ERROR: could not write file: {path}"
