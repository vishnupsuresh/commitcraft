"""Section 7: a match after the `--as-of` date must be excluded"""
from standings import standings


def test_match_after_as_of_date_is_excluded(make_match):
    results = [make_match("2067-06-08", "Team1", "Team2", 1, 0)]
    table = standings(results, "2067-06-07")

    for row in table:
        assert row["played"] == 0
        assert row["points"] == 0