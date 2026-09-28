from hypothesis import given, strategies as st
from standings import standings

AS_OF = "2067-06-07"


def _by_team(table):
    return {row["team"]: dict(row) for row in table}


@given(
    home_goals=st.integers(min_value=0, max_value=100),
    away_goals=st.integers(min_value=0, max_value=100),
    future_day=st.integers(min_value=8, max_value=28),
)
def test_future_matches_never_change_standings_as_of_earlier_date(
    home_goals,
    away_goals,
    future_day,
):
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
            "date": f"2067-06-{future_day:02d}",
            "home": "C",
            "away": "D",
            "home_goals": home_goals,
            "away_goals": away_goals,
            "forfeit_by": None,
        }
    ]

    expected = _by_team(standings(past, AS_OF))
    actual = _by_team(standings(past + future, AS_OF))

    assert actual == expected
