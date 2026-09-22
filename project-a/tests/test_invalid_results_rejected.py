"""Section 6: invalid / stupid results (scores) must be rejected."""
import pytest
from standings import standings, InvalidInputError

def test_negative_goals_are_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", -5, 0)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-05")


def test_negative_away_goals_are_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", 1, -5)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-06")


def test_non_integer_goals_are_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", "two", 0)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-07")


def test_fractional_goals_are_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", 1.5, 0)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-08")


def test_missing_result_with_no_forfeit_is_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", None, None)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-09")


def test_forfeit_by_unrecognized_value_is_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", forfeit_by="sam keene")]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-10")
