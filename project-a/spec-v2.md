# Option A1: intramural standings specification (v2)

## 1. Purpose and usage

`standings` reads one season's results file and prints the league table as of a given date. It awards points, applies the league's tiebreakers in strict order, and prints one row per team. It never guesses at malformed data: any invalid line stops the program with an error.

### Synopsis

```text
standings RESULTS_FILE --as-of YYYY-MM-DD
```

| Argument | Type | Required | Default | Meaning |
|---|---|---|---|---|
| `RESULTS_FILE` | path to a file | yes | none | Results file in the format of Section 2. Exactly one. |
| `--as-of` | date, `YYYY-MM-DD` | yes | none | Count only matches dated on or before this date. If given more than once, the last value is used. |
| `-h`, `--help` | flag | no | off | Print usage to stdout and exit 0. |

No other flags exist. Arguments may appear in any order.

### Example

`results.csv`:

```text
date,home,away,home_goals,away_goals,forfeit_by
2067-01-01,Lions,Tigers,2,1,
2067-01-02,Bears,Lions,,,away
2067-01-03,"Tigers, FC",Bears,0,0,
2067-02-01,Lions,Bears,9,0,
```

```text
$ standings results.csv --as-of 2067-01-31
Pos  Team        P  W  D  L  GF  GA  GD  Pts
  1  Bears       2  1  1  0   0   0   0    4
  2  Lions       2  1  0  1   2   1  +1    3
  3  Tigers, FC  1  0  1  0   0   0   0    1
  4  Tigers      1  0  0  1   1   2  -1    0
$ echo $?
0
```

The 2067-02-01 match is after the as-of date and is ignored.

---

## 2. Results file format

- UTF-8 text. A leading byte-order mark is ignored. Line endings may be `\n` or `\r\n`.
- Comma-separated values with standard CSV quoting: a field containing a comma is wrapped in double quotes, and a literal double quote inside a quoted field is written `""`.
- Leading and trailing whitespace is trimmed from every field.
- A line that is empty, or has only empty fields after trimming, is skipped anywhere in the file.
- The first non-blank line is the header and must be exactly `date,home,away,home_goals,away_goals,forfeit_by` (case-sensitive, after trimming each field).
- Every later non-blank line is one match with exactly 6 fields:

| Field | Played match | Forfeit |
|---|---|---|
| `date` | `YYYY-MM-DD`, a real calendar date | same |
| `home` | home team name | same |
| `away` | away team name | same |
| `home_goals` | whole number `0` or more, digits `0-9` only | must be empty |
| `away_goals` | whole number `0` or more, digits `0-9` only | must be empty |
| `forfeit_by` | must be empty | `home` or `away` (lowercase): the team that forfeited |

Leading zeros in goals are allowed (`007` means 7). Signs, decimals, spaces inside the number and non-ASCII digits are invalid.

Lines may appear in any order; the output does not depend on line order. The same two teams may meet any number of times, including twice on one date, and every meeting counts.

### Team names

- A team is identified by its name after trimming leading and trailing whitespace.
- Names are case-sensitive: `Team1` and `team1` are different teams.
- Internal whitespace is kept exactly: `Test Test` and `Test  Test` are different teams.
- A name that is empty after trimming is invalid.
- A team playing itself (same name after trimming) is invalid.

### Which matches count

A match counts if its date is on or before `--as-of`. A match dated strictly after `--as-of` has no effect on the output at all, including on which teams appear. A team appears in the table only if it played at least one counted match.

Every line is validated, including lines dated after `--as-of`. An invalid future line is still an error.

---

## 3. Statistics

Per team, over counted matches:

| Column | Meaning |
|---|---|
| `P` | matches played (forfeits included) |
| `W`, `D`, `L` | wins, draws, losses |
| `GF`, `GA` | goals for, goals against |
| `GD` | `GF - GA` |
| `Pts` | win 3, draw 1, loss 0 |

### Forfeits

- The forfeiting team gets a loss and 0 points. The opponent gets a win and 3 points.
- The match adds 0 goals for and 0 goals against to both teams, so it never changes `GD` or `GF`.
- The forfeiting team's forfeit count goes up by 1 (used only by tiebreaker 5; not printed).

---

## 4. Output

### stdout (exit 0 only)

- Line 1 is the header row. Then one row per team, in rank order. Nothing else is printed.
- Columns, in order: `Pos`, `Team`, `P`, `W`, `D`, `L`, `GF`, `GA`, `GD`, `Pts`.
- Each column's width is the longest entry in that column, header included, measured in characters (Unicode code points).
- `Team` is left-aligned and padded with spaces. Every other column is right-aligned.
- Columns are separated by exactly two spaces. No line has trailing spaces. Every line, including the last, ends with `\n`.
- `GD` is printed with a sign when non-zero (`+3`, `-2`) and as `0` when zero.
- Team names are printed as trimmed, with case and internal whitespace kept. They are not quoted, even if they contain commas.
- If no match counts (header-only file, or every match is after `--as-of`), only the header row is printed and the exit code is 0.

### Positions

