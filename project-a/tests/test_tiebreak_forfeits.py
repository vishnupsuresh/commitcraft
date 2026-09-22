"""Section 5.5 / Section 7: when all earlier tiebreakers are level, the team with fewer forfeits ranks higher."""
from standings import standings



def test_fewer_forfeits_ranks_higher_on_tiebreak_5(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 2, 0),
        make_match("2067-01-02", "Team2", "Other2", 2, 0),
        make_match("2067-01-03", "Team2", "Other3", forfeit_by="home"),
    ]
    table = standings(results, "2067-01-04")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"] == 3
    assert team1["goal_difference"] == team2["goal_difference"] == 2
    assert team1["goals_for"] == team2["goals_for"] == 2
    assert team1["position"] < team2["position"]
