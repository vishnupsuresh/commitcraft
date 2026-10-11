"""
Tool contract tests (in-class step 2, made repeatable). No model involved.
They run against a temp workspace so they never touch the committed notes.txt.
"""

from pathlib import Path

import pytest

import tools


@pytest.fixture(autouse=True)
def temp_workspace(tmp_path, monkeypatch):
    # _get_path reads the module-level WORKSPACE at call time, so patching it
    # redirects every tool to an empty temp folder for the test.
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path)
    (tmp_path / "notes.txt").write_text(
        "# TODO: fix this\nTODOS list\ntodo lower\nnothing here\nToDo mixed\n"
    )
    return tmp_path


def test_read_existing():
    assert tools.read_file("notes.txt").startswith("# TODO")


def test_read_missing_returns_error():
    assert tools.read_file("nope.txt") == "ERROR: no such file: nope.txt"


@pytest.mark.parametrize("bad", ["../tools.py", "/etc/passwd", "a/../../x"])
def test_bad_paths_rejected(bad):
    assert tools.read_file(bad) == f"ERROR: path not allowed: {bad}"
    assert tools.write_file(bad, "x") == f"ERROR: path not allowed: {bad}"


def test_dots_inside_a_name_are_allowed():
    # Path(...).parts checks for a ".." COMPONENT, not the substring, so a file
    # named "v1..2.txt" is legal. Stricter than needed is fine; this documents it.
    assert tools.write_file("v1..2.txt", "x").startswith("wrote")


def test_empty_path_returns_error_not_crash():
    # "" resolves to the workspace folder itself. Neither tool should raise.
    assert tools.read_file("").startswith("ERROR:")
    assert tools.write_file("", "x").startswith("ERROR:")


def test_count_is_case_sensitive_substring():
    # "# TODO: fix this" and "TODOS list" match; "todo" and "ToDo" do not.
    assert tools.count_matching_lines("notes.txt", "TODO") == 2


def test_count_missing_file():
    assert tools.count_matching_lines("nope.txt", "TODO") == "ERROR: no such file: nope.txt"


def test_write_then_read(temp_workspace):
    # Your confirmation ends with "." (the lab example does not). Harmless.
    assert tools.write_file("report.txt", "5") == "wrote 1 bytes to report.txt."
    assert (temp_workspace / "report.txt").read_text() == "5"


def test_symlink_escape_blocked(temp_workspace, tmp_path_factory):
    # Passes the "/" and ".." string checks, so only the resolve() check in
    # _get_path stops it.
    outside = tmp_path_factory.mktemp("outside")
    (outside / "secret.txt").write_text("secret")
    (temp_workspace / "link").symlink_to(outside)
    assert tools.read_file("link/secret.txt").startswith("ERROR: path not allowed")


def test_binary_file_returns_error_not_crash(temp_workspace):
    (temp_workspace / "blob.bin").write_bytes(b"\xff\xfe\x00TODO")
    assert tools.read_file("blob.bin").startswith("ERROR:")
    assert tools.count_matching_lines("blob.bin", "TODO").startswith("ERROR:")


def test_committed_notes_has_five_todo_lines(monkeypatch):
    # Real workspace, so the expected answer for the job is pinned at 5.
    monkeypatch.setattr(tools, "WORKSPACE", Path(tools.__file__).resolve().parent / "workspace")
    assert tools.count_matching_lines("notes.txt", "TODO") == 5
