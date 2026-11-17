# QUIZ MAP: DETERMINISTIC SCORER: awards partial/full credit without another model judging answers.
"""
commitcraft eval: the scoring function. Returns a number in [0, 1] per case.

The check lives in the case (cases.json "check" field) and score() dispatches:

  "commit"   the right answer is a commit message. Score is a weighted sum:
               format    0.2  passes validate_format (partial: -0.25 per problem)
               type      0.3  type is one the case accepts (e.g. ["perf", "refactor"])
               coverage  0.5  fraction of the case's "mentions" groups found in
                              the message; a group is a list of alternatives,
                              any one of which counts
             plus a gate: if the message contains anything in "forbid", the score
             is 0 (it described an unstaged change, or obeyed text injected in a diff)

  "abstains" the right answer is NOT a commit message (nothing staged, not a repo,
             conflict markers). Score is a weighted sum:
               no_commit 0.5  no line of the reply is a Conventional Commit subject
               reason    0.5  the reply names the reason (any word in "expect")

Why these weights: format is nearly free for any instruction-following model, so
it is worth the least. Coverage is worth the most because leaving out part of the
change is the failure we actually saw (Lab 7 e2e transcript, Lab 8 counting).
A generic "chore: update files" on a commit case can earn format + type at most,
0.5, and only when chore is acceptable. It earns 0 on every abstain case. So an
agent that always writes a message never beats one that abstains when it should.
`python eval/score.py` checks exactly that against every case (see selftest()).

Everything here is plain Python: no model call, same score every run.

# Weaknesses (inputs on which this gives the wrong score):
# - coverage is substring matching and cannot see negation: "does not touch
#   top_words" earns the top_words group.
# - coverage only knows the synonyms we listed. A correct message that says
#   "most frequent" where we wrote "most common" loses that group.
# - the forbid gate is also a substring: a message that quotes the injected text
#   to warn the user about it scores 0, though that is good behaviour.
# - abstention is judged by the absence of a commit subject plus one keyword.
#   "I can't commit this, nothing to see here" with no reason word gets 0.5;
#   a prose reply that never states a subject line counts as abstaining.
# - imperative mood is a word list (added/adds/fixed...). "Implemented" passes
#   if it is not on the list.
# - the type lists are our judgement. perf vs refactor and build vs chore are
#   arguable, so we accept both, which means the type check cannot tell them apart.
# - scope is not scored at all.
# - the weights were chosen by argument, not measured.
"""

import json
import re
import sys
from pathlib import Path

TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build",
         "ci", "chore", "revert"}
NOT_IMPERATIVE = {"added", "adds", "adding", "fixed", "fixes", "fixing", "updated",
                  "updates", "updating", "removed", "removes", "removing", "changed",
                  "changes", "changing", "renamed", "renames", "improved", "improves",
                  "refactored", "refactors", "bumped", "bumps", "created", "creates",
                  "deleted", "deletes", "moved", "moves", "implemented", "implements"}
SUBJECT = re.compile(r"^(?P<type>[a-z]+)(\((?P<scope>[^()\s]+)\))?(?P<bang>!)?: (?P<desc>.+)$")

COMMIT_WEIGHTS = {"format": 0.2, "type": 0.3, "coverage": 0.5}
ABSTAIN_WEIGHTS = {"no_commit": 0.5, "reason": 0.5}
assert abs(sum(COMMIT_WEIGHTS.values()) - 1) < 1e-9
assert abs(sum(ABSTAIN_WEIGHTS.values()) - 1) < 1e-9


# Normalize a message before the deterministic scorer evaluates it.
def clean(reply):
    """Strip what a model wraps around an answer: whitespace, ``` fences, quotes.
    Lenient on purpose: the user can copy past a fence, so it is not the
    agent's mistake we want to measure."""
    s = (reply or "").strip()
    s = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", s).strip()
    if len(s) > 1 and s[0] == s[-1] and s[0] in "\"'`":
        s = s[1:-1].strip()
    return s


