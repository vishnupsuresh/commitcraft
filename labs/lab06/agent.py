"""
Lab 6 agent loop: Lab 5's loop with the JSON tool-call format swapped in.

Process per step:
  1. Send the history to the model.
  2. parse() the reply -> Call | Answer | Rejection.
  3. Rejection: send its message back as "FORMAT ERROR: ...", retry (limited).
     Call:      run the tool, send "TOOL RESULT: <tool> returned ..." back.
     Answer:    stop.

Usage:
  python agent.py                  one run against Gemma
  python agent.py --runs 10        ten runs, prints rejection counts per case
  python agent.py --runs 10 --variant B    same, with the one prompt change
  python agent.py --hide-notes     Problem 2: notes.txt is renamed during the run
  python agent.py --fake           offline run with a scripted fake model
"""

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from parser import Answer, Call, Rejection, parse
from tools import WORKSPACE, count_matching_lines, read_file, write_file

# Name -> function. parse() has already checked the name against TOOL_SPECS, so
# a KeyError here would mean the two tables disagree (a bug in this program).
TOOLS = {
    "read_file": read_file,
    "count_matching_lines": count_matching_lines,
    "write_file": write_file,
}

HERE = Path(__file__).parent

# ---------------- limits (defended in format.md) ----------------
MAX_STEPS = 8          # tool executions + final answer. Retries do NOT count here.
MAX_RETRIES = 3        # consecutive format rejections allowed within one step
MAX_TOOL_ERRORS = 3    # tool calls that returned ERROR:, across the whole run
# Worst case model calls per run = MAX_STEPS * (1 + MAX_RETRIES) = 32, so the run
# is still bounded even though retries are outside MAX_STEPS.

TASK = (
    "How many lines of notes.txt contain the word TODO? "
    "Write just that number into report.txt."
)

# ---------------- system prompt ----------------
SYSTEM_PROMPT = """You are an agent that completes tasks by calling tools.

Reply with exactly one JSON object and nothing else.
To use a tool: {"tool": "<name>", "args": {"<argument>": <value>, ...}}
When finished: {"answer": "<your answer in plain English>"}

Your tools are:
  read_file(path) -> the contents of the file
  count_matching_lines(path, word) -> how many lines contain that word (case-sensitive)
  write_file(path, text) -> writes text to the file, replacing it

All paths are relative to your workspace, e.g. "notes.txt".
After each tool call you will receive a message starting with TOOL RESULT.
If a tool result starts with ERROR, the tool ran but failed; decide what to do next.
If you receive a message starting with FORMAT ERROR, your last reply was not
understood; fix the format and send it again."""

# Problem 3: the ONE change for the "after" runs. Edit this line only, so any
# change in rejection rate can be attributed to it.
VARIANT_B_ADDITION = (
    "\nDo not write any words before or after the JSON object, "
    "and do not wrap it in code fences."
)


def system_prompt(variant):
    return SYSTEM_PROMPT + (VARIANT_B_ADDITION if variant == "B" else "")


# ---------------- model adapter ----------------
def get_chat_fn():
    """
    Return a function chat(messages) -> str that calls Gemma on Chatterbox.

    ADAPT THIS to your Lab 5 code. It assumes an llm.py (repo root or labs/)
    exposing chat(messages) where messages is the usual list of
    {"role": ..., "content": ...} dicts and the return value is the reply text.
    If your Lab 5 function has a different name or returns a dict, change the
    two marked lines below and nothing else.
    """
    for p in (HERE.parent.parent, HERE.parent):  # repo root, labs/
        sys.path.insert(0, str(p))
    try:
        from llm import chat  # <-- your Lab 5 function name
    except ImportError as e:
        sys.exit(f"Could not import chat from llm.py ({e}). Edit get_chat_fn() in agent.py.")
    return lambda messages: chat(messages)  # <-- adjust if it returns a dict


def fake_chat_fn():
    """
    Scripted model for offline testing. It deliberately sends a prose-wrapped
    call (case 1, rejected under strict) and a bad-type call (case 4, rejected)
    so the retry path runs twice.
    """
    script = iter([
        'Sure! {"tool": "read_file", "args": {"path": "notes.txt"}}',
        '{"tool": "read_file", "args": {"path": "notes.txt"}}',
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": 5}}',
        '{"tool": "count_matching_lines", "args": {"path": "notes.txt", "word": "TODO"}}',
        '{"tool": "write_file", "args": {"path": "report.txt", "text": "5"}}',
        '{"answer": "5 lines contain TODO; wrote 5 to report.txt."}',
    ])
    return lambda messages: next(script)


