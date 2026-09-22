"""Sections 6 and 7: an invalid calendar date on a match must be
rejected as invalid input."""
import pytest
from standings import standings, InvalidInputError

def test_invalid_match_date_is_rejected(make_match):
    bad_dates = [
        "2067-13-01",
        "2067-02-30",
        "2067-00-05",
        "2067-06-31",
        "2025-02-29", # not a leap year lol
        "07-06-2067",
        "2067/06/07",
        "2067-6-7",
        "not-a-date",
        "",
        None,
    ]
    for bad_date in bad_dates:
        results = [make_match(bad_date, "Team1", "Team2", 1, 0)]
        with pytest.raises(InvalidInputError): standings(results, "2140-06-07")