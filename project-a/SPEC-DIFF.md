# SPEC-DIFF

This document explains the changes made from `spec-v1.md` to `spec-v2.md` and why they were made.

## 1. Future matches involving new teams

### What changed
`spec-v2.md` now explicitly states that a match occurring after the `--as-of` date must not introduce new teams into the earlier standings.

### Why
While testing the required property

standings(R, d) == standings(R + F, d)

we realized that checking only the statistics of teams already present in `R` was not enough.

A broken implementation could leave the original teams unchanged but still incorrectly add teams that only appear in future matches.

The revised specification therefore makes it explicit that future-only matches must not change the set of teams in the returned standings.

---

## 2. Empty filtered results

### What changed
`spec-v1.md` said that if filtering by the `--as-of` date removed every match, every team should still be returned with zero statistics.

`spec-v2.md` changes this behavior so that teams that only appear in matches after the `--as-of` date are not included in the earlier standings.

If there are no results at all, the function returns an empty table.

### Why
During property-based testing, we discovered a conflict between two requirements in `spec-v1.md`.

One requirement said future matches must not affect earlier standings.

Another said teams from filtered-out matches should still appear with zero statistics.

These rules conflict when a future match introduces a new team.

We resolved the ambiguity by prioritizing the stronger property that future-only matches must not change earlier standings.

---

## 3. Invalid input rules made more explicit

### What changed
`spec-v2.md` lists more specific invalid input cases, including:

- non-string team names
- negative goal values
- non-integer goal values
- missing scores for non-forfeit matches
- invalid `forfeit_by` values
- results that are not provided as a valid list of match records

### Why
Writing the acceptance tests forced us to decide exactly which malformed inputs should be rejected.

The original specification said malformed or invalid input should be rejected, but some cases were not stated explicitly enough to produce precise tests.

---

## 4. Forfeit behavior clarified

### What changed
`spec-v2.md` explicitly says that a forfeit gives the opponent 3 points and a win, gives the forfeiting team 0 points and a loss, and contributes 0 goals for and 0 goals against to both teams.

### Why
The original specification stated that forfeits contribute 0-0 to goal totals, but testing showed that the points, win/loss result, and goal-stat behavior should all be stated together to avoid ambiguity.

---

## 5. Tie behavior clarified

### What changed
`spec-v2.md` explicitly explains that teams still tied after all statistical tiebreakers:

- share the same position
- remain adjacent
- are not separated by a simulated coin toss
- cause the next distinct position to skip the appropriate number of ranks

### Why
Writing the tie tests required exact expected output.

The original specification described these rules, but `spec-v2.md` groups them together more clearly so the behavior is easier to test and implement.

---

## 6. Property-based testing requirement clarified

### What changed
`spec-v2.md` explains that adding future-only matches must not change:

- team statistics
- team positions
- the set of teams
- any other returned field

### Why
The first version of the property test only compared statistics for teams already present.

That was weaker than the actual property.

The revised wording makes clear that the entire standings result must remain unchanged.
