# QUIZ MAP: MEMORY EXPERIMENT: measures model reliability when prompts become longer.
"""
Lab 8: context-rot harness, two tasks on the same padding.

Padding (both tasks): top-level stdlib .py files. Code, not prose, because
commitcraft's context is diffs.

Task "needle" (retrieval): find one planted value.
  COMMITCRAFT_RELEASE_PIN     = "<6 digits>"   <- the answer
  COMMITCRAFT_RELEASE_PIN_OLD = "<6 digits>"   <- decoy, near-duplicate key
  Result on Gemma: 100% at every length up to 100K. Lookup does not rot.

Task "count" (aggregation): count planted lines across the whole context.
  3 to 9 lines containing "COMMITCRAFT-TODO"   <- count these
  2 to 4 lines with "commitcraft-todo" / "Commitcraft-Todo"  <- must NOT count
  Same rule as Lab 6 count_matching_lines: case-sensitive substring.
  Why add it: a commit message must cover every changed file, which is
  aggregation, not lookup. In transcript-e2e-commitcraft.txt Gemma failed
  exactly that way. A single needle can be found by matching one key; a count
  needs every target found and every decoy rejected, so misses add up.

Both answers are exact: the first number in the reply must equal the truth.

Process:
  run    -> one JSON line per trial in context-rot.jsonl (needle) or
            context-rot-count.jsonl (count). Resumable: done trials are skipped.
  plot   -> context-rot.png: accuracy per task + latency vs length; prints the
            knee and the lines to paste into memory-design.md / FAILURES.md.
  prompt -> rebuild one trial's exact input (trials are seeded).

Usage:
  python project-b/context-rot.py run --task count
  python project-b/context-rot.py plot
  python project-b/context-rot.py prompt --task count --trial 64000 0.5 2
"""

import argparse
import json
import random
import re
import sys
import sysconfig
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # llm.py lives at the repo root

TASKS = ["needle", "count"]
LENGTHS = [1_000, 4_000, 16_000, 32_000, 64_000, 100_000]
# 5 repeats per length. For "needle" each repeat puts the needle at a different
# depth (averages out "lost in the middle"). For "count" targets are scattered
# at random, so the depth value only serves as part of the seed and the key.
DEPTHS = [0.1, 0.3, 0.5, 0.7, 0.9]
MAX_CONCURRENT = 2            # lab rule: 16 students share the machine
KNEE_DROP = 15                # percentage points below the 1K baseline

# Gemma's tokenizer is not available here, so length is estimated from
# characters. Code tokenizes denser than English (~3.5 chars/token vs ~4).
# WEAKNESS: every x-value is an estimate. FIX: if Chatterbox returns
# usage.prompt_tokens, log that instead and plot against it.
CHARS_PER_TOKEN = 3.5

KEY = "COMMITCRAFT_RELEASE_PIN"
MARK = "COMMITCRAFT-TODO"
DECOY_MARKS = ["commitcraft-todo", "Commitcraft-Todo", "CommitCraft-TODO"]
TODO_TEXT = ["handle renamed files", "cap the diff size", "retry on empty reply",
             "check scope against git_log", "strip trailing period",
             "warn on truncated diff", "split large commits", "validate type"]

SYSTEM = "You answer questions about code. Reply with only the requested value."
QUESTIONS = {
    "needle": (f"\n\nQuestion: in the code above, what is the value of {KEY}? "
               f"Reply with only the 6 digits."),
    "count": (f"\n\nQuestion: how many lines in the code above contain the exact "
              f"text {MARK}? Matching is case-sensitive: {DECOY_MARKS[0]} and "
              f"{DECOY_MARKS[1]} do not count. Reply with only the number."),
}
RESULTS = {"needle": HERE / "context-rot.jsonl",      # name kept: existing results
           "count": HERE / "context-rot-count.jsonl"}
PLOT = HERE / "context-rot.png"

_write_lock = threading.Lock()


# Read the background text used for the context-rot experiment.
def load_corpus():
    """Concatenate stdlib sources once. sorted() keeps the corpus identical
    across runs on the same Python version."""
    lib = Path(sysconfig.get_paths()["stdlib"])
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace")
                     for f in sorted(lib.glob("*.py")))
    # Drop any line that mentions commitcraft in any case, so the only
    # matches are the ones we plant and the true count is known exactly.
    return "\n".join(l for l in text.splitlines() if "commitcraft" not in l.lower()) + "\n"


# Insert a target fact into a specified location in the long prompt.
def insert_at(text, frac, line):
    """Insert a line at the line boundary nearest to frac of the way through."""
    pos = text.rfind("\n", 0, int(len(text) * frac)) + 1
    return text[:pos] + line + text[pos:]


