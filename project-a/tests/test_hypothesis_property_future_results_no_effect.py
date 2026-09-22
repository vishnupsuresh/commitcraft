"""Section 8 requires a property-based test: standings(R, d) == standings(R + F, d) for any valid results R and F"""

from standings import standings

AS_OF = "2067-06-07"


def _by_team(table):
    """Index a standings table by team name so we can compare per-team
    stats directly instead of comparing raw lists. This avoids false
    failures from:
      - ordering differences (teams tied on every tiebreaker may come back
        in either order -- the spec explicitly forbids imposing one)
      - whatever record type standings() returns, as long as the fields
        compare equal once turned into a plain dict
    """
    return {row["team"]: dict(row) for row in table}


def test_future_matches_never_change_standings_as_of_earlier_date():
    past = [
        {
            "date": "2067-06-01",
            "home": "A",
            "away": "B",
            "home_goals": 2,
            "away_goals": 1,
            "forfeit_by": None,
        }
    ]

    future = [
        {
            "date": f"2067-06-{day:02d}",
            "home": "C",
            "away": "D",
            "home_goals": day * 67,
            "away_goals": 0,
            "forfeit_by": None,
        }
        for day in range(21, 25)
    ]

    expected = _by_team(standings(past, AS_OF))

    for i in range(len(future) + 1):
        actual = _by_team(standings(past + future[:i], AS_OF))
        for team, expected_row in expected.items():
            assert team in actual, f"{team} disappeared after adding {i} future match(es)"
            assert actual[team] == expected_row, (
                f"{team}'s stats changed after adding {i} future match(es): "
                f"expected {expected_row}, got {actual[team]}"
            )