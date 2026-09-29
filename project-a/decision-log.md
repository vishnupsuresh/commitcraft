# Decision Log

This log summarizes the main decisions made while building and testing the intramural standings tool with the coding agent.

## Decision 1 — Property-based testing

### What we asked
We asked the model to create the required property-based test for the rule that adding future-only matches must not change standings as of an earlier date.

The intended property was:

standings(R, d) == standings(R + F, d)

where F contains only matches occurring after d.

### What came back
The model initially returned a normal pytest test using hard-coded past and future matches.

Although the test checked one example, it was not actually a property-based test because it did not use Hypothesis or @given.

### What we changed
We replaced the test with a real Hypothesis test using @given and generated future dates and scores.

This allowed the test to check many different future-match combinations automatically.

---

## Decision 2 — Comparing the entire standings result

### What we asked
We reviewed whether the future-results test correctly proved that future matches had no effect on earlier standings.

### What came back
The original comparison only checked teams that already existed in the expected standings.

That meant a broken implementation could potentially keep the existing teams unchanged while incorrectly adding new teams from future matches.

### What we changed
We changed the property test to compare the complete standings results rather than only checking existing teams.

This means future matches must not change statistics, positions, team membership, or any other returned field.

---

## Decision 3 — Conflict in the original specification

### What we discovered
While testing future matches, we found a conflict in spec-v1.md.

One rule said that matches after the --as-of date must not affect earlier standings.

Another rule said that when filtering removed every match, all teams should still be returned with zero statistics.

These rules conflict when the only appearance of a team is in a future match.

### What we decided
In spec-v2.md, we clarified that teams appearing only in future matches should not appear in earlier standings.

We chose this because it preserves the required property:

standings(R, d) == standings(R + F, d)

for future-only matches F.

---

## Decision 4 — Simplifying the test suite

### What we reviewed
The initial test suite had many small files, often with one closely related behavior per file.

### What we changed
We reorganized the tests into eight broader files:

- test_team_names.py
- test_dates.py
- test_invalid_inputs.py
- test_scoring_and_forfeits.py
- test_tiebreakers.py
- test_ties_and_format.py
- test_empty_results.py
- test_future_results_property.py

### Why
The new structure keeps the required edge-case coverage while making the test suite easier to understand, maintain, and review.

The behaviors were grouped by topic rather than placing every individual case in its own file.

---

## Decision 5 — Invalid input behavior

### What we learned
Writing acceptance tests forced us to make several vague invalid-input rules more precise.

### What we changed
spec-v2.md explicitly lists cases such as:

- malformed dates
- non-string team names
- empty or whitespace-only team names
- teams playing themselves
- negative goals
- non-integer goals
- missing scores
- invalid forfeit values
- malformed match records

### Why
A specification needs exact behavior that can be tested.

Saying that input is simply "invalid" was not precise enough for every case.

---

## Decision 6 — Tie handling

### What we reviewed
The standings rules eventually reach an official coin toss if all statistical tiebreakers remain tied.

### What we decided
The program does not simulate or invent a coin toss.

Teams that remain tied after all statistical tiebreakers share the same position.

The next distinct team's position skips the correct number of ranks.

### Why
The specification says the official Intramural Coordinator performs the coin toss, so the program should not invent that result.

---

## Final result

The implementation is now supported by:

- the original specification in spec-v1.md
- the revised specification in spec-v2.md
- the changes documented in SPEC-DIFF.md
- eight organized acceptance/property test files
- a Hypothesis property-based test
- this decision log documenting the important changes made during development
