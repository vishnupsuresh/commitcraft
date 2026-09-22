"""Section 7: `Test Test` vs `Test  Test` (different internal whitespace) must be treated as different teams."""
from standings import standings


def test_internal_whitespace_separate_teams(make_match):
    results = [
        make_match("2067-01-01", "Test Test", "Other", 1, 0),
        make_match("2067-01-02", "Test  Test", "Other", 0, 1),
    ]

    table = standings(results, "2067-01-03")
    teams = {row["team"] for row in table}

    assert "Test Test" in teams
    assert "Test  Test" in teams
    assert len(teams) == 3

    single_space = next(row for row in table if row["team"] == "Test Test")
    double_space = next(row for row in table if row["team"] == "Test  Test")
    assert single_space["played"] == 1
    assert double_space["played"] == 1