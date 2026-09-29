# Decision Log

This file records the main things we asked the coding assistant to help with, what it gave us, and what we changed after reviewing the result.

## 1. Property-Based Test

### What we asked
We asked the coding assistant to create a property-based test for the rule that adding matches after the `--as-of` date should not change the standings for the earlier date.

The property we wanted was:

standings(R, d) == standings(R + F, d)

where `F` contains matches that occur after date `d`.

### What it gave us
The first version was a normal pytest test with hard-coded match values.

It checked one example, but it was not actually a property-based test because it did not use Hypothesis or `@given`.

### What we changed
We changed the test to use Hypothesis and `@given` so that different future dates and scores are generated automatically.

This made the test a real property-based test instead of checking only one fixed example.

---

## 2. Future Matches Adding New Teams

### What we asked
We asked the coding assistant to check whether future matches could affect standings from an earlier date.

### What we found
The first version of the test mainly checked that the statistics for teams already in the standings stayed the same.

That was not enough because a future match could introduce a completely new team while leaving the original teams unchanged.

### What we changed
We changed the test so that it compares the entire standings result.

Now future matches cannot change:

- team statistics
- positions
- the teams appearing in the table
- any other returned field

---

## 3. Conflict in the Original Specification

### What we asked
While testing future matches, we asked the coding assistant to help us understand what should happen when all matches for a team occur after the `--as-of` date.

### What we found
`spec-v1.md` had two rules that conflicted.

One rule said future matches must not affect earlier standings.

Another rule said that if filtering removed every match, the teams should still appear with zero statistics.

If a new team only appears in a future match, both rules cannot be followed at the same time.

### What we changed
In `spec-v2.md`, we decided that teams that only appear in future matches should not appear in earlier standings.

This keeps the required property true:

standings(R, d) == standings(R + F, d)

---

## 4. Test Organization

### What we asked
We asked the coding assistant to simplify the test suite because there were many separate test files with closely related tests.

### What it gave us
The tests were reorganized into broader categories instead of keeping almost every case in its own file.

### What we changed
We kept the test coverage but grouped related tests into these files:

- test_team_names.py
- test_dates.py
- test_invalid_inputs.py
- test_scoring_and_forfeits.py
- test_tiebreakers.py
- test_ties_and_format.py
- test_empty_results.py
- test_future_results_property.py

This made the tests easier to read without removing the behaviors being tested.

---

## 5. Head-to-Head Tiebreaker Test

### What we asked
After running the test suite, one head-to-head tiebreaker test failed, so we asked the coding assistant to explain why.

### What we found
The test accidentally created a three-team tie instead of only tying the two teams the test was supposed to compare.

Because all three teams had the same number of points, the program correctly continued to later tiebreakers.

### What we changed
We changed the match results in the test so that only Team1 and Team2 were tied on points.

Team1 had beaten Team2 directly, so the head-to-head rule correctly ranked Team1 above Team2.

After this change, all 41 tests passed.

---

## 6. Invalid Input Rules

### What we asked
We asked the coding assistant to help create tests for malformed and invalid match data.

### What we found
Some invalid-input behavior in the original specification was too general to test precisely.

### What we changed
`spec-v2.md` makes several cases explicit, including:

- malformed dates
- non-string team names
- empty or whitespace-only team names
- a team playing itself
- negative goals
- non-integer goals
- missing scores
- invalid forfeit values
- malformed match records

This made the expected behavior easier to test.

---

## 7. Tie Handling

### What we asked
We asked the coding assistant how the program should behave if every statistical tiebreaker is still equal.

### What we decided
The program does not perform or simulate the final coin toss.

If teams are still tied after the statistical rules, they share the same position.

The next team receives the next appropriate position after the tied places.

This keeps the program deterministic while leaving the real coin toss to the Intramural Coordinator.
