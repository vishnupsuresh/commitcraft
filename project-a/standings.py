#!/usr/bin/env python3
"""
standings: intramural league table (Project A, option A1). Behaviour is defined by spec-v2.md.

Flow: main() -> load_results() [CSV text -> match dicts] -> standings() [validate, score, rank]
      -> format_table() [ranked rows -> text on stdout].

Known limitations (see README "Weaknesses"):
- Head-to-head is O(teams x matches). Fine for a league; slow for tens of thousands of matches.
- Column widths use len(), so East Asian wide characters or emoji misalign the printed table.
- The whole file is read into memory before parsing.
"""
import argparse
import csv
import io
import re
import sys
from datetime import date

HEADER = ["date", "home", "away", "home_goals", "away_goals", "forfeit_by"]

# [0-9] instead of \d: \d also matches non-ASCII digits such as Arabic-Indic numerals.
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
GOALS_RE = re.compile(r"[0-9]+")

EXIT_OK, EXIT_DATA, EXIT_USAGE, EXIT_FILE = 0, 1, 2, 3

# (printed header, record field). Order here is the printed column order.
COLUMNS = [("Pos", "position"), ("Team", "team"), ("P", "played"), ("W", "wins"),
           ("D", "draws"), ("L", "losses"), ("GF", "goals_for"), ("GA", "goals_against"),
           ("GD", "goal_difference"), ("Pts", "points")]


class InvalidInputError(Exception):
    """Any input that spec-v2 section 6 says must be rejected."""


