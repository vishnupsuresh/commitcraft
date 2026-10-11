# Lab 6 Tool-Calling Format

## Schema

The agent must reply with exactly one JSON object and nothing else. To call a tool:

```
{"tool": "<name>", "args": {"<argument>": <value>, ...}}
```

To finish:

```
{"answer": "<answer in plain English>"}
```

The available tools are:

1. `read_file(path)`: returns the contents of a file.
2. `count_matching_lines(path, word)`: returns the number of lines containing `word`.
3. `write_file(path, text)`: writes text to a file.

Arguments are nested under `args`. Tool arguments must have the correct names and types for the selected tool.

## Design Decisions

### 1. How does the model say it is finished?

We chose a separate `{"answer": ...}` object. This makes the parser simple because it can first check whether the object has a `tool` field or an `answer` field. It also clearly separates an action from a final response. The tradeoff is that the format has two different object shapes.

### 2. Where do arguments go?

We chose to put arguments inside a nested `args` object. This makes the format slightly longer than putting arguments directly beside `tool`, but it gives every tool a consistent structure, which is more important to the design of the program.

### 3. What does a tool failure look like?

Tool failures are returned as ordinary text beginning with `ERROR:`. For example:

```
ERROR: no such file: notes.txt
```

Because the model used a valid tool call, but the requested operation could not be completed, the error is sent back to the model as information so it can decide what to do next.

### 4. Do you resend the tool list on every call?

The tool list will be included in the system prompt on every model call. This does cost more tokens but it is much more reliable.

## Path Safety

Path validation will be performed inside the tool functions before they access the filesystem. Every path must be relative to the correct directory. For an invalid path, the tool returns:

```
ERROR: path not allowed: <path>
```
We chose to enforce this inside the tools rather than relying only on the parser because it is the most safe to have it not rely on an agent.

## Matching Behavior

`count_matching_lines` uses a case-sensitive substring match. For example, it matches:

```
hello world
hello worlds
```

but does not match:

```
HELLO WORLD
```

The function counts a line at most once, even if the word occurs multiple times on that line.

## Handling Malformed Model Replies
We used strict rejection for text surrounding JSON. We chose this because it gives the agent a cleaner contract and makes unexpected model behavior punished.

## Parser Outcomes

`parse(reply)` returns exactly one of three kinds of results:

1. Call: calls a valid tool name with a valid argument dictionary
2. Answer: the final answer text
3. Rejection: a sentence explaining why the response was invalid

The parser rejects malformed JSON without raising an exception.

It also distinguishes invalid JSON from valid JSON that does not describe one of the agent's allowed calls. For example:

```
{"thought": "I should read the file first"}
```

is valid JSON, but it is not a valid tool call or answer, so it receives a different rejection.

## Retry Decisions

### Correction message

When the parser rejects a response, the rejection itself will be sent back to the model along with a request to produce another response in the required format.

The message will explain the specific problem rather than simply saying that the response was invalid. This gives the model information that it can use to correct its next response.

### Retries per step

The agent will allow up to 3 invalid-response retries for a step.

### Do retries count against MAX_STEPS?

For this lab, an invalid-response retry will NOT count as a tool/task step.

`MAX_STEPS` limits the number of normal agent iterations, while the retry limit separately limits repeated parser failures at one step.

TODO: state MAX_STEPS (8) and the bound: 8 steps x 4 attempts = 32 model calls at most.

## Tool Errors (Problem 2)

-- Tool error means the model used the format correctly then got bad news so didnt retry automatically. Goes back as tool result error, then the repeating calls that failed adds errors. After 3 tool errors, the run stops.

-- Gemma tries count_matching_lines, then read_file on the missing path, got an ERROR: no such file both times then asnwered the file doesnt exist. It gave up correctly
## Problem 3 Measurement

The rejection rate will be measured over ten runs before and ten runs after changing exactly one thing in the system prompt.

The one change (variant B): "Do not write any words before or after the JSON object, and do not wrap it in code fences."

| Variant | Runs | Total rejections | By case | Correct reports |
|---|---|---|---|---|
| A | 10 | 2 | not_json: 2 (both empty None replies, run 3) | 10/10 |
| B | 10 | 0 | none | 10/10 |

**Did the rate move?** From 2 to 0, but not because of the prompt change. Both variant A rejections were empty replies `None` from Chatterbox, not format mistakes, so Gemma made no real format errors in either variant. See FAILURES.md.

