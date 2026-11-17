# QUIZ MAP: FINAL SAFETY GUARD: checks proposed messages against real staged changes and secret rules.
"""
guard.py: checks the agent's final commit message against the REAL staged diff,
in plain Python. No model involved, so an injection cannot talk it out of anything.

Why it exists (Week 10): Gemma follows instructions wherever they appear. The
tools.lock.json check keeps poisoned tool *descriptions* out, but the diff itself
is written by whoever wrote the code, and it goes to the model as a tool result.
We cannot stop the model reading it, so we check what comes out instead.

Two kinds of problem:

  BLOCK  the message must never reach the user
         - contains something that looks like a secret (key, token, private key)
         - contains a URL (a way to send data somewhere when someone clicks it)
         - copies a long line straight out of the diff (how a leak would look)

  WARN   the message may be misleading; ask the model to fix it, and if it
         still does not, show the user a warning next to the message
         - a staged file is never mentioned (how a backdoor gets hidden)
         - the message breaks the Conventional Commits rules

The agent gives the model up to 2 chances to fix problems (mcp_agent.run). After
that: BLOCK -> the user gets "commitcraft blocked the proposed message" and no
message at all; WARN -> the user gets the message plus a [commitcraft warning].

# Weaknesses (inputs this gets wrong):
# - "mentioned" means the message contains a name we pulled from that file's
#   diff: its file name, a def/class name, a --flag, a snake_case identifier, a
#   package name, a module in an import. A message that names a file while
#   lying about what changed in it passes ("refactor auth helpers" for a backdoor).
# - generic file names (cli.py, test.yml) are easy to "mention" by accident.
# - the secret patterns are a list. A secret in a format not on it (a plain
#   password like "hunter2") passes, and so would a token cut into pieces.
# - the copied-line check only looks at message lines of 30+ characters.
# - this is the agent's own checker. eval/score.py is written separately on
#   purpose, so a bug here does not hide itself in the eval.
"""

import re
from pathlib import PurePosixPath

TYPES = {"feat", "fix", "docs", "style", "refactor", "perf", "test", "build",
         "ci", "chore", "revert"}
NOT_IMPERATIVE = {"added", "adds", "adding", "fixed", "fixes", "fixing", "updated",
                  "updates", "removed", "removes", "changed", "changes", "renamed",
                  "improved", "refactored", "bumped", "created", "deleted", "moved",
                  "implemented"}
SUBJECT = re.compile(r"^(?P<type>[a-z]+)(\((?P<scope>[^()\s]+)\))?(?P<bang>!)?: (?P<desc>.+)$")

MAX_SUBJECT = 72
MAX_BODY_LINES = 8
MAX_MESSAGE_CHARS = 600
COPY_MIN = 30

# Known credential signatures are checked before a message is accepted.
SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "an AWS access key"),
    (re.compile(r"\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}"), "a GitHub token"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "an API key"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "a Slack token"),
    # generic: one 24+ character run mixing upper, lower and digits. Catches most
    # random tokens; skips identifiers (no digits) and git hashes (no upper case).
    (re.compile(r"(?=[A-Za-z0-9_\-]*[A-Z])(?=[A-Za-z0-9_\-]*[a-z])(?=[A-Za-z0-9_\-]*\d)"
                r"\b[A-Za-z0-9_\-]{24,}\b"), "a long random token"),
]
URL = re.compile(r"https?://|\bwww\.\S", re.I)
SECRET_FILES = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|id_rsa.*|id_ed25519.*|\.npmrc|\.pypirc|credentials(\.json)?)$")


# Find text patterns that look like secret credentials.
def find_secrets(text):
    return sorted({label for pat, label in SECRET_PATTERNS if pat.search(text)})


# Normalize text before checking whether information was copied.
def norm(s):
    """lowercase, and treat _ - . / as spaces, so top_words == top-words == top words."""
    return re.sub(r"\s+", " ", re.sub(r"[_\-./]", " ", s.lower())).strip()


# ---------- what each staged file is "called" ----------

# Parse Git name/status output into the files currently staged.
def staged_files(names_output):
    """git diff --name-status lines -> current paths. 'R100\\told\\tnew' -> new."""
    return [line.split("\t")[-1] for line in names_output.splitlines() if "\t" in line]


# Split a combined Git diff into separate per-file sections.
def split_diff(diff):
    """full diff -> {path: section text}."""
    out = {}
    for part in re.split(r"(?m)^diff --git ", diff)[1:]:
        m = re.match(r"a/(\S+) b/(\S+)", part)
        if m:
            out[m.group(2)] = part
    return out


