"""
Loop tests with scripted fake models (no network). Checks the three control
paths: success with a retry, retry limit reached, and tool-error handling.
"""

import pytest

import agent
import tools


@pytest.fixture(autouse=True)
def temp_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "WORKSPACE", tmp_path.resolve())
    (tmp_path / "notes.txt").write_text("TODO a\nTODO b\nnone\n")
    return tmp_path


def scripted(*replies):
    it = iter(replies)
    return lambda messages: next(it)


def test_success_with_one_retry(temp_workspace):
    chat = scripted(
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt"}}',  # case 3
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": "TODO"}}',
        '{"tool": "write_file", "args": {"path": "report.txt", "text": "2"}}',
        '{"answer": "done"}',
    )
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "answered"
    assert s["rejections"]["missing_arg"] == 1
    assert s["steps"] == 3          # the retry did not use a step
    assert (temp_workspace / "report.txt").read_text() == "2"


def test_gives_up_after_retry_limit():
    chat = scripted(*["not json"] * (agent.MAX_RETRIES + 1))
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "gave_up_format"
    assert s["rejections"]["not_json"] == agent.MAX_RETRIES + 1


def test_repeated_tool_error_is_flagged_then_stops():
    seen = []
    def chat(messages):
        seen.append(messages[-1]["content"])
        return '{"tool": "read_file", "args": {"path": "missing.txt"}}'
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "gave_up_tool_errors"
    assert s["rejections"] == {}     # tool errors are not format rejections
    assert any("already made this exact call" in m for m in seen)


def test_model_error_is_recorded_not_raised():
    def chat(messages):
        raise ConnectionError("chatterbox down")
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "model_error"
    assert "ConnectionError" in s["answer"]


def test_empty_reply_is_retried_not_a_format_error(temp_workspace):
    # Found in Problem 3: chat() sometimes returns None. It must not count as a
    # format rejection or enter the history; the same call is simply retried.
    seen = []
    replies = iter([
        None,
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": "TODO"}}',
        "",
        '{"tool": "write_file", "args": {"path": "report.txt", "text": "2"}}',
        '{"answer": "done"}',
    ])
    def chat(messages):
        seen.append(list(messages))
        return next(replies)
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "answered"
    assert s["empty_replies"] == 2
    assert s["rejections"] == {}
    assert all(m["content"] is not None for m in seen[-1])


def test_gives_up_after_repeated_empty_replies():
    chat = scripted(*[None] * (agent.MAX_RETRIES + 1))
    s = agent.run("t", chat, verbose=False)
    assert s["outcome"] == "gave_up_empty"
    assert s["rejections"] == {}