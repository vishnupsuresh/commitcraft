import pytest
from standings import standings, InvalidInputError


def test_team_names_are_case_sensitive(make_match):
    results = [
        make_match("2067-01-01", "TEST", "Other", 2, 0),
        make_match("2067-01-02", "test", "Other", 0, 2),
    ]

    table = standings(results, "2067-01-03")
    teams = {row["team"] for row in table}

    assert "TEST" in teams
    assert "test" in teams


def test_leading_and_trailing_whitespace_is_trimmed(make_match):
    results = [
        make_match("2067-01-01", "  Test  ", "Other", 1, 0),
        make_match("2067-01-02", "Test", "Other", 2, 2),
    ]

    table = standings(results, "2067-01-03")
    teams = {row["team"] for row in table}

    assert teams == {"Test", "Other"}


def test_internal_whitespace_is_preserved(make_match):
    results = [
        make_match("2067-01-01", "Test Test", "Other", 1, 0),
        make_match("2067-01-02", "Test  Test", "Other", 0, 1),
    ]

    teams = {row["team"] for row in standings(results, "2067-01-03")}

    assert "Test Test" in teams
    assert "Test  Test" in teams


def test_whitespace_only_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", "   ", "Other", 1, 0)]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-01")
