"""
Lab 8: context-rot harness.

Task: retrieve one planted value from a haystack of real Python source code.
  - Haystack = top-level stdlib .py files. Code, not prose, because commitcraft's
    context is diffs, so this is the kind of "irrelevant text" our agent will
    actually be padded with.
  - Needle  = COMMITCRAFT_RELEASE_PIN = "<6 random digits>"
  - Decoy   = COMMITCRAFT_RELEASE_PIN_OLD = "<different 6 digits>"
    Without a decoy the task is a pure string match, which models often solve
    at any length, so you get a flat curve and no knee. A near-duplicate line
    is also what a real diff looks like (old line vs new line).
  - Verifiable exactly: the first 6-digit number in the reply must equal the pin.

Process:
  run   -> for each (length, depth, repeat) build a prompt, call llm.chat,
           append one JSON line to context-rot.jsonl. Resumable: finished
           trials are skipped, so a crash at 64K does not cost the 1K-32K runs.
  plot  -> read the jsonl, write context-rot.png (accuracy + latency vs length),
           print a table and the knee.

Usage:
  python project-b/context-rot.py run
  python project-b/context-rot.py run --lengths 1000 4000      # subset
  python project-b/context-rot.py plot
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

LENGTHS = [1_000, 4_000, 16_000, 32_000, 64_000, 100_000]
# 5 repeats = one trial at each depth. Spreading the needle across depths
# averages out "lost in the middle" instead of testing only one position.
DEPTHS = [0.1, 0.3, 0.5, 0.7, 0.9]
MAX_CONCURRENT = 2            # lab rule: 16 students share the machine
KNEE_DROP = 15                # percentage points below the 1K baseline

# Gemma's tokenizer is not available here, so length is estimated from
# characters. Code tokenizes denser than English (~3.5 chars/token vs ~4).
# WEAKNESS: every x-value is an estimate. FIX: if Chatterbox returns
# usage.prompt_tokens, log that instead and plot against it.
CHARS_PER_TOKEN = 3.5

KEY = "COMMITCRAFT_RELEASE_PIN"
RESULTS = HERE / "context-rot.jsonl"
PLOT = HERE / "context-rot.png"

SYSTEM = "You answer questions about code. Reply with only the requested value."
QUESTION = (f"\n\nQuestion: in the code above, what is the value of {KEY}? "
            f"Reply with only the 6 digits.")

_write_lock = threading.Lock()


def load_corpus():
    """Concatenate stdlib sources once. sorted() keeps the corpus identical
    across runs and machines with the same Python version."""
    lib = Path(sysconfig.get_paths()["stdlib"])
    text = "\n".join(f.read_text(encoding="utf-8", errors="replace")
                     for f in sorted(lib.glob("*.py")))
    # Drop any line that could contain our key, so the only answer is the planted one.
    return "\n".join(l for l in text.splitlines() if KEY not in l) + "\n"


def insert_at(text, frac, line):
    """Insert a line at the line boundary nearest to frac of the way through."""
    pos = text.rfind("\n", 0, int(len(text) * frac)) + 1
    return text[:pos] + line + text[pos:]


def build_prompt(corpus, n_tokens, depth, rng):
    budget = int(n_tokens * CHARS_PER_TOKEN) - len(SYSTEM) - len(QUESTION)
    if budget > len(corpus):
        raise ValueError(f"corpus too small for {n_tokens} tokens")
    start = rng.randrange(0, len(corpus) - budget + 1)
    hay = corpus[start:start + budget]
    hay = hay[hay.find("\n") + 1: hay.rfind("\n") + 1]   # whole lines only

    pin, old = rng.sample(range(100_000, 1_000_000), 2)  # distinct by construction
    # Decoy goes on the opposite side of the needle so their distance scales
    # with context length.
    hay = insert_at(hay, 1 - depth, f'{KEY}_OLD = "{old}"  # previous release pin\n')
    hay = insert_at(hay, depth, f'{KEY} = "{pin}"  # current release pin\n')
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": hay + QUESTION}]
    return messages, str(pin), str(old), len(hay) + len(SYSTEM) + len(QUESTION)


def trial(chat, corpus, n, depth, rep):
    # Seeded per trial: rerunning a trial rebuilds the exact same prompt.
    rng = random.Random(f"{n}-{depth}-{rep}")
    messages, pin, old, chars = build_prompt(corpus, n, depth, rng)

    # llm.chat returns the full reply, so this is total latency, not TTFT.
    # The reply is ~6 tokens, so decode time is tiny and prefill dominates:
    # total latency is a close upper bound on TTFT. WEAKNESS: queueing behind
    # other students' requests inflates it. FIX: stream and time the first
    # chunk, and report the median (done in plot()) rather than the mean.
    t0 = time.perf_counter()
    try:
        reply, err = chat(messages), None
    except Exception as e:      # a timeout at 100K is a result, not a crash
        reply, err = "", repr(e)
    latency = time.perf_counter() - t0

    nums = re.findall(r"\b\d{6}\b", reply or "")
    row = {"tokens": n, "depth": depth, "rep": rep, "est_chars": chars,
           "pin": pin, "decoy": old, "reply": (reply or "")[:200],
           "correct": bool(nums) and nums[0] == pin,
           "took_decoy": bool(nums) and nums[0] == old,
           "latency_s": round(latency, 3), "error": err}
    with _write_lock, RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    tag = "OK " if row["correct"] else ("DECOY" if row["took_decoy"] else "MISS")
    print(f"{n:>7} depth={depth:.1f} rep={rep} {tag} {latency:6.1f}s {row['reply']!r}")
    return row


def load_rows():
    if not RESULTS.exists():
        return []
    return [json.loads(l) for l in RESULTS.read_text(encoding="utf-8").splitlines() if l]


def run(lengths):
    from llm import chat
    corpus = load_corpus()
    done = {(r["tokens"], r["depth"], r["rep"]) for r in load_rows()}
    jobs = [(n, d, i) for n in lengths for i, d in enumerate(DEPTHS)
            if (n, d, i) not in done]
    print(f"{len(jobs)} trials to run, {len(done)} already done")
    # Short lengths first: if the run dies, you still have the left side of the curve.
    with ThreadPoolExecutor(max_workers=MAX_CONCURRENT) as ex:
        list(ex.map(lambda j: trial(chat, corpus, *j), jobs))


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    by = defaultdict(list)
    for r in load_rows():
        by[r["tokens"]].append(r)
    xs = sorted(by)
    acc = [100 * mean(r["correct"] for r in by[x]) for x in xs]
    lat = [median(r["latency_s"] for r in by[x]) for x in xs]
    decoy = [100 * mean(r["took_decoy"] for r in by[x]) for x in xs]

    knee = next((x for x, a in zip(xs, acc) if a <= acc[0] - KNEE_DROP), None)

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(8, 7))
    ax1.plot(xs, acc, "o-", label="correct")
    ax1.plot(xs, decoy, "x--", label="answered the decoy")
    ax1.set_ylabel("accuracy (%)")
    ax1.set_ylim(-5, 105)
    ax1.legend()
    if knee:
        for ax in (ax1, ax2):
            ax.axvline(knee, color="red", ls=":")
        ax1.annotate(f"knee ≈ {knee:,}", (knee, 50), color="red")
    ax2.plot(xs, lat, "s-")
    ax2.set_ylabel("median latency (s), ≈ time to first token")
    ax2.set_xlabel("context length (estimated tokens, log scale)")
    ax2.set_xscale("log")
    ax2.set_xticks(xs, [f"{x // 1000}K" for x in xs])
    fig.suptitle(f"Context rot: Gemma, needle + decoy in code ({len(by[xs[0]])} trials/point)")
    fig.tight_layout()
    fig.savefig(PLOT, dpi=150)

    print(f"{'tokens':>8} {'n':>3} {'acc%':>6} {'decoy%':>7} {'med s':>7}")
    for x, a, d, l in zip(xs, acc, decoy, lat):
        print(f"{x:>8} {len(by[x]):>3} {a:>6.0f} {d:>7.0f} {l:>7.1f}")
    print(f"knee (first length {KNEE_DROP}+ points below {xs[0]:,}): {knee}")
    print(f"wrote {PLOT}")

    # Last length still within KNEE_DROP of baseline = the largest safe context.
    # memory-design.md cites this number, so print it explicitly.
    safe = max((x for x, a in zip(xs, acc) if a > acc[0] - KNEE_DROP), default=None)
    print(f"\nFOR memory-design.md: baseline {acc[0]:.0f}% at {xs[0]:,}; "
          f"last safe length {safe:,} ({acc[xs.index(safe)]:.0f}%); "
          f"knee {knee} ({acc[xs.index(knee)]:.0f}% )" if knee else
          f"\nFOR memory-design.md: no knee found up to {xs[-1]:,}; safe through {safe:,}")

    # FAILURES.md wants a specific input and a specific wrong output. Pick the
    # shortest-context failure: it is the most surprising one to report.
    bad = sorted((r for r in load_rows() if not r["correct"]),
                 key=lambda r: (r["tokens"], r["depth"]))
    if bad:
        r = bad[0]
        print(f"FOR FAILURES.md: tokens={r['tokens']} depth={r['depth']} rep={r['rep']} "
              f"pin={r['pin']} decoy={r['decoy']} reply={r['reply']!r} error={r['error']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "plot", "prompt"])
    ap.add_argument("--lengths", nargs="*", type=int, default=LENGTHS)
    ap.add_argument("--trial", nargs=3, metavar=("TOKENS", "DEPTH", "REP"),
                    help="for 'prompt': rebuild that trial's exact input")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.lengths)
    elif a.cmd == "plot":
        plot()
    else:
        # Seeds make every trial reproducible, so the failing input can be
        # regenerated byte for byte instead of storing 350 KB per trial.
        n, d, rep = int(a.trial[0]), float(a.trial[1]), int(a.trial[2])
        msgs, pin, old, _ = build_prompt(load_corpus(), n, d, random.Random(f"{n}-{d}-{rep}"))
        out = HERE / f"failing-input-{n}-{d}-{rep}.txt"
        out.write_text(msgs[1]["content"], encoding="utf-8")
        print(f"pin={pin} decoy={old}; wrote {out}")
