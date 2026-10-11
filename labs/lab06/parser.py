"""
parse(reply) -> Call | Answer | Rejection

Two questions, in order (the lab's framing):
  1. Is this JSON?            -> if not: Rejection(kind="not_json")
  2. Is it one of mine?       -> if not: a Rejection that says exactly what is wrong

parse() never raises on model output. A rejection is a value, because the loop
hands its .message back to the model as the next user turn. You cannot send an
exception to a model.

Case 1 policy (prose around the JSON): STRICT REJECTION. The reply must be
exactly one JSON object with nothing but whitespace around it. Words or a code
fence before/after the object are rejected as kind "prose". See format.md.

Choice: the parser still LOCATES embedded objects (instead of just calling
json.loads on the whole reply) so it can tell the model WHICH rule it broke:
"you added text around a good object" (prose) is more useful feedback than
"not JSON", and two objects (multiple) gets its own message too.
"""

import json
from dataclasses import dataclass, field

# Tool name -> argument name -> required type. This table is the parser's
# definition of "is this one of mine?". It lives here, not in tools.py, because
# validation is the parser's job: tools.py only does the work.
# Weakness: adding a tool means editing both tools.py and this table. Fix if the
# tool count grows: derive it from function signatures with inspect.signature
# and type hints.
TOOL_SPECS = {
    "read_file": {"path": str},
    "count_matching_lines": {"path": str, "word": str},
    "write_file": {"path": str, "text": str},
}


@dataclass
class Call:
    tool: str
    args: dict


@dataclass
class Answer:
    text: str


@dataclass
class Rejection:
    # kind is a short machine label so the loop can count rejections per case
    # for Problem 3. message is the sentence sent back to the model.
    kind: str
    message: str


def _find_objects(text):
    """
    Return every top-level JSON object embedded in `text`, in order, as
    (obj, start, end) tuples. The positions let parse() check whether
    anything other than whitespace surrounds a single object.

    Process: walk the string; at each "{", ask json's raw_decode to parse one
    value starting there. If it parses to a dict, record it and jump past it.
    If it fails, the "{" was prose (e.g. "a set {1, 2}"), so step forward one
    character and keep scanning.

    Choice: raw_decode instead of a regex like r"\\{.*\\}". A regex cannot match
    nested braces correctly, and a greedy one would glue two objects together
    into one invalid blob, turning case 2 into a misleading "not JSON" error.

    Weakness: worst case is O(n^2) on a long reply full of unmatched "{"
    characters, since each failed attempt rescans forward. Model replies here
    are short, so it does not matter. Fix if it ever does: cap reply length
    before parsing.
    """
    decoder = json.JSONDecoder()
    found = []
    i = 0
    while True:
        i = text.find("{", i)
        if i == -1:
            return found
        try:
            obj, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict):
            found.append((obj, i, end))
        i = end


def _type_name(t):
    return {str: "a string", int: "an integer"}.get(t, t.__name__)


def parse(reply):
    if not isinstance(reply, str):
        return Rejection("not_json", "Your reply was empty. Reply with exactly one JSON object.")

    objects = _find_objects(reply)

    # ---- Question 1: is there JSON at all? (the free sixth case) ----
    if not objects:
        return Rejection(
            "not_json",
            "Your reply contained no JSON object. Reply with exactly one JSON object, "
            'either {"tool": ..., "args": {...}} or {"answer": "..."}, and nothing else.',
        )

    # ---- Case 2: more than one object ----
    if len(objects) > 1:
        return Rejection(
            "multiple",
            f"Your reply contained {len(objects)} JSON objects. Send exactly one per reply. "
            "Make one tool call, wait for its result, then make the next.",
        )

    obj, start, end = objects[0]

    # ---- Case 1: text around the object (STRICT) ----
    # Exactly one valid object, but there are words or a ```json fence around
    # it. Rejected rather than extracted: the contract is "one object and
    # nothing else". Checked before the call itself, so the model fixes one
    # problem at a time.
    # Weakness: strict costs a retry even when the call inside was perfect.
    # The rejection count for "prose" measures that cost in Problem 3.
    if reply[:start].strip() or reply[end:].strip():
        return Rejection(
            "prose",
            "Your reply had text outside the JSON object. Reply with only the JSON "
            "object: no words before or after it, and no code fences.",
        )

    # ---- Question 2: is it one of mine? ----
    has_tool, has_answer = "tool" in obj, "answer" in obj

    if has_tool and has_answer:
        # Ambiguous: did it mean to act or to finish? Refuse to guess.
        return Rejection(
            "not_a_call",
            'Your object had both "tool" and "answer". Use one: call a tool, or give the answer.',
        )

    if has_answer:
        if not isinstance(obj["answer"], str):
            return Rejection("wrong_type", 'The value of "answer" must be a string.')
        return Answer(obj["answer"])

    if not has_tool:
        # ---- Case 5: valid JSON, not a tool call ----
        # Different from not_json: we know the JSON parsed, and we can say which
        # keys arrived. That extra knowledge goes into the message.
        keys = ", ".join(f'"{k}"' for k in obj) or "none"
        return Rejection(
            "not_a_call",
            f"Your reply was valid JSON but not a tool call or an answer (keys: {keys}). "
            'It needs a "tool" key with an "args" object, or an "answer" key. '
            "Do not send thoughts as JSON; just make the call.",
        )

    name = obj["tool"]
    if name not in TOOL_SPECS:
        return Rejection(
            "unknown_tool",
            f'There is no tool named {json.dumps(name)}. Available tools: {", ".join(TOOL_SPECS)}.',
        )

    args = obj.get("args")
    if not isinstance(args, dict):
        # Catches both a missing "args" and the flat format ("path" beside "tool").
        return Rejection(
            "missing_arg",
            f'"{name}" needs its arguments inside an "args" object, e.g. '
            f'{{"tool": "{name}", "args": {{...}}}}.',
        )

    spec = TOOL_SPECS[name]

    # ---- Case 3: required argument missing ----
    missing = [a for a in spec if a not in args]
    if missing:
        return Rejection(
            "missing_arg",
            f'"{name}" is missing required argument(s): {", ".join(missing)}. '
            f'It takes: {", ".join(spec)}.',
        )

    # Extra arguments: rejected rather than ignored. Choice: an unexpected key
    # usually means the model misunderstood the tool, and silently dropping it
    # hides that. Counted under missing_arg ("wrong argument set").
    extra = [a for a in args if a not in spec]
    if extra:
        return Rejection(
            "missing_arg",
            f'"{name}" does not take argument(s): {", ".join(extra)}. It takes: {", ".join(spec)}.',
        )

    # ---- Case 4: wrong type ----
    # Strict: 5 is not coerced to "5". Coercion would make this case pass, but
    # then the parser decides what the model "meant", which is the tolerant
    # trap the lab warns about.
    for a, t in spec.items():
        if not isinstance(args[a], t):
            return Rejection(
                "wrong_type",
                f'Argument "{a}" of "{name}" must be {_type_name(t)}, '
                f"got {json.dumps(args[a])}.",
            )

    return Call(name, args)
