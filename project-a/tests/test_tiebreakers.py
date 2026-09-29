from standings import standings


def test_total_points_rank_first(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 2, 0),
        make_match("2067-01-02", "Team3", "Team4", 1, 1),
    ]

    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")

    assert team1["points"] == 3
    assert team1["position"] == 1


def test_head_to_head_breaks_equal_points_tie(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 2, 0),
        make_match("2067-01-02", "Team2", "Other", 3, 0),
        make_match("2067-01-03", "Other", "Team1", 1, 0),
        make_match("2067-01-04", "Other", "Extra", 1, 0),
    ]

    table = standings(results, "2067-01-05")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"]
    assert team1["position"] < team2["position"]


def test_multi_team_head_to_head(make_match):
    results = [
        make_match("2067-01-01", "W", "X", 2, 0),
        make_match("2067-01-02", "W", "Y", 2, 0),
        make_match("2067-01-03", "X", "Y", 2, 0),
        make_match("2067-01-04", "Y", "Z", 2, 0),
        make_match("2067-01-05", "Y", "Z", 2, 0),
        make_match("2067-01-06", "X", "Z", 2, 0),
        make_match("2067-01-07", "X", "Z", 0, 2),
        make_match("2067-01-08", "W", "Z", 0, 2),
        make_match("2067-01-09", "W", "Z", 0, 2),
    ]

    table = standings(results, "2067-01-10")

    w = next(row for row in table if row["team"] == "W")
    x = next(row for row in table if row["team"] == "X")
    y = next(row for row in table if row["team"] == "Y")

    assert w["points"] == x["points"] == y["points"] == 6
    assert w["position"] < x["position"] < y["position"]


def test_goal_difference_breaks_tie(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 5, 0),
        make_match("2067-01-02", "Team2", "Other2", 1, 0),
    ]

    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"]
    assert team1["goal_difference"] > team2["goal_difference"]
    assert team1["position"] < team2["position"]


def test_goals_scored_breaks_tie(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 5, 2),
        make_match("2067-01-02", "Team2", "Other2", 3, 0),
    ]

    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"]
    assert team1["goal_difference"] == team2["goal_difference"]
    assert team1["goals_for"] > team2["goals_for"]
    assert team1["position"] < team2["position"]


def test_fewer_forfeits_breaks_final_statistical_tie(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 2, 0),
        make_match("2067-01-02", "Team2", "Other2", 2, 0),
        make_match(
            "2067-01-03",
            "Team2",
            "Other3",
            forfeit_by="home",
        ),
    ]

    table = standings(results, "2067-01-04")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == team2["points"]
    assert team1["position"] < team2["position"]


def _order(table):
    return [(r["position"], r["team"]) for r in table]


def test_circular_head_to_head_falls_through_to_goal_difference(make_match):
    # A beat B, B beat C, C beat A: each has 3 head-to-head points, so goal
    # difference decides (B +2, A 0, C -2).
    results = [
        make_match("2067-01-01", "A", "B", 1, 0),
        make_match("2067-01-02", "B", "C", 3, 0),
        make_match("2067-01-03", "C", "A", 1, 0),
    ]

    assert _order(standings(results, "2067-01-04")) == [(1, "B"), (2, "A"), (3, "C")]


def test_head_to_head_is_not_reapplied_to_a_subgroup(make_match):
    # A, B, C tie on 6 points. Head-to-head over the whole group: A 6, B 3, C 3.
    # A is first. B and C are NOT re-compared on their single meeting (C won);
    # they go to goal difference, where B (+1) beats C (0).
    results = [
        make_match("2067-01-01", "A", "C", 1, 0),
        make_match("2067-01-02", "A", "B", 0, 1),
        make_match("2067-01-03", "B", "D", 1, 0),
        make_match("2067-01-04", "A", "C", 1, 0),
        make_match("2067-01-05", "C", "D", 1, 0),
        make_match("2067-01-06", "C", "B", 2, 1),
    ]

    assert _order(standings(results, "2067-01-07")) == [
        (1, "A"), (2, "B"), (3, "C"), (4, "D")]


def test_head_to_head_between_teams_that_never_met_is_zero(make_match):
    # Tied teams that never played each other score 0 head-to-head; goal difference decides.
    results = [
        make_match("2067-01-01", "Team1", "X", 3, 0),
        make_match("2067-01-02", "Team2", "Y", 1, 0),
    ]

    assert _order(standings(results, "2067-01-03"))[:2] == [(1, "Team1"), (2, "Team2")]
