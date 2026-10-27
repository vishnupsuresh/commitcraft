# lab 8 reflection

## prediction (before running anything)

I think accuracy stays basically perfect through 4K, starts dropping somewhere between 16K and 32K, and is clearly worse by 64K. latency should grow faster than the length does.

reasoning:
- attention has to add up to 1 across the whole context, so the more padding there is, the less weight the one line we care about gets. at 1K the needle is like 1 line in 100, at 32K it's 1 in 3000
- the decoy (PIN vs PIN_OLD) only differs by 4 characters, so when attention is spread thin it should be easy to grab the wrong one
- gemma accepts ~128K but it probably didn't see many sequences that long in training, so far-away positions should be weaker
- lost in the middle: needles at depth 0.5 should fail first

for latency, prefill attention is n², so going from 32K to 64K should more than double the time.

## what actually happened

**needle: wrong, too pessimistic.** 30/30 correct at every length and every depth, never picked the decoy. I think a unique key like COMMITCRAFT_RELEASE_PIN is just easy to match, even in 100K tokens. spreading attention out didn't matter when there's one obvious hit. depth didn't change anything either, so no lost in the middle.

since there was no knee we added a counting task (count lines with COMMITCRAFT-TODO, ignore lowercase decoys). that's closer to what commitcraft actually has to do anyway.

**counting: wrong the other way, too optimistic.** I guessed 16K to 32K. it was already down to 2/5 at 4K, 2/5 at 16K, and 0 right from 32K up. the wrong answers were almost all too low (only two were too high, both 9 counted as 10), and never included the decoys. so it wasn't confused about case, it just lost track of some of the real lines. at 100K it found about half. this fits the attention explanation way better than the needle did: every target needs its own share of attention, and each one that slips through makes the answer wrong.

**latency: right.** 4.6s at 32K, 10.1s at 64K, 20.4s at 100K (from the needle run, the count run was on a busy machine). doubles each step even though the length doesn't quite.

main takeaway: "how much context can the model use" depends a lot on the task. gemma can find one thing in 100K but can't keep track of 3 to 9 things in 4K. commitcraft needs the second one, so the memory design is based on the counting curve, and the coverage tracking moved out of the model and into code.
