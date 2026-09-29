from standings import standings


def test_fully_tied_teams_share_position(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 2, 0),
        make_match("2067-01-02", "Team2", "Other2", 2, 0),
    ]

    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["position"] == team2["position"]


def test_rank_is_skipped_after_tie(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 3, 0),
        make_match("2067-01-02", "Team2", "Other2", 3, 0),
        make_match("2067-01-03", "Team3", "Other3", 0, 0),
    ]

    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")
    team3 = next(row for row in table if row["team"] == "Team3")

    assert team1["position"] == team2["position"] == 1
    assert team3["position"] == 3


def test_output_has_required_fields(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 2, 1)
    ]

    table = standings(results, "2067-01-02")

    expected_fields = [
        "position",
        "team",
        "played",
        "wins",
        "draws",
        "losses",
        "goals_for",
        "goals_against",
        "goal_difference",
        "points",
    ]

    for row in table:
        assert list(row.keys()) == expected_fields


def test_goal_difference_is_goals_for_minus_against(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 2, 5)
    ]

    table = standings(results, "2067-01-02")

    team1 = next(row for row in table if row["team"] == "Team1")

    assert team1["goal_difference"] == -3


def test_tied_teams_listed_in_name_order_regardless_of_input_order(make_match):
    # Coin toss pending: same position, and a fixed display order by code point
    # ("Zed" < "alpha" because uppercase letters sort first).
    results = [
        make_match("2067-01-01", "alpha", "X", 1, 0),
        make_match("2067-01-02", "Zed", "Y", 1, 0),
    ]

    table = standings(results, "2067-01-03")

    assert [(r["position"], r["team"]) for r in table[:2]] == [(1, "Zed"), (1, "alpha")]
    assert standings(list(reversed(results)), "2067-01-03") == table
