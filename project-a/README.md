# Intramural Standings

This project implements an intramural league standings calculator based on the rules described in `spec-v2.md`.

The program calculates team records and rankings from match results as of a specified date.

## Main Features

The standings calculator:

- awards 3 points for a win
- awards 1 point for a draw
- awards 0 points for a loss
- supports forfeits
- ignores matches after the requested `--as-of` date
- trims leading and trailing whitespace from team names
- preserves team-name case and internal whitespace
- rejects malformed input
- applies the required tiebreakers in order

The tiebreaker order is:

1. total points
2. head-to-head points
3. goal difference
4. goals scored
5. fewest forfeits
6. official coin toss

The program does not simulate the final coin toss. Teams that remain tied share the same position.

## Files

- `standings.py` — implementation
- `spec-v1.md` — original specification written before implementation
- `spec-v2.md` — revised specification after implementation and testing
- `SPEC-DIFF.md` — explanation of changes between the two specifications
- `tests/` — acceptance and property-based tests
- `decision-log.md` — record of important decisions made while working with the coding agent

## Running the Tests

From the `project-a` directory, run:

pytest

The test suite checks team names, dates, invalid input, scoring, forfeits, tiebreakers, ties, result formatting, and the future-results property.

## Property-Based Test

The project includes a Hypothesis property-based test for the rule:

standings(R, d) == standings(R + F, d)

where `F` contains only matches occurring after date `d`.

This verifies that future matches cannot change standings as of an earlier date.