- `Pos` starts at 1.
- Teams still level after tiebreakers 1 to 5 (a coin toss is pending, Section 5.6) share one position number, printed on each of their rows.
- The next team's position is its 1-based row number: two teams at 1 are followed by 3; three teams at 1 are followed by 4.
- Teams sharing a position are listed in ascending Unicode code-point order of their names (so `Zed` comes before `alpha`). This is a fixed display order, not a ranking.

### stderr

- Nothing is printed to stderr on success.
- Every error made by `standings` itself is exactly one line: `standings: error: <message>`.
- Errors about the file's contents start the message with `line N: `, where N is the 1-based physical line number in the file.
- Argument errors (missing, extra or unknown arguments) print a usage line starting `usage: standings` followed by a `standings: error: ` line.
- When an error occurs, nothing is printed to stdout.

---

## 5. Tiebreakers

Teams are ordered by these criteria in sequence. Each criterion is looked at only when every earlier criterion is equal. Once a criterion separates two teams, no later criterion is looked at for that pair.

1. **Total points.** More ranks higher.
2. **Head-to-head points.** See 5.2.
3. **Goal difference** over all counted matches. Higher ranks higher.
4. **Goals scored** over all counted matches. More ranks higher.
5. **Fewest forfeits.** Fewer ranks higher.
6. **Coin toss.** See 5.6.

### 5.2 Head-to-head

- The head-to-head group is every team with the same total points.
- Each team's head-to-head points are the points (3/1/0, forfeits included) it earned in counted matches where both teams are in that group.
- Tied teams that never played each other have 0 head-to-head points from each other.
- The group is fixed once. If head-to-head separates some teams but leaves two or more level, those teams are **not** re-compared on the matches among themselves only. They go straight to criterion 3.
  - Example: A, B, C all have 6 points. Group head-to-head: A 6, B 3, C 3. A ranks first. C beat B in their only meeting, but B and C are not re-compared; B has the better goal difference and ranks second.
  - Reason: one fixed group keeps the rule simple to state and check by hand, and it is the literal reading of "head-to-head record among the tied teams".
- **Circular results** (A beat B, B beat C, C beat A, all on equal points) give each team the same head-to-head points, so goal difference decides.

### 5.6 Coin toss

A coin toss is held by the Intramural Coordinator. `standings` never performs, simulates or invents it. Teams still level after criterion 5 share a position as described in Section 4.

---

## 6. Errors and exit codes

| Exit | Meaning |
|---|---|
| 0 | Success. The table is on stdout. |
| 1 | The results file was read but its contents are invalid. |
| 2 | Invalid command line: missing, extra or unknown arguments, or an invalid `--as-of` value. |
| 3 | The results file cannot be read: it does not exist, is a directory, cannot be opened, or is not valid UTF-8. |

Checks happen in this order, and the first failure decides the exit code:

1. Command-line arguments (exit 2).
2. The `--as-of` value (exit 2). This is checked before the file is opened, so a bad date is reported even when the file is missing.
3. Opening and decoding the file (exit 3).
4. The file's contents, line by line from the top (exit 1). Only the first invalid line is reported.

Content errors (exit 1), each reported with `line N: `:

| Failure | Message starts with |
|---|---|
| File is empty or has only blank lines | `line 1: missing header` |
| First non-blank line is not the exact header | `line N: expected header` |
| Wrong number of fields | `line N: expected 6 fields, got K` |
| Goals not digits only (for example `-1`, `1.5`, `x`) | `line N: invalid home_goals` / `invalid away_goals` |
| Played match with a missing score | `line N: a played match needs two non-negative whole-number scores` |
| Forfeit that also has a score | `line N: a forfeit must not also have a score` |
| `forfeit_by` not empty, `home` or `away` | `line N: forfeit_by must be 'home' or 'away'` |
| Date not `YYYY-MM-DD` (for example `20670101`, `2067-6-1`, `2067-W01-1`) | `line N: invalid date ... expected YYYY-MM-DD` |
| Date in the right shape but not a real day (for example `2067-02-30`) | `line N: invalid date ... not a real calendar date` |
| Home or away name blank after trimming | `line N: home team name is missing or blank` (or `away`) |
| Team playing itself | `line N: team 'X' cannot play itself` |
| Broken CSV quoting (for example an unclosed quote) | `line N: malformed CSV` |

`--as-of` errors (exit 2) use the same date rules: `invalid --as-of date '<value>': expected YYYY-MM-DD` or `...: not a real calendar date`.

---

## 7. Edge cases

Each case has at least one test. Test names are in `tests/`.

