# standings: intramural league table

Prints an intramural league table from a CSV of match results, as of a given date. Behaviour is defined in `spec-v2.md`.

## Requirements

Python 3.9 or newer. Tests need `pytest` and `hypothesis` (`pip install -r ../requirements.txt`).

## Usage

```text
./standings RESULTS_FILE --as-of YYYY-MM-DD
python3 standings.py RESULTS_FILE --as-of YYYY-MM-DD    # same thing
```

Example `results.csv`:

```text
date,home,away,home_goals,away_goals,forfeit_by
2067-01-01,Lions,Tigers,2,1,
2067-01-02,Bears,Lions,,,away
```

A played match fills both goal columns and leaves `forfeit_by` empty. A forfeit leaves both goal columns empty and puts `home` or `away` (the team that forfeited) in `forfeit_by`.

```text
$ ./standings results.csv --as-of 2067-01-31
Pos  Team    P  W  D  L  GF  GA  GD  Pts
  1  Bears   1  1  0  0   0   0   0    3
  2  Lions   2  1  0  1   2   1  +1    3
  3  Tigers  1  0  0  1   1   2  -1    0
```

Bears and Lions are level on points; Bears won their meeting (by forfeit), so head-to-head puts Bears first.

Exit codes: `0` success, `1` invalid file contents, `2` bad command line or `--as-of`, `3` file cannot be read. Errors go to stderr as `standings: error: ...`.

## Tiebreakers

Points, then head-to-head points among all teams on those points, then goal difference, goals scored, and fewest forfeits. Teams still level share a position; the tool does not simulate the coin toss.

## Tests

```text
cd project-a
pytest
```

- `test_cli.py`: exact stdout, stderr and exit codes through the command line.
- `test_future_results_property.py`: Hypothesis properties (future matches and line order never change the table).
- The other files test the `standings()` function by topic. Spec-v2 section 7 maps each edge case to its test.

## Code layout (`standings.py`)

| Function | Job |
|---|---|
| `main` | Parse arguments, map each failure to its exit code |
| `load_results` / `parse_results` | CSV file to match records, with line numbers in errors |
| `validate_match` | All per-record rules (dates, names, scores, forfeits) |
| `standings` | Filter by date, build stats, rank with tiebreakers |
| `match_points` | Points for one match; shared by the table and head-to-head |
| `format_table` | Ranked rows to fixed-width text |

`standings(results, as_of)` can also be called from Python with a list of dicts using the CSV's field names (goals as `int` or `None`). It raises `InvalidInputError` instead of exiting.

## Weaknesses and how to fix them

- **Head-to-head cost.** `h2h()` rescans every match for every team: O(teams x matches). Fine for a league. Fix if needed: precompute head-to-head points per points-group in one pass.
- **Wide characters.** Column widths use `len()`, so names with emoji or CJK characters misalign. Fix: measure with `unicodedata.east_asian_width` or the `wcwidth` package.
- **One error per run.** A file with many bad lines needs several runs to fix. Fix: collect all errors and print each, then exit 1 (the spec would need to change first).
- **Whole file in memory.** Fine for a season's results; not for huge files.
