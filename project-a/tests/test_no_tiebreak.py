"""Section 5.1: teams are ranked by total points first."""
from standings import standings
def test_higher_points_ranks_first(make_match):
    results = [
        make_match("2067-06-07", "Team1", "Team2", 88, 44),# Team1 Win: 3 pts to Team 1
        make_match("2067-06-08", "Team3", "Team4", 44, 44),# Draw: 1 pt each
    ]
    table = standings(results, "2067-06-09")
    ordered = sorted(table, key=lambda r: r["position"])

    assert ordered[0]["team"] == "Team1"
    assert ordered[0]["points"] == 3
    assert ordered[0]["position"] == 1