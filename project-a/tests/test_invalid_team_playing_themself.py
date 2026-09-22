"""Sections 6 and 7: a team playing itself must be rejected."""
import pytest
from standings import standings, InvalidInputError

def test_team_playing_themself_is_rejected(make_match):
    results = [make_match("2067-01-01", "Team1", "Team1", 2, 2)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-02")


def test_team_playing_itself_after_trimming_is_rejected(make_match):
    # this is still a team playing itself because the trimming of whitespace at start/end lol
    results = [make_match("2067-01-01", "Team1", " Team1 ", 2, 2)]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-02")


def test_team_forfeiting_against_itself_is_rejected(make_match):
    # stupid thing to test but just in case
    results = [make_match("2067-01-01", "Team1", "Team1", forfeit_by="away")]
    with pytest.raises(InvalidInputError): standings(results, "2067-01-02")
