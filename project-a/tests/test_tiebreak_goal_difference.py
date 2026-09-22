"""Section 5.3: when points and head-to-head are level, goal difference breaks the tie."""
from standings import standings



def test_goal_difference_breaks_tie_when_head_to_head_is_empty(make_match):
    # Team1 and Team2 never play each other, they tie off points, and there is no head-to-head record to fall back on, thus goal difference must decide the order.
    results = [
        make_match("2067-01-01", "Team1", "Other", 15, 10), # GD +5
        make_match("2067-01-02", "Team2", "Other2", 1, 0), # GD +1
    ]
    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"] == 3
    assert team1["goal_difference"] > team2["goal_difference"]
    assert team1["position"] < team2["position"]