| # | Case | Required behaviour | Test |
|---|---|---|---|
| E1 | `TEST` vs `test` | Different teams | `test_team_names_are_case_sensitive` |
| E2 | `"  Test  "` and `Test` | Same team, printed `Test` | `test_leading_and_trailing_whitespace_is_trimmed` |
| E3 | `Test Test` vs `Test  Test` | Different teams | `test_internal_whitespace_is_preserved` |
| E4 | Whitespace-only team name | Exit 1 | `test_whitespace_only_team_name_is_rejected`, CLI blank-name case |
| E5 | Empty or non-text team name | Rejected | `test_empty_or_non_string_team_name_is_rejected` |
| E6 | Match after `--as-of` | Ignored | `test_match_after_as_of_date_is_excluded` |
| E7 | Future match with a new team | Team does not appear | `test_future_matches_do_not_change_earlier_standings` |
| E8 | Match on the `--as-of` date | Counted | `test_match_on_as_of_date_is_included` |
| E9 | Invalid line dated after `--as-of` | Still exit 1 | `test_invalid_record_after_as_of_is_still_rejected`, `test_invalid_line_after_as_of_still_exits_1` |
| E10 | Forfeit points | 3 and a win to opponent, 0 and a loss to forfeiter | `test_forfeit_awards_three_points_to_opponent` |
| E11 | Forfeit goals | 0-0 for both teams | `test_forfeit_full_rows_for_both_teams` |
| E12 | Forfeit that also has a score | Exit 1 | `test_forfeit_with_a_score_is_rejected`, CLI case |
| E13 | Team plays itself | Exit 1 | `test_team_cannot_play_itself` |
| E14 | Impossible date (`2067-02-30`) | Exit 1 | `test_invalid_match_date_is_rejected` |
| E15 | Non-standard ISO date (`20670101`, `2067-W01-1`) | Exit 1, or exit 2 for `--as-of` | `test_invalid_match_date_is_rejected`, `test_invalid_as_of_date_is_rejected` |
| E16 | Goals `-1`, `1.5`, `x`, boolean | Rejected | `test_invalid_scores_are_rejected`, `test_boolean_goals_are_rejected` |
| E17 | Same teams meet more than once, including same date | All meetings count | `test_repeat_fixtures_all_count` |
| E18 | Head-to-head separates two teams on equal points | Head-to-head winner ranks higher | `test_head_to_head_breaks_equal_points_tie` |
| E19 | Three or more teams tied | Head-to-head uses only matches inside the group | `test_multi_team_head_to_head` |
| E20 | Circular head-to-head | Falls to goal difference | `test_circular_head_to_head_falls_through_to_goal_difference` |
| E21 | Head-to-head leaves a subgroup level | No re-comparison inside the subgroup | `test_head_to_head_is_not_reapplied_to_a_subgroup` |
| E22 | Tied teams never met | Head-to-head 0 each | `test_head_to_head_between_teams_that_never_met_is_zero` |
| E23 | Goal difference / goals scored / forfeits decide | Applied in that order | `test_goal_difference_breaks_tie`, `test_goals_scored_breaks_tie`, `test_fewer_forfeits_breaks_final_statistical_tie` |
| E24 | All five criteria equal | Shared position, name order, next rank skipped | `test_fully_tied_teams_share_position`, `test_rank_is_skipped_after_tie`, `test_tied_teams_listed_in_name_order_regardless_of_input_order` |
| E25 | Header-only file, or every match after `--as-of` | Header row only, exit 0 | `test_header_only_file_prints_header_row_only`, `test_all_matches_after_as_of_prints_header_row_only` |
| E26 | Empty file | Exit 1, `missing header` | CLI `test_invalid_file_contents_exit_1` |
| E27 | Team name containing a comma (quoted) | Accepted, printed unquoted | `test_exact_table_output` |
| E28 | Blank lines, byte-order mark, padded fields, `\r\n` line endings | Accepted | `test_blank_lines_bom_and_padded_fields_are_accepted`, `test_windows_line_endings_are_accepted` |
| E29 | Several invalid lines | Only the first is reported | `test_first_error_in_file_order_is_reported` |
| E30 | Missing file, directory, non-UTF-8 file | Exit 3 | `test_missing_file_exits_3`, `test_directory_exits_3`, `test_non_utf8_file_exits_3` |
| E31 | Bad `--as-of` and missing file together | Exit 2 | `test_invalid_as_of_exits_2_before_reading_file` |
| E32 | Missing or extra arguments | Usage on stderr, exit 2 | `test_bad_arguments_exit_2_with_usage` |
| E33 | Team that stops playing mid-season | Its past results still count for everyone | `test_team_that_stops_playing_keeps_its_results` |

---

## 8. Required properties

For any valid matches `R` dated on or before `d`, and any valid matches `F` dated strictly after `d` (which may involve teams from `R` or new teams):

```text
standings(R + F, d) == standings(R, d)
```

The whole output must be identical: rows, statistics, positions, order and the set of teams.

For any reordering `R'` of the lines of `R`, the output for `R'` equals the output for `R`.

---

## 9. Non-goals

- **Team withdrawal.** The file has no way to mark a team as withdrawn. Matches already played against a team that stops appearing still count for everyone, and that team stays in the table.
- **Running the coin toss.** The tool reports the tie; the Coordinator resolves it.
- Multiple divisions, fixtures or scheduling, player statistics, promotion or relegation.
- Any input format other than Section 2 (no JSON, no other delimiters, no stdin).
- Output formats other than the table in Section 4 (no CSV or JSON output).
- Aligning columns for wide characters (East Asian scripts, emoji): width is counted in code points, so such names may misalign columns.
- Reporting more than one error per run.
