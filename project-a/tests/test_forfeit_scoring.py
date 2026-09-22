"""Section 7: a forfeit awards 3 points to the opponent and 0 to the forfeiting team"""
from standings import standings

def test_away_forfeit(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", forfeit_by="away")]
    table = standings(results, "2067-01-02")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["wins"] == 1
    assert team1["points"] == 3
    assert team2["losses"] == 1
    assert team2["points"] == 0

def test_home_forfeit(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", forfeit_by="home")]
    table = standings(results, "2067-01-02")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team2["wins"] == 1
    assert team2["points"] == 3
    assert team1["losses"] == 1
    assert team1["points"] == 0
