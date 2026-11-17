"""Tests for git_diff, run against a throwaway git repo. pytest project-b/test_commitcraft_mcp.py"""

import subprocess

import pytest
from fastmcp.exceptions import ToolError

import commitcraft_mcp as server

git_diff = getattr(server.git_diff, "fn", server.git_diff)  # FastMCP may wrap the function


# Run a short shell/Git command for a test and check its exit status.
def sh(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


# Create a temporary Git repository for an isolated automated test.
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


# TEST: nothing staged is an error. Checks that this behavior stays correct.
def test_nothing_staged_is_an_error(repo):
    with pytest.raises(ToolError, match="nothing is staged"):
        git_diff()


# TEST: unstaged changes are not shown. Checks that this behavior stays correct.
def test_unstaged_changes_are_not_shown(repo):
    (repo / "a.py").write_text("x = 2\n")  # changed but not added
    with pytest.raises(ToolError, match="nothing is staged"):
        git_diff()


# TEST: full stat names. Checks that this behavior stays correct.
def test_full_stat_names(repo):
    (repo / "a.py").write_text("x = 2\n")
    (repo / "b.py").write_text("y = 1\n")
    sh(repo, "add", "-A")
    full = git_diff("full")
    assert "-x = 1" in full and "+x = 2" in full and "+y = 1" in full
    assert "a.py" in git_diff("stat") and "|" in git_diff("stat")
    names = git_diff("names")
    assert "M\ta.py" in names and "A\tb.py" in names


# TEST: truncation cuts on a line and says so. Checks that this behavior stays correct.
def test_truncation_cuts_on_a_line_and_says_so(repo):
    (repo / "big.py").write_text("".join(f"line_{i} = {i}\n" for i in range(500)))
    sh(repo, "add", "big.py")
    out = git_diff("full", max_chars=300)
    body, note = out.rsplit("[truncated:", 1)
    assert len(body) <= 300 and body.endswith("\n")
    assert "more lines not shown" in note


# TEST: max chars bounds. Checks that this behavior stays correct.
def test_max_chars_bounds(repo):
    for bad in (0, -5, 60_001):
        with pytest.raises(ToolError, match="max_chars"):
            git_diff("full", max_chars=bad)


# TEST: not a repo. Checks that this behavior stays correct.
def test_not_a_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("COMMITCRAFT_REPO", str(tmp_path))
    with pytest.raises(ToolError, match="not a git repository"):
        git_diff()


# TEST: git log subjects and bodies. Checks that this behavior stays correct.
def test_git_log_subjects_and_bodies(repo):
    log = getattr(server.git_log, "fn", server.git_log)
    subjects = log(10, True)
    assert "init" in subjects
    assert "init" in log(2, False)
    with pytest.raises(ToolError, match="n must be between"):
        log(0)


# TEST: git log includes commit body. Checks that this behavior stays correct.
def test_git_log_includes_commit_body(repo):
    log = getattr(server.git_log, "fn", server.git_log)
    sh(repo, "commit", "--allow-empty", "-m", "feat: something", "-m", "Details here")
    assert "feat: something" in log(1, True)
    assert "Details here" not in log(1, True)
    assert "Details here" in log(1, False)


# TEST: git log unborn repo. Checks that this behavior stays correct.
def test_git_log_unborn_repo(tmp_path, monkeypatch):
    log = getattr(server.git_log, "fn", server.git_log)
    sh(tmp_path, "init", "-q")
    monkeypatch.setenv("COMMITCRAFT_REPO", str(tmp_path))
    with pytest.raises(ToolError, match="no commits"):
        log()


# TEST: validate format. Checks that this behavior stays correct.
@pytest.mark.parametrize("message,valid", [
    ("feat(cli): add batch support", True),
    ("fix!: remove old public API", True),
    ("docs: update usage\n\nExplain new usage.", True),
    ("", False),
    ("feat: Added support", False),
    ("fix: added support", False),
    ("fix: update docs.", False),
    ("misc: update docs", False),
    ("fix: " + "a" * 80, False),
    ("fix: add feature\nbody with no blank line", False),
    ("fix: add feature\n\n\nextra blank line", False),
])
def test_validate_format(message, valid):
    validate = getattr(server.validate_format, "fn", server.validate_format)
    result = validate(message)
    assert result["valid"] is valid
    assert (result["problems"] == []) is valid
