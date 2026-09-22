# option A1 - intramural standings specification

## 1. Purpose
`standings` reads a season-results file and produces the league table as of a specified date.

### Invocation
```text
standings RESULTS_FILE --as-of YYYY-MM-DD
```

Example:

```text
standings results.txt --as-of 2067-06-07
```

The program will:
- parse results file
- ignore results after the `--as-of` date
- calculate team points
- rank teams using the A1 tiebreakers, in order
- output the resulting standings

The program does not modify results, handle multiple divisions, handle promotion/relegation, or calculate player standings.

## 2. Teams and Matches
### Teams

A team is identified by its exact name after trimming leading and trailing whitespace.

- Team names are case-sensitive
- Internal whitespace is preserved
- An empty or whitespace-only team name is invalid

Thus:

```text
Team1
team1
```

are different teams, while:

```text
"  Team1  "
```

identifies the same team as `Team1`.

### Matches
Each match must contain the following:

- a valid ISO date
- exactly one home team
- exactly one away team
- a result

A team playing itself is an invalid input.
A match exactly on the `--as-of` date contributes to standings. A match after that date does not.

## 3. Standings Statistics

For every team, the table contains:

- position
- team name
- matches played
- wins
- draws
- losses
- goals for
- goals against
- goal difference
- points

Points are:
- win = 3
- draw = 1
- loss = 0

A forfeit contributes 0-0 to both teams' goal tallies.


## 4. Result Format
Return type: a list of per-team records. Each record is an object.

Fields per record, in this order: position, team, played, wins, draws, losses, goals_for, goals_against, goal_difference, points.

position is an int starting at 1. Teams tied after all tiebreakers (pending only a coin toss) share the same position value; the next distinct position skips the appropriate number of ranks (for example, two teams at position=6 would be followed by a team at position=8).

goal_difference is a signed int (goals_for - goals_against).

team is the trimmed name defined on Section 2 (case and internal whitespace should be preserved)

Teams requiring a coin toss (in Section 5.6) are adjacent in the list and share position; the function must not impose or fabricate a further ordering between them.

Invalid input (Section 6) raises an exception rather than returning a partial or error-flagged data structure.

## 5. Tiebreakers
Teams must be ranked in this exact order. Once a previous condition is satisfied, the later tiebreakers must be completely ignored.

### 1. Total points
The team with more points ranks higher.

### 2. Head-to-head points
Consider only the matches played between the tied teams - each team's points from those matches are calculated using the normal scoring system:

- Win = 3
- Draw = 1
- Loss = 0

The team with more head-to-head points ranks higher.

(For a tie involving multiple teams, the head-to-head comparison uses only matches between teams in the tied group.)

### 3. Goal difference

Calculate goal difference = goals for - goals against, using all matches counted as of the requested date.
The team with the higher goal difference ranks higher.

### 4. Goals scored

The team with more total goals scored ranks higher.

### 5. Fewest forfeits

The team with fewer forfeits ranks higher.

### 6. Coin toss

If teams cannot be separated by the previous five criteria, they are separated by a coin toss conducted by the Intramural Coordinator.
The `standings` program must not invent or simulate this result.

## 6. Invalid Input
The program must reject invalid input rather than attempting to silently correct it.

At minimum, the following should be treated as invalid input:
- malformed dates
- malformed match records
- missing team names
- whitespace-only team names
- a team playing itself
- invalid results
- an invalid `--as-of` date

## 7. Described Edge-Case Behaviors

| Case | Required behavior |
|---|---|
| `TEST` vs `test` | Treat as two different teams |
| `" Test "` | Treat as `Test` |
| `Test Test` vs `Test  Test` | Treat as different teams |
| `    ` team name | Reject input |
| Future match which could change standings | Must not affect standings as of an earlier date |
| Forfeit | Award 3 points to the opponent and 0 to the forfeiting team |
| Team plays itself | Reject input |
| Match exactly on `--as-of` date | Include match |
| Match after `--as-of` date | Exclude match |
| Invalid calendar date | Reject input |
| Invalid `--as-of` date | Reject input |
| Head-to-head tiebreaker | Use only matches between tied teams |
| Multi-team head-to-head tiebreaker | Use matches among teams in the tied group |
| Goal difference tiebreaker | Compare goals scored minus goals conceded |
| Goals scored tiebreaker | Compare total goals scored |
| Forfeit tiebreaker | Team with fewer forfeits ranks higher |
| All statistical tiebreakers tied | Deliberate to official coin-toss result, do NOT try to invent or simulate the result |
| Filtered result is empty | Returns every team back with all stats set to 0 and positions set to 1 |

(Note that some of the tests for edge cases in this section are also tested within the tests for Section 5)

## 8. Minimum Test Requirements
The test suite must contain at least one test for every edge case in Section 6.
It must also contain at least one property-based test.

A required property is: adding matches occurring strictly after the `--as-of` date must not change the standings as of that date.
For any valid results `R` and future-only results `F`:
```text
standings(R, d) == standings(R + F, d)
```