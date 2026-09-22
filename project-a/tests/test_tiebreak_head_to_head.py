"""Section 5.2: when two teams are level on points, head-to-heard record breaks the tie"""
from standings import standings


def test_head_to_head_breaks_tie_on_equal_points(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 20, 0),# Team1 beats Team2
        make_match("2067-01-08", "Team2", "Other", 30, 0),# Team2 beats Other
        make_match("2067-01-15", "Team1", "Other", 0, 30),# Team1 loses to Other
    ]
    table = standings(results, "2067-01-20")
    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")
    assert team1["points"] == team2["points"] == 3
    assert team1["position"] < team2["position"]


def test_head_to_head_ignores_matches_against_other_opponents(make_match):
    # Team1's superior overall goal difference must NOT be used here
    results = [
        make_match("2067-01-01", "Team1", "Team2", 0, 1),# Team2 beats Team1
        make_match("2067-01-08", "Team1", "Other", 9, 0),# Team1 big win
        make_match("2067-01-15", "Team2", "Other2", 1, 0),# Team2 small win
    ]
    table = standings(results, "2067-01-20")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"] == 3
    assert team1["goal_difference"] > team2["goal_difference"]
    assert team2["position"] < team1["position"]
