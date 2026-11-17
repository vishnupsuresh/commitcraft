"""Offline checks for the Lab 8 per-file memory design."""
import subprocess
from pathlib import Path
import diff_memory


# Run a Git command in a test repository and fail if Git reports an error.
def git(path, *args):
    subprocess.run(["git", *args], cwd=path, check=True, capture_output=True)


# TEST: chunking preserves every character. Checks that this behavior stays correct.
def test_chunking_preserves_every_character():
    text = ("a" * 90 + "\n") * 20 + "tail"
    parts = diff_memory._chunks(text, 120)
    assert "".join(parts) == text
    assert all(len(part) <= 120 for part in parts)


# TEST: inventory and summary include last file. Checks that this behavior stays correct.
def test_inventory_and_summary_include_last_file(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "test")
    (tmp_path / "data.txt").write_text("\n".join(f"word{i}" for i in range(900)))
    (tmp_path / "z_cli.py").write_text("def main():\n    return '--stopwords'\n")
    git(tmp_path, "add", "-A")
    assert diff_memory.file_inventory(tmp_path) == ["data.txt", "z_cli.py"]
    calls = []
    # Send conversation messages to the Chatterbox model and return its text response.
    def chat(messages):
        assert len(messages[-1]["content"]) < 3000
        calls.append(messages[-1]["content"])
        return "adds changed lines including --stopwords" if "--stopwords" in messages[-1]["content"] else "adds data entries"
    notes = diff_memory.summarize_staged(tmp_path, chat)
    assert "data.txt" in notes and "z_cli.py" in notes
    assert "--stopwords" in notes
    assert len(calls) > 2


# TEST: reject secret content. Checks that this behavior stays correct.
def test_reject_secret_content(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / ".env").write_text("PASSWORD=do-not-read")
    git(tmp_path, "add", "-A")
    assert "do-not-read" not in repr(diff_memory.staged_chunks(tmp_path))
