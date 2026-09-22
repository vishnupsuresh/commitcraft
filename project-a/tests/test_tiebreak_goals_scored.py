"""Section 5.4: when points and goal difference are level, the total goals scored breaks the tie."""
from standings import standings


def test_goals_scored_breaks_tie_when_points_and_goaldiff_are_level(make_match):
    # Team1 wins 5-2 (GD +3, 5 scored); Team2 wins 3-0 (GD +3, 3 scored). Hence they tie on the first 3 metrics
    results = [
        make_match("2067-01-01", "Team1", "Other", 5, 2),
        make_match("2067-01-02", "Team2", "Other2", 3, 0),
    ]
    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"]
    assert team1["goal_difference"] == team2["goal_difference"]
    assert team1["goals_for"] > team2["goals_for"]
    assert team1["position"] < team2["position"]