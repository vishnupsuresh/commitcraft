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

We later strengthened it further so that the generated future matches can involve both existing teams and completely new teams.

This made the test check the property over many generated inputs instead of checking only one fixed example.

---

## 2. Future Matches Adding New Teams

### What we asked
We asked the coding assistant to check whether future matches could affect standings from an earlier date.

### What we found
The first version of the test mainly checked that the statistics for teams already in the standings stayed the same.

That was not enough because a future match could introduce a completely new team while leaving the original teams unchanged.

### What we changed
We changed the property test so that it compares the entire standings result.

Now future matches cannot change:

- team statistics
- positions
- the teams appearing in the table
- row order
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
We asked the coding assistant to simplify the test suite because there were many separate test files with closely related behaviors.

### What it gave us
The tests were reorganized into broader categories instead of keeping almost every case in its own file.

### What we changed
We grouped the tests by topic.

The current test files are:

- test_cli.py
- test_dates.py
- test_empty_results.py
- test_future_results_property.py
- test_invalid_inputs.py
- test_scoring_and_forfeits.py
- test_team_names.py
- test_tiebreakers.py
- test_ties_and_format.py

This made the tests easier to read while keeping the edge-case coverage.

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

This showed that the problem was the test setup, not the standings logic.

---

## 6. Invalid Input Rules

### What we asked
We asked the coding assistant to help create tests for malformed and invalid match data.

### What we found
Some invalid-input behavior in the original specification was too general to test precisely.

We also found several Python-specific cases that could cause the implementation to accept data that the specification did not intend.

### What we changed
`spec-v2.md` now explicitly defines cases including:

- malformed dates
- dates that are not exactly `YYYY-MM-DD`
- non-string team names
- empty or whitespace-only team names
- teams playing themselves
- negative goals
- non-integer goals
- boolean goal values
- missing scores
- invalid forfeit values
- a forfeit record that also contains a score
- malformed match records

This made the expected behavior precise enough to test.

---

## 7. Tie Handling

### What we asked
We asked the coding assistant how the program should behave if every statistical tiebreaker is still equal.

### What we decided
The program does not perform or simulate the final coin toss.

If teams are still tied after all statistical tiebreakers, they share the same position.

The next distinct team's position skips the correct number of ranks.

Teams that share a position are displayed in a deterministic name order so the printed output is still stable.

### Why
The official coin toss is outside the program, and simulating one would make the tool nondeterministic.

---

## 8. Command-Line Interface

### What we reviewed
During a pre-submission review, we compared the repository against the assignment requirement that the submission be a working command-line tool.

### What we found
The earlier implementation mainly exposed the Python function:

standings(results, as_of)

but did not fully implement the command shown in the specification:

standings RESULTS_FILE --as-of YYYY-MM-DD

It also did not fully define the results-file format, stdout, stderr, or exit codes.

### What we changed
We added a real command-line interface.

The tool can now be run as:

./standings RESULTS_FILE --as-of YYYY-MM-DD

or:

python3 standings.py RESULTS_FILE --as-of YYYY-MM-DD

We added:

- CSV file parsing
- command-line argument parsing
- exact stdout table formatting
- stderr error messages
- exit codes
- unreadable-file handling
- malformed-file handling
- command-line tests in `test_cli.py`

---

## 9. Exact Date Format

### What we found
The code originally relied on Python's `date.fromisoformat()`.

Newer Python versions accept some ISO date forms other than the exact format intended by our specification, such as compact or week-date forms.

### What we changed
We added an exact-format check before converting the date.

Dates must now match:

YYYY-MM-DD

and must also be real calendar dates.

This prevents inputs such as `20670101`, `2067-W01-1`, or `2067-6-1` from being accepted.

---

## 10. Boolean Goal Values

### What we found
Python treats booleans as a subclass of integers.

That means:

isinstance(True, int)

returns True.

An implementation using only `isinstance(value, int)` could therefore accidentally treat `True` as one goal.

### What we changed
The validation now requires goal values to have the exact integer type rather than accepting booleans as integers.

---

## 11. Forfeit Records With Scores

### What we found
The earlier code could receive a match that contained both a forfeit and a numerical score.

The specification did not say whether the score or the forfeit should take priority.

### What we decided
A forfeit record must leave both goal fields empty.

If a match contains both a forfeit and a score, the input is rejected instead of making the program guess which information is correct.

---

## 12. Head-to-Head Subgroups

### What we reviewed
The original specification said that head-to-head points should be calculated among teams in the tied group, but it did not say whether the group should be recalculated if head-to-head separates only some teams.

### What we decided
The head-to-head group is formed once from all teams tied on total points.

Head-to-head is calculated once for that group.

If some teams remain tied after that calculation, the program moves to goal difference rather than recalculating head-to-head using a smaller subgroup.

This behavior is now stated explicitly in `spec-v2.md` and tested.

---

## 13. Withdrawn Teams

### What we reviewed
The assignment asks what should happen if a team withdraws during the season.

### What we found
The results-file format has no field or record type that marks a team as withdrawn.

### What we decided
Withdrawal is not represented as a special event by the tool.

If a team simply stops appearing in later results, matches it already played remain counted.

Supporting actual withdrawal records would require a new input format and additional rules, so it is explicitly outside the supported data model.

---

## Final Result

After the final changes, the project includes:

- the original specification in `spec-v1.md`
- the revised specification in `spec-v2.md`
- the changes documented in `SPEC-DIFF.md`
- a working command-line tool
- nine organized test files
- command-line tests
- Hypothesis property-based tests
- this decision log documenting the important agent-assisted decisions and revisions

The final test run collected 94 tests, and all 94 passed.