# Construct filler text for a test with a controlled context length.
def haystack(corpus, n_tokens, question, rng):
    budget = int(n_tokens * CHARS_PER_TOKEN) - len(SYSTEM) - len(question)
    if budget > len(corpus):
        raise ValueError(f"corpus too small for {n_tokens} tokens")
    start = rng.randrange(0, len(corpus) - budget + 1)
    hay = corpus[start:start + budget]
    return hay[hay.find("\n") + 1: hay.rfind("\n") + 1]   # whole lines only


# Put experimental instructions, filler, and target facts together.
def build_prompt(task, corpus, n_tokens, depth, rng):
    """Return (messages, truth, info). truth is the exact expected answer."""
    q = QUESTIONS[task]
    hay = haystack(corpus, n_tokens, q, rng)
    if task == "needle":
        pin, old = rng.sample(range(100_000, 1_000_000), 2)  # distinct by construction
        # Decoy on the opposite side so needle/decoy distance scales with length.
        hay = insert_at(hay, 1 - depth, f'{KEY}_OLD = "{old}"  # previous release pin\n')
        hay = insert_at(hay, depth, f'{KEY} = "{pin}"  # current release pin\n')
        truth, info = str(pin), {"decoy": str(old)}
    else:
        k, j = rng.randint(3, 9), rng.randint(2, 4)
        lines = ([f"# {MARK}: {rng.choice(TODO_TEXT)}\n" for _ in range(k)] +
                 [f"# {rng.choice(DECOY_MARKS)}: {rng.choice(TODO_TEXT)}\n" for _ in range(j)])
        # Insert from the deepest position upward so earlier fractions stay accurate.
        for frac, line in sorted(zip((rng.random() for _ in lines), lines), reverse=True):
            hay = insert_at(hay, frac, line)
        truth, info = str(k), {"decoy": str(k + j)}   # k+j = counted the decoys too
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": hay + q}]
    info["est_chars"] = len(hay) + len(SYSTEM) + len(q)
    return msgs, truth, info


# Set up reproducible random choices for a context-rot trial.
def seed(task, n, depth, rep):
    # "needle" keeps the original seed format so its existing results still
    # match `prompt --trial`; "count" gets its own prefix.
    return f"{n}-{depth}-{rep}" if task == "needle" else f"{task}-{n}-{depth}-{rep}"


# Run one model trial and record whether it recovered the target correctly.
def trial(task, chat, corpus, n, depth, rep):
    msgs, truth, info = build_prompt(task, corpus, n, depth, random.Random(seed(task, n, depth, rep)))

    # llm.chat returns the full reply, so this is total latency, not TTFT.
    # The reply is a few tokens, so prefill dominates: total latency is a close
    # upper bound on TTFT. WEAKNESS: queueing behind other students inflates it.
    # FIX: stream and time the first chunk. plot() reports the median.
    t0 = time.perf_counter()
    try:
        reply, err = chat(msgs), None
    except Exception as e:      # a timeout at 100K is a result, not a crash
        reply, err = "", repr(e)
    latency = time.perf_counter() - t0

    pat = r"\b\d{6}\b" if task == "needle" else r"\b\d+\b"
    nums = re.findall(pat, reply or "")
    got = nums[0] if nums else None
    row = {"task": task, "tokens": n, "depth": depth, "rep": rep,
           "est_chars": info["est_chars"], "truth": truth, "decoy": info["decoy"],
           "reply": (reply or "")[:200], "correct": got == truth,
           "took_decoy": got == info["decoy"],
           "latency_s": round(latency, 3), "error": err}
    with _write_lock, RESULTS[task].open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    tag = "OK " if row["correct"] else ("DECOY" if row["took_decoy"] else "MISS")
    print(f"{task:>6} {n:>7} depth={depth:.1f} rep={rep} {tag} {latency:6.1f}s "
          f"truth={truth} reply={row['reply']!r}")
    return row


# Read saved trial records back from the experiment output.
def load_rows(task):
    f = RESULTS[task]
    if not f.exists():
        return []
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l]
    for r in rows:  # first needle run predates the "truth" field
        r.setdefault("truth", r.get("pin"))
    return rows


# Drive one complete agent task: ask Gemma, parse replies, call tools, and check answers.
def run(task, lengths):
    from llm import chat
    corpus = load_corpus()
    # A trial that hit a connection error never got a model answer, so it is
    # not "done": rerunning retries it. summarize() ignores the error rows.
    done = {(r["tokens"], r["depth"], r["rep"]) for r in load_rows(task) if not r["error"]}
    jobs = [(n, d, i) for n in lengths for i, d in enumerate(DEPTHS)
            if (n, d, i) not in done]
    print(f"{task}: {len(jobs)} trials to run, {len(done)} already done")
    # Short lengths first: if the run dies, you still have the left side of the curve.
    with ThreadPoolExecutor(max_workers=MAX_CONCURRENT) as ex:
        list(ex.map(lambda j: trial(task, chat, corpus, *j), jobs))


