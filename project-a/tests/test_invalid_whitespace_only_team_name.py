"""Sections 6 and 7: a whitespace-only (or empty) team name is invalid input"""
import pytest
from standings import standings, InvalidInputError

def test_whitespace_only_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", "  ", "Other", 1, 0)]

    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")

def test_whitespace_only_away_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", "Other", "   ", 1, 0)]

    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")

def test_empty_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", "", "Other", 1, 0)]

    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")

def test_tab_and_newline_only_team_name_is_rejected(make_match):
    results = [make_match("2067-01-01", "\t\n ", "Other", 1, 0)]

    with pytest.raises(InvalidInputError): standings(results, "2067-01-01")