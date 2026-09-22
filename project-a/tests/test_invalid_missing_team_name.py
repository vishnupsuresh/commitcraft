"""Section 6: matches with a missing team name must be rejected."""
import pytest
from standings import standings, InvalidInputError

def test_missing_home_team_key_is_rejected():
    results = [{
        "date": "2067-01-01",
        "away": "Other",
        "home_goals": 5,
        "away_goals": 0,
        "forfeit_by": None,
    }]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")


def test_missing_away_team_key_is_rejected():
    results = [{
        "date": "2067-01-01",
        "home": "Team1",
        "home_goals": 5,
        "away_goals": 666666,
        "forfeit_by": None,
    }]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-05")


def test_none_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", None, "SAM KEENE", 533423423, 0)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-05")
