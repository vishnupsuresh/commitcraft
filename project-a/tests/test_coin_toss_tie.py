"""Section 5.6 / Section 4 / Section 7: standings() must NOT invent or simulate a coin toss"""
from standings import standings


def test_fully_tied_teams_share_position(make_match):
    results = [
        make_match("2067-01-01", "Team1", "OtherA", 2, 0),
        make_match("2067-01-02", "Team2", "OtherB", 2, 0),
    ]
    table = standings(results, "2067-01-03")

    team1 = next(row for row in table if row["team"] == "Team1")
    team2 = next(row for row in table if row["team"] == "Team2")

    assert team1["position"] == team2["position"]



def test_tied_teams_are_adjacent_in_the_result_list(make_match):
    results = [
        make_match("2067-01-01", "Team1", "OtherA", 2, 0),
        make_match("2067-01-02", "Team2", "OtherB", 2, 0),
    ]
    table = standings(results, "2067-01-03")
    ordered = sorted(table, key=lambda r: r["position"])
    names_in_order = [row["team"] for row in ordered]

    index1 = names_in_order.index("Team1")
    index2 = names_in_order.index("Team2")
    assert abs(index1 - index2) == 1

def test_next_distinct_position_skips_ranks_after_a_tie(make_match):
    # two teams tied at position 1 must be followed by position 3
    results = [
        make_match("2067-01-01", "Team1", "Other", 3, 0),
        make_match("2067-01-02", "Team2", "Other2", 3, 0),
        make_match("2067-01-03", "Team3", "Other3", 0, 0),
    ]
    table = standings(results, "2067-01-03")

    team1 = next(r for r in table if r["team"] == "Team1")
    team2 = next(r for r in table if r["team"] == "Team2")
    team3 = next(r for r in table if r["team"] == "Team3")

    assert team1["position"] == team2["position"] == 1
    assert team3["position"] == 3


def test_three_way_tie_at_top_pushes_next_team_to_position_four(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Other1", 1, 1),
        make_match("2067-01-02", "Team2", "Other2", 1, 1),
        make_match("2067-01-03", "Team3", "Other3", 1, 1),
        make_match("2067-01-04", "Team4", "Other4", 0, 0),

        make_match("2067-01-05", "Team4", "Other5", 0, 1),
    ]
    table = standings(results, "2067-01-05")
    team4 = next(r for r in table if r["team"] == "Team4")

    tied_positions = {
        row["position"] for row in table if row["team"] in {"Team1", "Team2", "Team3"}
    }
    assert tied_positions == {1}
    assert team4["position"] == 4