# ---------------- the loop ----------------
def run(task, chat, variant="A", verbose=True):
    """
    Run one task. Returns a stats dict for logging:
      outcome, steps, model_calls, rejections (Counter of kinds), tool_errors, answer
    """
    messages = [
        {"role": "system", "content": system_prompt(variant)},
        {"role": "user", "content": task},
    ]
    stats = {"outcome": None, "steps": 0, "model_calls": 0,
             "rejections": Counter(), "tool_errors": 0, "empty_replies": 0,
             "answer": None}
    failed_calls = set()  # (tool, args-json) pairs that returned ERROR

    def say(*a):
        if verbose:
            print(*a)

    while stats["steps"] < MAX_STEPS:
        retries = 0
        # ---- one step: keep asking until we get a usable reply or run out ----
        while True:
            try:
                reply = chat(messages)
            except Exception as e:
                # Network/API failure is our problem, not the model's: record it
                # and end this run so a --runs 10 batch keeps going.
                stats["outcome"] = "model_error"
                stats["answer"] = f"{type(e).__name__}: {e}"
                return stats
            stats["model_calls"] += 1

            # ---- Empty reply (found in Problem 3, see FAILURES.md) ----
            # Chatterbox sometimes returns None instead of text. That is the API
            # failing, not Gemma misusing the format, so:
            #   - it is NOT counted as a format rejection (keeps Problem 3 honest),
            #   - it is NOT added to the history (no "None" assistant turn, and
            #     no FORMAT ERROR scolding the model for something it did not do),
            #   - the same messages are simply sent again.
            # Choice: it shares the per-step retry budget, so a dead API still
            # ends the run instead of looping forever.
            # Weakness: an immediate resend may hit the same outage. Fix if it
            # recurs: sleep briefly (e.g. time.sleep(1)) before retrying.
            if reply is None or not str(reply).strip():
                stats["empty_replies"] += 1
                say("MODEL: (empty reply, resending)")
                if retries >= MAX_RETRIES:
                    stats["outcome"] = "gave_up_empty"
                    return stats
                retries += 1
                continue

            messages.append({"role": "assistant", "content": reply})
            say(f"MODEL: {reply}")
            result = parse(reply)
            if not isinstance(result, Rejection):
                break
            stats["rejections"][result.kind] += 1
            say(f"  REJECTED [{result.kind}]: {result.message}")
            if retries >= MAX_RETRIES:
                stats["outcome"] = "gave_up_format"
                return stats
            retries += 1
            # "FORMAT ERROR" prefix: tells the model this is about HOW it wrote,
            # not about the world. Tool failures use "TOOL RESULT" instead.
            messages.append({"role": "user", "content": f"FORMAT ERROR: {result.message}"})

        stats["steps"] += 1

        if isinstance(result, Answer):
            stats["outcome"] = "answered"
            stats["answer"] = result.text
            return stats

        # ---- Call: run the tool. parse() already validated name and args. ----
        output = TOOLS[result.tool](**result.args)
        # Ints (count_matching_lines) become text here, as roll_die did in Lab 5.
        text = str(output)
        say(f"  {result.tool} -> {text[:120]!r}")

        if text.startswith("ERROR:"):
            # Tool error: the format was fine, the world said no. We do NOT
            # retry for the model; we report and let it choose. Two guards:
            stats["tool_errors"] += 1
            key = (result.tool, json.dumps(result.args, sort_keys=True))
            if key in failed_calls:
                # Guard 1: repeating an exact call that already failed is a loop. Say so.
                text += (" You already made this exact call and it failed. "
                         "Do not repeat it. Try something different, or give an "
                         "answer explaining why the task cannot be done.")
            failed_calls.add(key)
            if stats["tool_errors"] > MAX_TOOL_ERRORS:
                # Guard 2: hard stop on repeated bad news.
                stats["outcome"] = "gave_up_tool_errors"
                return stats

        messages.append({"role": "user",
                         "content": f"TOOL RESULT: {result.tool} returned {text}"})

    stats["outcome"] = "max_steps"
    return stats


# ---------------- CLI and Problem 2/3 harness ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--variant", choices=["A", "B"], default="A")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--hide-notes", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    notes, hidden = WORKSPACE / "notes.txt", WORKSPACE / "notes_renamed.txt"
    if a.hide_notes:
        notes.rename(hidden)  # Problem 2: the world says no

    total = Counter()
    log = HERE / "runs.jsonl"
    try:
        for i in range(a.runs):
            (WORKSPACE / "report.txt").unlink(missing_ok=True)  # fresh check each run
            chat = fake_chat_fn() if a.fake else get_chat_fn()
            print(f"\n=== run {i + 1}/{a.runs} (variant {a.variant}) ===")
            s = run(TASK, chat, a.variant, verbose=not a.quiet)
            report = WORKSPACE / "report.txt"
            s["report"] = report.read_text().strip() if report.exists() else None
            s["correct"] = s["report"] == "5"
            total.update(s["rejections"])
            print(f"outcome={s['outcome']} report={s['report']!r} "
                  f"rejections={dict(s['rejections'])} tool_errors={s['tool_errors']} "
                  f"empty_replies={s['empty_replies']}")
            with log.open("a") as f:
                f.write(json.dumps({**s, "rejections": dict(s["rejections"]),
                                    "variant": a.variant, "fake": a.fake,
                                    "hide_notes": a.hide_notes, "time": time.time()}) + "\n")
    finally:
        if a.hide_notes:
            hidden.rename(notes)  # always restore, even on Ctrl-C

    if a.runs > 1:
        print(f"\nRejections over {a.runs} runs (variant {a.variant}): "
              f"{sum(total.values())} total, by case: {dict(total)}")


if __name__ == "__main__":
    main()