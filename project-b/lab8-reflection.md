# Lab 8 reflection: prediction (written before measuring)

**Prediction:** accuracy stays near 100% through 4K tokens, starts falling
between 16K and 32K, and is well below baseline by 64K. Latency grows faster
than linearly.

**Why there:**

1. **Attention is a fixed budget split over every token.** The softmax over the
   context must sum to 1, so the weight left for the one needle line shrinks as
   padding grows. At 1K the needle is 1 line in ~100. At 32K it is 1 in ~3000.
2. **The decoy competes for the same attention.** `PIN` and `PIN_OLD` differ by
   four characters. The more the attention is spread out, the harder it is to
   tell the two apart, so I expect decoy answers, not random ones, to be the
   main failure.
3. **Accepted length is not trained length.** Gemma accepts ~128K tokens, but
   most training sequences were far shorter. Positions far beyond the usual
   training length are seen less, so retrieval there is weaker.
4. **Lost in the middle.** Needles at depth 0.5 should fail before 0.1 or 0.9,
   since models attend most to the start and end of the context.

**Latency:** prefill cost grows with n² for attention, so going from 32K to 64K
should more than double the time to first token.

## Checked against our curve (fill in at end of session)

- Predicted knee: 16K to 32K. Measured knee: [[KNEE]].
- Main failure mode: [[decoy / miss / timeout]], [[N]] of [[M]] wrong answers
  were the decoy.
- Was the middle worst? [[yes/no, from the per-depth rows in context-rot.jsonl]]
- What I got wrong and why: [[one or two sentences]]
