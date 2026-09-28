import pytest
from standings import standings, InvalidInputError


def test_missing_team_name_is_rejected():
    results = [
        {
            "date": "2067-01-01",
            "away": "Team2",
            "home_goals": 1,
            "away_goals": 0,
            "forfeit_by": None,
        }
    ]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-02")


def test_team_cannot_play_itself(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team1", 2, 2)
    ]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-02")


def test_malformed_match_record_is_rejected():
    results = ["this is not a match record"]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-02")


@pytest.mark.parametrize(
    "home_goals, away_goals",
    [
        (-1, 0),
        (1, -1),
        ("two", 0),
        (1.5, 0),
        (None, None),
    ],
)
def test_invalid_scores_are_rejected(
    make_match,
    home_goals,
    away_goals,
):
    results = [
        make_match(
            "2067-01-01",
            "Team1",
            "Team2",
            home_goals,
            away_goals,
        )
    ]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-02")


def test_invalid_forfeit_value_is_rejected(make_match):
    results = [
        make_match(
            "2067-01-01",
            "Team1",
            "Team2",
            forfeit_by="invalid",
        )
    ]

    with pytest.raises(InvalidInputError):
        standings(results, "2067-01-02")
