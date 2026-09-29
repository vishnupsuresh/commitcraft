from standings import standings


def test_win_draw_and_loss_scoring(make_match):
    results = [
        make_match("2067-01-01", "A", "B", 2, 0),
        make_match("2067-01-02", "A", "C", 1, 1),
    ]

    table = standings(results, "2067-01-03")

    a = next(row for row in table if row["team"] == "A")
    b = next(row for row in table if row["team"] == "B")
    c = next(row for row in table if row["team"] == "C")

    assert a["points"] == 4
    assert a["wins"] == 1
    assert a["draws"] == 1

    assert b["points"] == 0
    assert b["losses"] == 1

    assert c["points"] == 1
    assert c["draws"] == 1


def test_forfeit_awards_three_points_to_opponent(make_match):
    results = [
        make_match(
            "2067-01-01",
            "Team1",
            "Team2",
            forfeit_by="away",
        )
    ]

    table = standings(results, "2067-01-02")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["points"] == 3
    assert team1["wins"] == 1

    assert team2["points"] == 0
    assert team2["losses"] == 1

    # Forfeits count as 0-0 for goal statistics.
    assert team1["goals_for"] == 0
    assert team1["goals_against"] == 0


def test_forfeit_full_rows_for_both_teams(make_match):
    # Winner and forfeiting team both get 0-0 goals; only the forfeiter gets a forfeit.
    results = [make_match("2067-01-01", "Team1", "Team2", forfeit_by="home")]

    assert standings(results, "2067-01-02") == [
        {"position": 1, "team": "Team2", "played": 1, "wins": 1, "draws": 0, "losses": 0,
         "goals_for": 0, "goals_against": 0, "goal_difference": 0, "points": 3},
        {"position": 2, "team": "Team1", "played": 1, "wins": 0, "draws": 0, "losses": 1,
         "goals_for": 0, "goals_against": 0, "goal_difference": 0, "points": 0},
    ]


def test_repeat_fixtures_all_count(make_match):
    # Two teams may meet more than once, even on the same date; every match counts.
    results = [
        make_match("2067-01-01", "A", "B", 1, 0),
        make_match("2067-01-01", "B", "A", 1, 0),
        make_match("2067-01-05", "A", "B", 2, 2),
    ]

    a = next(r for r in standings(results, "2067-01-05") if r["team"] == "A")

    assert (a["played"], a["wins"], a["draws"], a["losses"], a["points"]) == (3, 1, 1, 1, 4)


def test_team_that_stops_playing_keeps_its_results(make_match):
    # The tool has no concept of withdrawal (spec-v2 non-goals): matches already
    # played against a team that later stops appearing still count for everyone.
    results = [
        make_match("2067-01-01", "Quitters", "A", 0, 3),
        make_match("2067-02-01", "A", "B", 1, 1),
    ]

    table = standings(results, "2067-03-01")
    a = next(r for r in table if r["team"] == "A")

    assert a["points"] == 4
    assert "Quitters" in {r["team"] for r in table}
