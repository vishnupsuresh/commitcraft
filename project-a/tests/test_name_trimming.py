"""Section 7: `leading/trailing whitespace trimmed, internal whitespace preserved"""
from standings import standings

def test_leading_and_trailing_whitespace_is_trimmed(make_match):
    results = [
        make_match("2067-01-01", "  Test  ", "Other", 1, 0),
        make_match("2067-01-02", "Test", "Other", 2, 2),
    ]
    table = standings(results, "2067-01-03")
    teams = {row["team"] for row in table}
    assert "Test" in teams
    assert "  Test  " not in teams
    assert teams == {"Test", "Other"}

    test_row = next(row for row in table if row["team"] == "Test")
    assert test_row["played"] == 2
    assert test_row["wins"] == 1
    assert test_row["draws"] == 1


def test_whitespace_variants_all_merge(make_match):
    results = [
        make_match("2067-01-01", " Test", "Other", 1, 0),
        make_match("2067-01-02", "Test ", "Other", 1, 0),
        make_match("2067-01-03", "Test", "Other", 1, 0),
    ]

    table = standings(results, "2067-01-04")
    teams = {row["team"] for row in table}

    assert teams == {"Test", "Other"}
    test_row = next(row for row in table if row["team"] == "Test")
    assert test_row["wins"] == 3
