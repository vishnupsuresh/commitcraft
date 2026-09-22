"""Section 7: if the filtered result set is empty then every team must still be returned with all stats set to 0 and position set to 1."""
from standings import standings


def test_all_teams_returned_with_zero_stats_when_no_matches_count(make_match):
    results = [
        make_match("2067-07-07", "Team1", "Team2", 34, 1),
        make_match("2067-07-08", "Team3", "Team4", 0, 22),
    ]

    table = standings(results, "2001-01-01")

    assert {row["team"] for row in table} == {"Team1", "Team2", "Team3", "Team4"}
    for row in table:
        assert row["position"] == 1
        assert row["played"] == 0
        assert row["wins"] == 0
        assert row["draws"] == 0
        assert row["losses"] == 0
        assert row["goals_for"] == 0
        assert row["goals_against"] == 0
        assert row["goal_difference"] == 0
        assert row["points"] == 0


def test_no_matches_at_all_returns_an_empty_table():
    assert standings([], "2067-01-01") == []
