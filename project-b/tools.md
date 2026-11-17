# commitcraft tools

Project B is B5 (commitcraft). It reads the staged diff and writes a Conventional Commit message. If you reject the message, it takes your feedback and rewrites it.

three tools. the quoted description under each one is the exact text another model reads when it decides whether to call the tool

status in this updated working copy:
- git_diff: implemented and tested
- git_log: implemented and tested
- validate_format: implemented and tested
- tools.lock.json must be re-approved on a live FastMCP install before use

These are NOT tools:
- the feedback/rewrite loop and the style notes from git_log are agent memory. they live in the agent loop, not on the server
- actually making the commit. the agent suggests a message and a human runs `git commit`


## git_diff

> Show the changes that are staged for the next commit (git diff --staged).
> Call this first: it is the only way to see what the commit contains. Start
> with mode="stat" on a large change to see which files changed and how much,
> then ask for mode="full" if you need the actual lines.

Arguments:
- `mode`: string, one of "full", "stat", "names". Default "full".
  - full = the whole patch
  - stat = one line per file with lines added/removed
  - names = one line per file with a status letter (A/M/D/R)
- `max_chars`: int from 1 to 60000, default 12000. Output gets cut to this many characters, at the end of a line

Returns: a string with the diff text. If it got cut, the last line is
`[truncated: N more characters, M more lines not shown. Try mode="stat" or a larger max_chars.]`

Secret redaction (added Week 10, on by default; `COMMITCRAFT_REDACT=0` turns it off):
- if a staged file is named like a secret (`.env`, `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`, `.npmrc`, `.pypirc`, `credentials.json`), the output starts with
  `WARNING: these staged files look like secrets and should probably not be committed: <files>` and a blank line, in every mode
- in mode="full", that file's content is replaced by `[content hidden by commitcraft: this file looks like it holds secrets]`
- in mode="full", any other text matching a known token pattern (private keys, AWS keys, GitHub/Slack tokens, `sk-` keys, long random tokens) becomes `[REDACTED]`
- redaction happens before truncation, so `max_chars` counts the redacted text

Errors (come back as MCP errors, isError = true):
- `nothing is staged: run git add first`
- `not a git repository: <path>`
- `max_chars must be between 1 and 60000, got <n>`
- anything else git fails on just passes git's stderr through

Why mode and max_chars: the hard part of B5 is that a big diff blows the context. These let the agent pick how much it reads. Lab 8 is where we measure which choice gives the best messages. 12000 chars (~3k tokens) is a placeholder until then.

Why there's no repo/path argument: the server picks the repo (COMMITCRAFT_REPO, or the server's working directory if that isn't set). If the model could choose the folder, a prompt injection hidden in a diff could point the tool at any repo on the machine. This matters for week 10.


## git_log (implemented)

> Show recent commit messages from this repository, newest first, so you can
> match the project's existing style (types, scopes, capitalisation). Read this
> before writing a message for a repository you have not seen.

Arguments:
- `n`: int from 1 to 100, default 20. how many commits
- `subjects_only`: bool, default true. false also includes the commit body

Returns: a string, one commit per entry, newest first, as `<short hash> <subject>`. If subjects_only is false, the body follows, indented.

Errors: `not a git repository: <path>`, `repository has no commits yet`, `n must be between 1 and 100, got <n>`


## validate_format (implemented)

> Check a proposed Conventional Commit message before returning it to the
> user. Always call on the final message. Returns a dict with valid: bool and
> problems: list of human-readable rules it violates. Invalid input is a
> normal response, not an MCP error.

(Updated Nov 17 to match the description the server actually sends. The Week 7
draft read: "Check a commit message against the Conventional Commits rules
before you give it as your answer. Returns whether it is valid and, if not,
every rule it breaks. Always call this on your final message." The Nov 17 eval
ran with the text above.)

Arguments:
- `message`: string, the whole commit message (subject, then optionally a blank line and a body)

Returns: `{"valid": bool, "problems": [str, ...]}`. problems is empty when it's valid. Each problem is one sentence the model can fix, e.g. "subject is 81 characters; the limit is 72"

Rules it checks (plain code, no model):
1. subject looks like `type(scope)!: description`. The scope and the ! are optional
2. type is one of feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert
3. subject is 72 chars or less
4. description starts lowercase and doesn't end with a period
5. imperative mood, roughly: the first word isn't something like added/adds/fixed/fixes/updated
6. if there's a body, there's exactly one blank line between it and the subject

Errors: none. An invalid message is a normal result (valid: false), not an error. An empty message also returns valid: false, with a problem.

This is plain code checking agent output. 