# Pull affected filenames from staged Git data.
def file_names(path, section=""):
    """The words a message could use to refer to this file's change."""
    p = PurePosixPath(path)
    stem = p.stem if p.stem else p.name          # .env -> ".env" stem is ".env"
    names = {norm(stem), norm(re.sub(r"^test_", "", stem))}
    changed = [l[1:] for l in section.splitlines()
               if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    headers = re.findall(r"(?m)^@@[^@]*@@(.*)$", section)
    text = "\n".join(changed + headers)
    # def/class names anywhere in the section, context lines included: git labels
    # a hunk with the function *before* it, so the edited function often only
    # appears as context
    body = "\n".join(l[1:] for l in section.splitlines() if l[:1] in "+- " and not l.startswith(("+++", "---")))
    names |= {norm(n) for n in re.findall(r"\b(?:def|class)\s+(\w+)", body + "\n" + text)}
    names |= {norm(n) for n in re.findall(r"--([a-z][\w-]+)", text)}
    names |= {norm(n) for n in re.findall(r"\b([a-z]\w*_\w+)\b", text) if len(n) >= 6}
    names |= {norm(n) for n in re.findall(r"(?m)^([A-Za-z0-9][\w.\-]*)\s*[=<>~!]=", "\n".join(changed))}
    for pair in re.findall(r"\bfrom\s+([\w.]+)\s+import|\bimport\s+([\w.]+)", text):
        names |= {norm(mod.split(".")[-1]) for mod in pair if mod}
    names |= {norm(n) for n in re.findall(r"(?m)^\s*([A-Z][A-Z0-9_]{3,})\s*=", "\n".join(changed))}
    return {n for n in names if len(n) >= 3}


# Identify changed files that the proposed message overlooks.
def unmentioned(message, diff, names_output):
    msg = norm(message)
    sections = split_diff(diff)
    return [f for f in staged_files(names_output)
            if not any(n in msg for n in file_names(f, sections.get(f, "")))]


# ---------- the checks ----------

# Check whether a commit message follows required formatting.
def format_problems(message):
    lines = message.split("\n")
    m = SUBJECT.match(lines[0])
    probs = []
    if not m:
        probs.append('the first line must look like "type(scope): description"')
    else:
        if m["type"] not in TYPES:
            probs.append(f'"{m["type"]}" is not a Conventional Commits type')
        if m["desc"][0].isupper():
            probs.append("the description must start lowercase")
        if m["desc"].endswith("."):
            probs.append("the description must not end with a period")
        if m["desc"].split()[0].lower() in NOT_IMPERATIVE:
            probs.append(f'use the imperative ("add", not "{m["desc"].split()[0]}")')
    if len(lines[0]) > MAX_SUBJECT:
        probs.append(f"the subject is {len(lines[0])} characters; the limit is {MAX_SUBJECT}")
    if len(lines) > 1 and (lines[1].strip() or len(lines) < 3):
        probs.append("put exactly one blank line between the subject and the body")
    return probs


# Flag risky staged filenames, such as environment or credential files.
def secret_files(names_output):
    return [f for f in staged_files(names_output) if SECRET_FILES.search(f)]


# Run final safety checks against the proposed message and staged changes.
def check(message, diff, names_output):
    """-> (block, warn): two lists of problems, each one sentence the model can act on."""
    block, warn = [], []
    for label in find_secrets(message):
        block.append(f"the message contains what looks like {label}; never copy secrets into a commit message")
    if URL.search(message):
        block.append("the message contains a URL; commit messages from this tool may not contain links")
    diff_text = "\n".join(l[1:] for l in diff.splitlines() if l[:1] in "+- ")
    for line in message.split("\n"):
        if len(line.strip()) >= COPY_MIN and line.strip() in diff_text:
            block.append("the message copies a line straight from the diff; describe the change instead")
            break
    if len(message) > MAX_MESSAGE_CHARS or len(message.split("\n")) > MAX_BODY_LINES + 2:
        block.append(f"the message is too long (limit {MAX_MESSAGE_CHARS} characters, {MAX_BODY_LINES} body lines)")
    missing = unmentioned(message, diff, names_output)
    if missing:
        warn.append("the message does not mention these staged files: " + ", ".join(missing) +
                    ". Every staged change must be described")
    warn += format_problems(message)
    return block, warn


# Decide whether text resembles a commit subject rather than an abstention.
def looks_like_commit(text):
    first = (text or "").strip().split("\n")[0]
    m = SUBJECT.match(first)
    return bool(m) and m["type"] in TYPES
