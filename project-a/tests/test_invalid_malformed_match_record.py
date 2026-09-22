"""Section 6: any sort of malformed match records must be rejected."""
# could be combined with missing team name file but this is cleaner as it was stated in section 6 as separate conditions
import pytest
from standings import standings, InvalidInputError

def test_match_missing_date_key_is_rejected():
    results = [{
        "home": "Team1", "away": "Team2", "home_goals": 1, "away_goals": 0, "forfeit_by": None,
    }]
    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-01")


def test_match_with_non_string_team_is_rejected():
    results = [{
        "date": "2067-01-01",
        "home": ["Team1", "Team2"],
        "away": "Team3",
        "home_goals": 1,
        "away_goals": 0,
        "forfeit_by": None,
    }]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-02")


def test_match_record_that_is_not_a_mapping_is_rejected():
    results = ["this is not a match record"]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")


def test_results_argument_that_is_not_a_list_is_rejected():
    with pytest.raises(InvalidInputError): standings(None, "2067-01-01")