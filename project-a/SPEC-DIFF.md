# SPEC-DIFF: spec-v1.md to spec-v2.md

Each change documents the following:
1. what changed?
2. what alerted us to the problem? and
3. why did we choose the new rule?

Changes 1-4 come from building and testing, Changes 5-12 come from a pre-submission review of the repo against the rubric (please see- decision-log Decision 7).

---

## Found while building and testing

### 1. Future matches may not add teams (v1 contradicted itself)

**Changed.** v1 said that when date filtering removes every match, "every team" is returned with zero stats. v2 says a team appears only if it played a counted match, and a header-only table is printed when nothing counts.

**What exposed it.** The property `standings(R, d) == standings(R + F, d)`. If `F` contains a new team, v1's zero-stats rule puts that team in the left side's table but not the right side's. The two v1 rules cannot both hold.

**Why this rule.** The property is the stronger guarantee: the table as of a date should not depend on anything recorded after it. The zero-stats rule was the one we gave up.

### 2. The property test compares the whole output

**Changed.** v2 section 8 says rows, stats, positions, order and the set of teams must all be identical.

**What exposed it.** Our first property test compared only teams already in `R`, so an implementation that added future-only teams would still pass. The test now compares full lists, and generates both `R` and `F` so that `F` also touches existing teams.

### 3. Invalid input listed case by case

**Changed.** v1 listed categories ("malformed match records", "invalid results"). v2 section 6 lists each failure with its exit code and message.

**What exposed it.** Writing a test needs an exact input. "Invalid results" did not tell us whether `1.5` goals, a negative score or a missing score was invalid until we had to type one.

### 4. Forfeit rule stated in one place

**Changed.** v1's edge-case table gave forfeit points and section 3 gave forfeit goals. v2 section 3 states points, win/loss, goals and forfeit count together.

**What exposed it.** The forfeit test had to assert both sides of the match; v1 never said the forfeiting team gets a loss (as opposed to no result).

---

## Found in pre-submission review

### 5. It is a command-line tool: file format, stdout, stderr and exit codes added

**Changed.** v1 gave the synopsis `standings RESULTS_FILE --as-of YYYY-MM-DD` but then described a Python return value and said errors "raise an exception". It never defined the file format, what is printed, or any exit code. v2 adds section 2 (CSV format), section 4 (exact table layout and stderr lines) and section 6 (exit codes 0 to 3 and the order checks happen in).

**What exposed it.** Reviewing the handout checklist: "exact output format on stdout, and separately on stderr" and "every exit code". Our implementation had no `main()` at all, so running the synopsis command did nothing. A grader running the adversarial tests on `standings results.txt` would have had nothing to run.

**Why these choices.**
- CSV with a fixed header: it opens in a spreadsheet, and standard quoting handles team names with commas.
- Exit 1 for bad contents, 2 for bad command line, 3 for unreadable file: a script calling the tool can tell "fix the data" from "fix the command" from "fix the path".
- `--as-of` is checked before the file is opened, so the error you get does not depend on whether the file happens to exist.
- One error per run, first in file order: deterministic and easy to test exactly.

### 6. Circular head-to-head stated

**Changed.** v2 5.2 says circular results give equal head-to-head points, so goal difference decides.

**Why.** The handout names this case. v1's rules already implied it, but "implied" means another group would have to work it out and might not.

### 7. Head-to-head is not re-applied to a subgroup

**Changed.** New rule in v2 5.2: the head-to-head group is fixed once (all teams on equal points). Teams it leaves level go to goal difference, not to a second head-to-head among themselves. Includes a worked example.

**What exposed it.** v1 said "matches between teams in the tied group", which does not say whether "the tied group" shrinks after head-to-head separates someone. Our code used the full group; many real leagues re-apply. We searched random leagues for a case where the two readings give different tables and found one (A, B, C on 6 points; test E21).

**Why this rule.** It is what the code already did, it is checkable by hand, and it is the literal reading. Re-applying needs a recursive definition that v1 never gave.

### 8. Tied teams get a fixed display order

**Changed.** Teams sharing a position are listed in code-point name order.

**Why.** v1 said tied teams must not be ordered by a fabricated coin toss, but the rows still have to be printed in some order, and the rubric requires exact-output tests. An order that depends on input line order would make the output change when lines are shuffled, so v2 also adds the property that line order never matters.

### 9. Forfeit with a score is invalid

**Changed.** A forfeit line must leave both goal fields empty.

**What exposed it.** Probing the code with `5-0, forfeit_by=away`: it silently ignored the score. v1 did not say which part of a contradictory line wins. Rejecting it forces whoever entered the data to fix it instead of the tool guessing.

### 10. Dates must be exactly `YYYY-MM-DD`

**Changed.** v2 rejects `20670101`, `2067-W01-1`, `2067-6-1` and `2067-06-01T00:00`.

**What exposed it.** Probing: Python 3.11+ `date.fromisoformat` accepts other ISO 8601 forms, so the code accepted `20670101` even though v1 said "ISO date". "ISO date" turned out to be ambiguous; v2 names the exact shape.

### 11. Boolean goals rejected

**Changed.** Goals must be whole numbers; `True`/`False` are not.

**What exposed it.** Probing: `isinstance(True, int)` is `True` in Python, so `True` counted as 1 goal. Through the CSV this cannot happen (goals must be digits), but the Python function the tests call accepted it.

### 12. Withdrawal declared a non-goal

**Changed.** v2 section 9: the file cannot mark a team as withdrawn; games already played against a team that stops appearing still count.

**Why.** The handout asks what happens when a team withdraws. v1 was silent. Supporting withdrawal would need a new line type and rules for expunging results; saying plainly that we do not support it keeps the adversarial run honest.
