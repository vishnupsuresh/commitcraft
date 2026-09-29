import pytest
from standings import standings, InvalidInputError


def test_match_on_as_of_date_is_included(make_match):
    results = [
        make_match("2067-06-07", "Team1", "Team2", 1, 0)
    ]

    table = standings(results, "2067-06-07")
    team1 = next(row for row in table if row["team"] == "Team1")

    assert team1["played"] == 1
    assert team1["points"] == 3


def test_match_after_as_of_date_is_excluded(make_match):
    results = [
        make_match("2067-06-08", "Team1", "Team2", 1, 0)
    ]

    table = standings(results, "2067-06-07")

    assert table == []


@pytest.mark.parametrize(
    "bad_date",
    [
        "2067-13-01",
        "2067-02-30",
        "07-06-2067",
        "not-a-date",
        "",
        None,
        "20670601",
        "2067-W01-1",
        "2067-6-1",
        "2067-06-01T00:00",
    ],
)
def test_invalid_match_date_is_rejected(make_match, bad_date):
    results = [
        make_match(bad_date, "Team1", "Team2", 1, 0)
    ]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-06-07")


@pytest.mark.parametrize(
    "bad_as_of",
    [
        "2067-13-01",
        "2067-02-30",
        "07-06-2067",
        "not-a-date",
        "",
        None,
        "20670607",
        "2067-W23-1",
    ],
)
def test_invalid_as_of_date_is_rejected(make_match, bad_as_of):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 1, 0)
    ]

    with pytest.raises(InvalidInputError):
        standings(results, bad_as_of)
