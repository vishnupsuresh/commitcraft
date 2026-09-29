# option A1 - intramural standings specification

## 1. Purpose
`standings` reads season results and produces the league table as of a specified date.

### Invocation
standings RESULTS_FILE --as-of YYYY-MM-DD

Example:
standings results.txt --as-of 2067-06-07

The program will:
- parse the results file
- ignore results after the `--as-of` date
- calculate team standings
- rank teams using the tiebreakers in Section 5
- return the resulting standings

The program does not modify results, handle multiple divisions, handle promotion/relegation, or calculate player standings.

---

## 2. Teams and Matches

### Teams

A team is identified by its name after trimming leading and trailing whitespace.

- Team names are case-sensitive.
- Internal whitespace is preserved.
- An empty or whitespace-only team name is invalid.

Therefore:

Team1
team1

are different teams.

However:

"  Team1  "

and:

Team1

refer to the same team.

Likewise:

Test Test
Test  Test

are different teams because their internal whitespace differs.

### Matches

Each match must contain:

- a valid ISO date in `YYYY-MM-DD` format
- one home team
- one away team
- either a valid score or a valid forfeit result

A team playing itself is invalid.

A match exactly on the `--as-of` date counts toward the standings.

A match strictly after the `--as-of` date does not count toward the standings and must not affect the output.

---

## 3. Standings Statistics

For every team included in the standings, the table contains:

- position
- team
- played
- wins
- draws
- losses
- goals_for
- goals_against
- goal_difference
- points

Points are awarded as follows:

- win = 3 points
- draw = 1 point
- loss = 0 points

`goal_difference` is:

goals_for - goals_against

### Forfeits

If a team forfeits:

- the forfeiting team receives 0 points
- the opponent receives 3 points
- the opponent receives a win
- the forfeiting team receives a loss
- the match contributes 0 goals for and 0 goals against to both teams

---

## 4. Result Format

Return type: a list of per-team records.

Each record contains fields in this order:

position
team
played
wins
draws
losses
goals_for
goals_against
goal_difference
points

`position` is an integer beginning at 1.

Teams that remain tied after all statistical tiebreakers share the same position.

If two teams share position 1, the next distinct team is position 3.

If three teams share position 1, the next distinct team is position 4.

Teams that require an official coin toss must remain tied. The program must not invent or simulate the result of that coin toss.

Invalid input raises an exception rather than returning a partial standings table.

---

## 5. Tiebreakers

Teams are ranked using these rules in this exact order:

### 1. Total points

The team with more total points ranks higher.

### 2. Head-to-head points

If teams are tied on total points, compare only matches played between the tied teams.

Normal scoring applies:

- win = 3
- draw = 1
- loss = 0

For a tie involving multiple teams, head-to-head points are calculated using only matches among teams in that tied group.

If one team ranks higher using head-to-head points, later tiebreakers are not used for that comparison.

### 3. Goal difference

If head-to-head points are still tied, compare total goal difference across counted matches.

The higher goal difference ranks higher.

### 4. Goals scored

If goal difference is still tied, the team with more total goals scored ranks higher.

### 5. Fewest forfeits

If goals scored are still tied, the team with fewer forfeits ranks higher.

### 6. Coin toss

If teams remain tied after all five statistical criteria, an Intramural Coordinator must resolve the tie with a coin toss.

The `standings` program must not perform, simulate, or invent this coin toss.

Until an official result exists, the tied teams:

- share the same position
- remain adjacent in the standings

---

## 6. Invalid Input

The program rejects invalid input rather than silently correcting it.

Invalid input includes:

- malformed dates
- invalid calendar dates
- malformed match records
- missing team names
- non-string team names
- empty team names
- whitespace-only team names
- a team playing itself
- negative goal values
- non-integer goal values
- missing scores for a non-forfeit match
- an invalid `forfeit_by` value
- an invalid `--as-of` date
- a results argument that is not a valid list of match records

---

## 7. Edge-Case Behaviors

| Case | Required behavior |
|---|---|
| `TEST` vs `test` | Treat as different teams |
| `" Test "` | Treat as `Test` |
| `Test Test` vs `Test  Test` | Treat as different teams |
| whitespace-only team name | Reject input |
| empty team name | Reject input |
| Future match | Must not affect standings as of an earlier date |
| Future match involving new teams | Must not introduce those teams into earlier standings |
| Forfeit | Opponent receives 3 points and a win; forfeiting team receives 0 points and a loss |
| Forfeit goal statistics | Counts as 0-0 for goals for/against |
| Team plays itself | Reject input |
| Match exactly on `--as-of` date | Include match |
| Match after `--as-of` date | Exclude match |
| Invalid calendar date | Reject input |
| Invalid `--as-of` date | Reject input |
| Head-to-head tiebreaker | Use only matches between tied teams |
| Multi-team head-to-head | Use only matches among teams in the tied group |
| Goal difference tiebreaker | Higher goal difference ranks higher |
| Goals scored tiebreaker | More goals scored ranks higher |
| Forfeit tiebreaker | Fewer forfeits ranks higher |
| All statistical tiebreakers tied | Share position; do not simulate coin toss |
| No results at all | Return an empty standings table |

---

## 8. Property-Based Test Requirement

The test suite must contain at least one test for each required edge-case behavior.

It must also contain at least one property-based test.

The required property is:

For any valid set of results `R`, any date `d`, and any valid set of matches `F` occurring strictly after `d`:

standings(R, d) == standings(R + F, d)

Adding future-only matches must not change:

- team statistics
- team positions
- the set of teams appearing in the standings
- any other returned field
