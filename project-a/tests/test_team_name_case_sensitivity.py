"""Section 7: Capitalization changes how the team is treated."""
from standings import standings


def test_team_names_are_case_sensitive(make_match):
    results = [
        make_match("2067-01-01", "TEST", "Other", 2, 0),
        make_match("2067-01-02", "test", "Other", 0, 2),
    ]

    table = standings(results, "2067-01-03")
    teams = {row["team"] for row in table}

    assert "TEST" in teams
    assert "test" in teams
    assert len(teams) == 3

    test_upper = next(row for row in table if row["team"] == "TEST")
    test_lower = next(row for row in table if row["team"] == "test")

    assert test_upper["played"] == 1
    assert test_lower["played"] == 1
    assert test_upper["wins"] == 1
    assert test_lower["losses"] == 1