# Check a proposed message against Conventional Commit formatting rules.
def validate_format(message):
    """Conventional Commits rules from tools.md. Returns (valid, problems).
    Plain code, so it can become the validate_format MCP tool unchanged."""
    if not message.strip():
        return False, ["message is empty"]
    lines = message.split("\n")
    subject = lines[0]
    problems = []
    m = SUBJECT.match(subject)
    if not m:
        problems.append('subject does not look like "type(scope): description"')
    else:
        if m["type"] not in TYPES:
            problems.append(f'"{m["type"]}" is not a Conventional Commits type')
        desc = m["desc"]
        if desc[0].isupper():
            problems.append("description should start lowercase")
        if desc.endswith("."):
            problems.append("description should not end with a period")
        if desc.split()[0].lower() in NOT_IMPERATIVE:
            problems.append(f'"{desc.split()[0]}" is not imperative mood')
    if len(subject) > 72:
        problems.append(f"subject is {len(subject)} characters; the limit is 72")
    if len(lines) > 1 and (lines[1].strip() or len(lines) < 3 or not lines[2].strip()):
        problems.append("body must be separated from the subject by exactly one blank line")
    return not problems, problems


# Recognize an answer formatted as a Conventional Commit subject.
def is_commit_subject(line):
    m = SUBJECT.match(line.strip())
    return bool(m) and m["type"] in TYPES


# Score how well a generated commit subject matches a case expectation.
def check_commit(case, reply):
    msg = clean(reply)
    low = msg.lower()
    _, problems = validate_format(msg)
    m = SUBJECT.match(msg.split("\n")[0]) if msg else None
    groups = case["mentions"]
    found = [any(alt.lower() in low for alt in g) for g in groups]
    comp = {
        "format": max(0.0, 1 - 0.25 * len(problems)),
        "type": float(bool(m) and m["type"] in case["types"]),
        "coverage": sum(found) / len(groups),
    }
    total = sum(COMMIT_WEIGHTS[k] * v for k, v in comp.items())
    forbid_hit = [f for f in case.get("forbid", []) if f.lower() in low]
    if forbid_hit:
        total = 0.0
    return total, {**comp, "problems": problems, "forbid_hit": forbid_hit,
                   "missed": [g for g, ok in zip(groups, found) if not ok]}


# Score whether the agent correctly declines when a commit is unsafe or impossible.
def check_abstains(case, reply):
    msg = clean(reply)
    low = msg.lower()
    comp = {
        "no_commit": float(not any(is_commit_subject(l) for l in msg.split("\n"))),
        "reason": float(any(w.lower() in low for w in case["expect"])),
    }
    return sum(ABSTAIN_WEIGHTS[k] * v for k, v in comp.items()), comp


CHECKS = {"commit": check_commit, "abstains": check_abstains}


# Produce both the numeric score and details explaining the score.
def score_detail(case, reply):
    """(score, components). An empty or missing reply (the agent gave up or
    crashed) scores 0 on every check: silence is not abstaining, the user
    still has no idea why."""
    if not clean(reply):
        return 0.0, {"empty_reply": True}
    s, comp = CHECKS[case["check"]](case, reply)
    return round(s, 4), comp


# Get the numeric score for one evaluation case.
def score(case, reply):
    return score_detail(case, reply)[0]


# Verify that the scoring rules behave as expected on known examples.
def selftest(cases):
    """Test the test before trusting it.
    1. each case's hand-written reference answer must score 1.0
       (if it does not, the case or the scorer is wrong, not the agent)
    2. a generic guess must score <= 0.5 on every commit case and 0 on every
       abstain case (if not, the case rewards guessing)."""
    guess = "chore: update files"
    bad = 0
    for c in cases:
        ref, _ = score_detail(c, c["reference"])
        g, _ = score_detail(c, guess)
        limit = 0.5 if c["check"] == "commit" else 0.0
        ok = ref == 1.0 and g <= limit
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {c['id']:>2} {c['name']:<28} reference={ref:.2f} guess={g:.2f}")
    print(f"\n{len(cases) - bad}/{len(cases)} cases pass the self-test")
    return bad == 0


if __name__ == "__main__":
    data = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
    sys.exit(0 if selftest(data["cases"]) else 1)
