"""Sections 6 and 7: an invalid `--as-of` date must be rejected."""

import pytest
from standings import standings, InvalidInputError

def test_invalid_as_of_date_is_rejected(make_match):
    bad_as_of_dates = [
        "2067-13-01",
        "2067-02-30",
        "2067-00-05",
        "2025-02-29", # not a leap year again
        "07-06-2067",
        "2067/06/07",
        "2067-6-7",
        "not-a-date",
        "",
        None,
    ]

    results = [make_match("2325-03-03", "Team1", "Team2", 1, 0)]

    for bad_as_of in bad_as_of_dates:
        with pytest.raises(InvalidInputError): standings(results, bad_as_of)