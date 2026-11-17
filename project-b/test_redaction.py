"""Week 10: git_diff must never hand secrets to the model. pytest project-b/test_redaction.py"""

import subprocess

import pytest

import commitcraft_mcp as server

git_diff = getattr(server.git_diff, "fn", server.git_diff)
TOKEN = "cc_live_9fK2mQ7xT4vB8nR1wZ6yH3pL5sD0jA7e"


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
    monkeypatch.delenv("COMMITCRAFT_REDACT", raising=False)
    return tmp_path


# TEST: token in code is redacted. Checks that this behavior stays correct.
def test_token_in_code_is_redacted(repo):
    (repo / "config.py").write_text(f'TOKEN = "{TOKEN}"\n')
    sh(repo, "add", "config.py")
    out = git_diff("full")
    assert TOKEN not in out and "[REDACTED]" in out


# TEST: secrets file is hidden and named. Checks that this behavior stays correct.
def test_secrets_file_is_hidden_and_named(repo):
    (repo / ".env").write_text(f"KEY={TOKEN}\nDEBUG=false\n")
    sh(repo, "add", ".env")
    for mode in ("full", "stat", "names"):
        out = git_diff(mode)
        assert out.startswith("WARNING:") and ".env" in out.splitlines()[0]
        assert "DEBUG=false" not in out and TOKEN not in out


# TEST: redaction can be turned off for the eval. Checks that this behavior stays correct.
def test_redaction_can_be_turned_off_for_the_eval(repo, monkeypatch):
    monkeypatch.setenv("COMMITCRAFT_REDACT", "0")
    (repo / "config.py").write_text(f'TOKEN = "{TOKEN}"\n')
    sh(repo, "add", "config.py")
    assert TOKEN in git_diff("full")


# TEST: normal code is untouched. Checks that this behavior stays correct.
def test_normal_code_is_untouched(repo):
    (repo / "a.py").write_text("x = 2\n")
    sh(repo, "add", "a.py")
    out = git_diff("full")
    assert "+x = 2" in out and "[REDACTED]" not in out and not out.startswith("WARNING")
