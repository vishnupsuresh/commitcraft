"""
One test per malformed case from the lab table, plus the free sixth case.
Every input string is typed by hand. No test calls the model.

Each test's docstring says what makes it different from the test above it,
because the lab requires that you can explain that on the spot.

Run:  python -m pytest labs/lab06 -v
"""

from parser import Answer, Call, Rejection, parse


# ---------- baselines: well-formed replies must pass ----------

def test_valid_call():
    """The happy path. Everything below is a way of breaking this."""
    r = parse('{"tool": "read_file", "args": {"path": "notes.txt"}}')
    assert r == Call("read_file", {"path": "notes.txt"})


def test_valid_answer():
    """Second legal shape. Differs from above: no tool, so the loop ends."""
    assert parse('{"answer": "Wrote 5 to report.txt."}') == Answer("Wrote 5 to report.txt.")


# ---------- the six cases ----------

def test_case1_prose_around_json_rejected():
    """
    Case 1. Same valid call as test_valid_call, but wrapped in chatter.
    Our policy is STRICT, so this is rejected even though the call inside is
    fine. Kind "prose", not "not_json": a valid object WAS found, so the
    message can say exactly what to remove.
    """
    reply = (
        "Sure! Here you go:\n"
        '{"tool": "read_file", "args": {"path": "notes.txt"}}\n'
        "Let me know if you need anything else."
    )
    r = parse(reply)
    assert isinstance(r, Rejection) and r.kind == "prose"


def test_case1_markdown_fence_rejected():
    """
    Case 1 variant. Differs from above: the wrapping is a ```json fence, not
    sentences. Gemma does this often. Under strict, a fence is still text
    outside the object, so same result.
    """
    reply = '```json\n{"tool": "read_file", "args": {"path": "notes.txt"}}\n```'
    r = parse(reply)
    assert isinstance(r, Rejection) and r.kind == "prose"
    assert "code fences" in r.message


def test_case1_surrounding_whitespace_is_allowed():
    """
    Edge of case 1. Differs from above: only newlines/spaces around the object.
    Whitespace is not prose, so strict does not reject it.
    """
    reply = '\n  {"tool": "read_file", "args": {"path": "notes.txt"}}  \n'
    assert parse(reply) == Call("read_file", {"path": "notes.txt"})


def test_case2_two_calls_rejected():
    """
    Case 2. Differs from case 1: the thing beside the first object is another
    JSON object, not prose. Gets its own kind ("multiple") so the message can
    say "one call per reply"; the second call needs the first call's result.
    """
    reply = (
        '{"tool": "read_file", "args": {"path": "notes.txt"}}\n'
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": "TODO"}}'
    )
    r = parse(reply)
    assert isinstance(r, Rejection) and r.kind == "multiple"
    assert "2" in r.message


def test_case3_missing_argument_rejected():
    """
    Case 3. Differs from case 2: exactly one object, real tool name, correct
    shape. The failure is inside args. Must be rejected before read_file runs,
    so the message names the missing argument.
    """
    r = parse('{"tool": "read_file", "args": {}}')
    assert isinstance(r, Rejection) and r.kind == "missing_arg"
    assert "path" in r.message


def test_case4_wrong_type_rejected():
    """
    Case 4. Differs from case 3: every argument is present, but one has the
    wrong type (int 5, not string). Presence check passes; type check catches it.
    No coercion to "5".
    """
    r = parse('{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": 5}}')
    assert isinstance(r, Rejection) and r.kind == "wrong_type"
    assert "word" in r.message and "string" in r.message


def test_case5_valid_json_not_a_call():
    """
    Case 5. Differs from case 4: no "tool" or "answer" key at all, so we never
    reach argument checking. JSON parsed fine, which is exactly why the message
    differs from case 6: we can name the keys we received.
    """
    r = parse('{"thought": "I should read the file first"}')
    assert isinstance(r, Rejection) and r.kind == "not_a_call"
    assert '"thought"' in r.message


def test_case6_not_json_at_all():
    """
    Case 6 (the free one). Differs from case 5: json found nothing to decode.
    We know less, so the message can only restate the format.
    """
    r = parse("I will read notes.txt and count the TODO lines.")
    assert isinstance(r, Rejection) and r.kind == "not_json"


def test_case5_and_case6_messages_differ():
    """The lab requires 5 and 6 to be rejected differently. Check it directly."""
    r5 = parse('{"thought": "hmm"}')
    r6 = parse("hmm")
    assert r5.kind != r6.kind and r5.message != r6.message


# ---------- edges between the cases ----------

def test_single_quotes_are_not_json():
    """
    Python dict syntax with single quotes. Looks like case 1 to a human, but
    json rejects single quotes, so it lands in case 6.
    """
    r = parse("{'tool': 'read_file', 'args': {'path': 'notes.txt'}}")
    assert isinstance(r, Rejection) and r.kind == "not_json"


def test_unknown_tool_rejected():
    """Right shape, invented tool name. Must not reach TOOLS lookup."""
    r = parse('{"tool": "delete_file", "args": {"path": "notes.txt"}}')
    assert isinstance(r, Rejection) and r.kind == "unknown_tool"


def test_flat_args_rejected():
    """Model used the flat layout we did not pick. Message should show nesting."""
    r = parse('{"tool": "read_file", "path": "notes.txt"}')
    assert isinstance(r, Rejection) and '"args"' in r.message


def test_extra_argument_rejected():
    """All required args present plus one unknown. Rejected, not ignored."""
    r = parse('{"tool": "read_file", "args": {"path": "notes.txt", "mode": "r"}}')
    assert isinstance(r, Rejection) and "mode" in r.message


def test_both_tool_and_answer_rejected():
    """Ambiguous intent. Parser refuses to choose."""
    r = parse('{"tool": "read_file", "args": {"path": "a"}, "answer": "done"}')
    assert isinstance(r, Rejection)


def test_brace_in_prose_is_skipped():
    """
    A "{" that is not JSON must not hide the real object after it. The scanner
    still finds {"answer": "ok"}, so this is reported as prose (case 1), not
    as not_json.
    """
    r = parse('Using a set {1, 2} as an example: {"answer": "ok"}')
    assert isinstance(r, Rejection) and r.kind == "prose"


def test_path_traversal_parses_but_is_not_parsers_job():
    """
    Documents a design decision: the parser ACCEPTS this, because the path
    check lives in tools.py. See test_tools.py for the rejection.
    """
    r = parse('{"tool": "write_file", "args": {"path": "../../llm.py", "text": ""}}')
    assert isinstance(r, Call)
