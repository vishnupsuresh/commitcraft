"""Tests for git_diff, run against a throwaway git repo. pytest project-b/test_commitcraft_mcp.py"""

import subprocess

import pytest
from fastmcp.exceptions import ToolError

import commitcraft_mcp as server

git_diff = getattr(server.git_diff, "fn", server.git_diff)  # FastMCP may wrap the function


def sh(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    sh(tmp_path, "init", "-q")
    sh(tmp_path, "config", "user.email", "t@example.com")
    sh(tmp_path, "config", "user.name", "t")
    (tmp_path / "a.py").write_text("x = 1\n")
    sh(tmp_path, "add", "a.py")
    sh(tmp_path, "commit", "-qm", "init")
    monkeypatch.setenv("COMMITCRAFT_REPO", str(tmp_path))
    return tmp_path


def test_nothing_staged_is_an_error(repo):
    with pytest.raises(ToolError, match="nothing is staged"):
        git_diff()


def test_unstaged_changes_are_not_shown(repo):
    (repo / "a.py").write_text("x = 2\n")  # changed but not added
    with pytest.raises(ToolError, match="nothing is staged"):
        git_diff()


def test_full_stat_names(repo):
    (repo / "a.py").write_text("x = 2\n")
    (repo / "b.py").write_text("y = 1\n")
    sh(repo, "add", "-A")
    full = git_diff("full")
    assert "-x = 1" in full and "+x = 2" in full and "+y = 1" in full
    assert "a.py" in git_diff("stat") and "|" in git_diff("stat")
    names = git_diff("names")
    assert "M\ta.py" in names and "A\tb.py" in names


def test_truncation_cuts_on_a_line_and_says_so(repo):
    (repo / "big.py").write_text("".join(f"line_{i} = {i}\n" for i in range(500)))
    sh(repo, "add", "big.py")
    out = git_diff("full", max_chars=300)
    body, note = out.rsplit("[truncated:", 1)
    assert len(body) <= 300 and body.endswith("\n")
    assert "more lines not shown" in note


def test_max_chars_bounds(repo):
    for bad in (0, -5, 60_001):
        with pytest.raises(ToolError, match="max_chars"):
            git_diff("full", max_chars=bad)


def test_not_a_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("COMMITCRAFT_REPO", str(tmp_path))
    with pytest.raises(ToolError, match="not a git repository"):
        git_diff()
