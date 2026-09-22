"""test Section 4: the shape and ordering of returned per-team records is exactly as the spec defined"""
from standings import standings


def test_record_has_exactly_the_specified_fields_in_order(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", 2, 1)]
    table = standings(results, "2067-01-02")

    expected_fields = [
        "position", "team", "played", "wins", "draws", "losses",
        "goals_for", "goals_against", "goal_difference", "points",
    ]

    assert len(table) == 2
    for row in table:
        assert list(row.keys()) == expected_fields


def test_goal_difference_is_a_signed_int(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", 67, 70)]
    table = standings(results, "2067-01-02")

    team1 = next(r for r in table if r["team"] == "Team1")
    team2 = next(r for r in table if r["team"] == "Team2")

    assert team1["goal_difference"] == -3
    assert team2["goal_difference"] == 3


def test_position_starts_at_one(make_match):
    results = [make_match("2067-01-01", "Team1", "Team2", 67, 0)]
    table = standings(results, "2067-01-02")

    assert min(row["position"] for row in table) == 1


def test_team_field_preserves_trimmed_name_case_and_internal_whitespace(make_match):
    results = [make_match("2067-01-01", "  My  Team ", "Other", 67, 0)]
    table = standings(results, "2067-01-02")

    teams = {row["team"] for row in table}
    assert "My  Team" in teams