def parse_date(value, what):
    """Strict YYYY-MM-DD. The regex runs first because date.fromisoformat on Python 3.11+
    also accepts '20670101' and '2067-W01-1', which the spec rejects."""
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        raise InvalidInputError(f"invalid {what} {value!r}: expected YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidInputError(f"invalid {what} {value!r}: not a real calendar date") from None


def is_goal_count(value):
    # type() rather than isinstance(): bool is a subclass of int, so isinstance(True, int)
    # is True and True would silently count as 1 goal.
    return type(value) is int and value >= 0


def validate_match(match):
    """Check one match record and return a normalised copy (trimmed names, date object)."""
    if not isinstance(match, dict):
        raise InvalidInputError("match record must be a dictionary")
    for key in ("date", "home", "away"):
        if key not in match:
            raise InvalidInputError(f"missing field {key!r}")
    match_date = parse_date(match["date"], "date")

    names = []
    for side in ("home", "away"):
        name = match[side]
        if not isinstance(name, str) or not name.strip():
            raise InvalidInputError(f"{side} team name is missing or blank")
        names.append(name.strip())  # trim ends only; case and internal spaces are kept
    home, away = names
    if home == away:
        raise InvalidInputError(f"team {home!r} cannot play itself")

    forfeit_by = match.get("forfeit_by")
    hg, ag = match.get("home_goals"), match.get("away_goals")
    if forfeit_by is not None:
        if forfeit_by not in ("home", "away"):
            raise InvalidInputError(f"forfeit_by must be 'home' or 'away', got {forfeit_by!r}")
        # Decision (spec-v2 6): a forfeit with a score is contradictory, so reject it
        # instead of guessing which part the data-entry person meant.
        if hg is not None or ag is not None:
            raise InvalidInputError("a forfeit must not also have a score")
    elif not (is_goal_count(hg) and is_goal_count(ag)):
        raise InvalidInputError("a played match needs two non-negative whole-number scores")

    return {"date": match_date, "home": home, "away": away,
            "home_goals": hg, "away_goals": ag, "forfeit_by": forfeit_by}


def match_points(m):
    """(home points, away points) for one match. Shared by the table and head-to-head,
    so both always score a match the same way."""
    if m["forfeit_by"] == "home":
        return 0, 3
    if m["forfeit_by"] == "away":
        return 3, 0
    if m["home_goals"] > m["away_goals"]:
        return 3, 0
    if m["home_goals"] < m["away_goals"]:
        return 0, 3
    return 1, 1


def standings(results, as_of):
    """Validate every record, keep matches on or before as_of, return ranked rows."""
    if not isinstance(results, list):
        raise InvalidInputError("results must be a list of match records")
    as_of_date = parse_date(as_of, "--as-of date")

    # Every record is validated, including future ones: a bad line is bad on any date.
    counted = [m for m in map(validate_match, results) if m["date"] <= as_of_date]

    # A dict keyed by team gives O(1) lookup per match. Teams appear only if they
    # played on or before as_of, so future matches cannot add teams (spec-v2 E7).
    stats = {}
    for m in counted:
        hp, ap = match_points(m)
        # Forfeits count as 0-0 for goal totals (spec-v2 3).
        hg, ag = (0, 0) if m["forfeit_by"] else (m["home_goals"], m["away_goals"])
        for team, pts, gf, ga, forfeited in ((m["home"], hp, hg, ag, m["forfeit_by"] == "home"),
                                             (m["away"], ap, ag, hg, m["forfeit_by"] == "away")):
            s = stats.setdefault(team, dict.fromkeys(
                ("played", "wins", "draws", "losses", "goals_for", "goals_against",
                 "points", "forfeits"), 0))
            s["played"] += 1
            s["wins"] += pts == 3
            s["draws"] += pts == 1
            s["losses"] += pts == 0
            s["goals_for"] += gf
            s["goals_against"] += ga
            s["points"] += pts
            s["forfeits"] += forfeited

    # Head-to-head group = every team on the same total points. It is computed once for
    # that whole group and never recomputed for a smaller subgroup (spec-v2 5.2).
    by_points = {}
    for team, s in stats.items():
        by_points.setdefault(s["points"], set()).add(team)

    def h2h(team):
        group = by_points[stats[team]["points"]]
        total = 0
        for m in counted:
            if m["home"] in group and m["away"] in group:
                hp, ap = match_points(m)
                total += hp if m["home"] == team else ap if m["away"] == team else 0
        return total

    # One tuple per team compared left to right = the tiebreakers applied in strict order:
    # a later field is only looked at when every earlier field is equal.
    key = {t: (s["points"], h2h(t), s["goals_for"] - s["goals_against"], s["goals_for"],
               -s["forfeits"]) for t, s in stats.items()}

    # Sort names first, then by key. Python's sort is stable (also with reverse=True), so
    # teams with equal keys (coin toss pending) stay in code-point name order: a fixed
    # display order, not a ranking.
    order = sorted(sorted(stats), key=key.get, reverse=True)

    table = []
    for i, team in enumerate(order):
        tied = i > 0 and key[team] == key[order[i - 1]]
        s = stats[team]
        table.append({
            "position": table[-1]["position"] if tied else i + 1,  # 1, 1, 3 style
            "team": team,
            "played": s["played"], "wins": s["wins"], "draws": s["draws"],
            "losses": s["losses"], "goals_for": s["goals_for"],
            "goals_against": s["goals_against"],
            "goal_difference": s["goals_for"] - s["goals_against"],
            "points": s["points"],
        })
    return table


def parse_results(text):
    """CSV text -> list of match dicts. Errors carry the physical line number."""
    reader = csv.reader(io.StringIO(text), strict=True)
    records = []
    header_seen = False
    try:
        for row in reader:
            line = reader.line_num
            if not row or all(not field.strip() for field in row):
                continue  # blank lines are allowed anywhere
            fields = [field.strip() for field in row]
            if not header_seen:
                if fields != HEADER:
                    raise InvalidInputError(f"line {line}: expected header '{','.join(HEADER)}'")
                header_seen = True
                continue
            if len(fields) != len(HEADER):
                raise InvalidInputError(f"line {line}: expected 6 fields, got {len(fields)}")
            record = dict(zip(HEADER, fields))
            for side in ("home_goals", "away_goals"):
                raw = record[side]
                if raw and not GOALS_RE.fullmatch(raw):
                    raise InvalidInputError(f"line {line}: invalid {side} {raw!r}")
                record[side] = int(raw) if raw else None
            record["forfeit_by"] = record["forfeit_by"] or None
            try:
                validate_match(record)  # check here so errors come out in file order
            except InvalidInputError as e:
                raise InvalidInputError(f"line {line}: {e}") from None
            records.append(record)
    except csv.Error as e:  # e.g. an unclosed quote
        raise InvalidInputError(f"line {reader.line_num}: malformed CSV ({e})") from None
    if not header_seen:
        raise InvalidInputError("line 1: missing header")
    return records


def load_results(path):
    # utf-8-sig silently drops a byte-order mark that Excel adds to exported CSVs.
    with open(path, encoding="utf-8-sig", newline="") as f:
        return parse_results(f.read())


def format_table(table):
    """Fixed-width table: Team left-aligned, every other column right-aligned,
    columns separated by two spaces, no trailing spaces."""
    def cell(field, value):
        if field == "goal_difference" and value != 0:
            return f"{value:+d}"  # +3 / -2, but plain 0
        return str(value)

    rows = [[h for h, _ in COLUMNS]] + [[cell(f, r[f]) for _, f in COLUMNS] for r in table]
    widths = [max(len(r[c]) for r in rows) for c in range(len(COLUMNS))]
    lines = []
    for r in rows:
        parts = [r[c].ljust(widths[c]) if COLUMNS[c][1] == "team" else r[c].rjust(widths[c])
                 for c in range(len(COLUMNS))]
        lines.append("  ".join(parts))
    return "\n".join(lines) + "\n"


def fail(message, code):
    print(f"standings: error: {message}", file=sys.stderr)
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(prog="standings",
                                     description="Print the intramural league table.")
    parser.add_argument("results_file", help="CSV results file (see spec-v2.md section 2)")
    parser.add_argument("--as-of", required=True, metavar="YYYY-MM-DD",
                        help="count only matches on or before this date")
    args = parser.parse_args(argv)  # bad or missing arguments: usage on stderr, exit 2

    # Checked before the file is opened, so a bad date is reported even if the file is missing.
    try:
        parse_date(args.as_of, "--as-of date")
    except InvalidInputError as e:
        return fail(str(e), EXIT_USAGE)

    try:
        records = load_results(args.results_file)
    except InvalidInputError as e:
        return fail(str(e), EXIT_DATA)
    except UnicodeDecodeError:
        return fail(f"cannot read {args.results_file!r}: not valid UTF-8", EXIT_FILE)
    except OSError as e:
        return fail(f"cannot read {args.results_file!r}: {e.strerror or e}", EXIT_FILE)

    sys.stdout.write(format_table(standings(records, args.as_of)))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
