## Lab 8: context rot, answered the decoy at [[TOKENS]] tokens

**Input:** `context-rot.py` trial tokens=[[TOKENS]], depth=[[DEPTH]], rep=[[REP]].
About [[TOKENS]] tokens of stdlib Python with two planted lines:
`COMMITCRAFT_RELEASE_PIN = "[[PIN]]"` at [[DEPTH × 100]]% and
`COMMITCRAFT_RELEASE_PIN_OLD = "[[DECOY]]"` at [[(1 - DEPTH) × 100]]%.
Question at the end: "what is the value of COMMITCRAFT_RELEASE_PIN?"
Exact input regenerates with
`python project-b/context-rot.py prompt --trial [[TOKENS]] [[DEPTH]] [[REP]]`.

**Expected:** `[[PIN]]`
**Got:** `[[REPLY]]` ([[the decoy / a number not in the text / empty / timeout]])

**Why we think it happened:** the two keys differ only by `_OLD`. With the
needle [[N]] lines away from the decoy, the model matched the key prefix and
took the wrong line. At 1K tokens the same layout was answered correctly
[[5/5]] times.

**What we changed:** commitcraft never sends more than [[SAFE]] tokens of diff
(see memory-design.md). Old and new lines of a change are near-duplicates in
the same way, so this is the failure our agent would hit on a large diff.
