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
