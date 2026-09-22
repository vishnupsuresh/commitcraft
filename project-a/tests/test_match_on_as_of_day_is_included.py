"""Section 7: a match exactly on the `--as-of` date must be included in results"""
from standings import standings

def test_match_exactly_on_as_of_date_is_included(make_match):
    results = [make_match("2067-06-07", "Team1", "Team2", 1, 0)]
    table = standings(results, "2067-06-07")

    team1 = next(row for row in table if row["team"] == "Team1")
    assert team1["played"] == 1
    assert team1["wins"] == 1
    assert team1["points"] == 3