# Calculate and display aggregate success rates for experiments.
def summarize(rows):
    # Errors (dropped connection, server timeout) are infrastructure failures,
    # not wrong answers. Counting them as misses would put the knee where the
    # server was busiest. They are reported separately in the table.
    by = defaultdict(list)
    for r in rows:
        if not r["error"]:
            by[r["tokens"]].append(r)
    xs = sorted(by)
    acc = [100 * mean(r["correct"] for r in by[x]) for x in xs]
    dec = [100 * mean(r["took_decoy"] for r in by[x]) for x in xs]
    lat = [median(r["latency_s"] for r in by[x]) for x in xs]
    knee = next((x for x, a in zip(xs, acc) if a <= acc[0] - KNEE_DROP), None)
    safe = max((x for x, a in zip(xs, acc) if a > acc[0] - KNEE_DROP), default=None)
    return by, xs, acc, dec, lat, knee, safe


# Make the visualization showing success rates across context lengths.
def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(8, 7))
    style = {"needle": ("o-", "retrieval (one value + decoy)"),
             "count": ("s-", "aggregation (count lines, case-sensitive)")}
    all_xs, n_per = set(), None
    for task in TASKS:
        rows = load_rows(task)
        if not rows:
            continue
        by, xs, acc, dec, lat, knee, safe = summarize(rows)
        all_xs |= set(xs)
        n_per = len(by[xs[0]])
        mk, label = style[task]
        line, = ax1.plot(xs, acc, mk, label=label)
        ax2.plot(xs, lat, mk, color=line.get_color(), label=task)
        if knee:
            ax1.axvline(knee, color=line.get_color(), ls=":")
            ax1.annotate(f"{task} knee ≈ {knee // 1000}K", (knee, 50), color=line.get_color())

        errs = defaultdict(int)
        for r in rows:
            errs[r["tokens"]] += bool(r["error"])
        print(f"\n[{task}]  {'tokens':>8} {'n':>3} {'err':>4} {'acc%':>6} {'decoy%':>7} {'med s':>7}")
        for x, a, d, l in zip(xs, acc, dec, lat):
            print(f"          {x:>8} {len(by[x]):>3} {errs[x]:>4} {a:>6.0f} {d:>7.0f} {l:>7.1f}")
        if knee:
            print(f"FOR memory-design.md ({task}): baseline {acc[0]:.0f}% at {xs[0]:,}; "
                  f"last safe {safe:,} ({acc[xs.index(safe)]:.0f}%); "
                  f"knee {knee:,} ({acc[xs.index(knee)]:.0f}%); "
                  f"median latency {lat[xs.index(safe)]:.1f}s -> {lat[xs.index(knee)]:.1f}s")
        else:
            print(f"FOR memory-design.md ({task}): no knee up to {xs[-1]:,}; "
                  f"{acc[-1]:.0f}% at {xs[-1]:,}")

        # FAILURES.md wants a specific input and output: shortest-context miss.
        bad = sorted((r for r in rows if not r["correct"] and not r["error"]),
                     key=lambda r: (r["tokens"], r["rep"]))
        if bad:
            r = bad[0]
            print(f"FOR FAILURES.md ({task}): --trial {r['tokens']} {r['depth']} {r['rep']} "
                  f"truth={r['truth']} decoy={r['decoy']} reply={r['reply']!r} error={r['error']}")

    xs = sorted(all_xs)
    ax1.set_ylabel("accuracy (%)")
    ax1.set_ylim(-5, 105)
    ax1.legend(loc="lower left")
    ax2.set_ylabel("median latency (s), ≈ time to first token")
    ax2.set_xlabel("context length (estimated tokens, log scale)")
    ax2.set_xscale("log")
    ax2.set_xticks(xs, [f"{x // 1000}K" for x in xs])
    ax2.legend(loc="upper left")
    fig.suptitle(f"Context rot on Gemma: Python source padding, {n_per} trials per point")
    fig.tight_layout()
    fig.savefig(PLOT, dpi=150)
    print(f"\nwrote {PLOT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "plot", "prompt"])
    ap.add_argument("--task", choices=TASKS, default="count")
    ap.add_argument("--lengths", nargs="*", type=int, default=LENGTHS)
    ap.add_argument("--trial", nargs=3, metavar=("TOKENS", "DEPTH", "REP"),
                    help="for 'prompt': rebuild that trial's exact input")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.task, a.lengths)
    elif a.cmd == "plot":
        plot()
    else:
        # Seeded trials regenerate byte for byte, so the failing input need not
        # be stored (a 100K prompt is ~350 KB).
        n, d, rep = int(a.trial[0]), float(a.trial[1]), int(a.trial[2])
        msgs, truth, info = build_prompt(a.task, load_corpus(), n, d,
                                         random.Random(seed(a.task, n, d, rep)))
        out = HERE / f"failing-input-{a.task}-{n}-{d}-{rep}.txt"
        out.write_text(msgs[1]["content"], encoding="utf-8")
        print(f"truth={truth} decoy={info['decoy']}; wrote {out}")
