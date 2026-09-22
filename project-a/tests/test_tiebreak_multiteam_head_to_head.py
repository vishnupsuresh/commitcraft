"""Section 5.2: for a tie involving more than two teams, the head-to-head comparison uses only the matches played among the teams within the group of tied teams"""
from standings import standings


def test_head_to_head_uses_only_matches_within_tied_group(make_match):
    results = [
        make_match("2067-01-01", "W", "X", 2, 0), # W beats X
        make_match("2067-01-02", "W", "Y", 2, 0), # W beats Y
        make_match("2067-01-03", "X", "Y", 2, 0), # X beats Y
        make_match("2067-01-04", "Y", "Z", 2, 0), # Y beats Z
        make_match("2067-01-05", "Y", "Z", 2, 0), # Y beats Z x2
        make_match("2067-01-06", "X", "Z", 2, 0), # X beats Z
        make_match("2067-01-07", "X", "Z", 0, 2), # X loses to Z
        make_match("2067-01-08", "W", "Z", 0, 2), # W loses to Z
        make_match("2067-01-09", "W", "Z", 0, 2), # W loses to Z x2
    ]
    table = standings(results, "2067-01-10")

    w = next(r for r in table if r["team"] == "W")
    x = next(r for r in table if r["team"] == "X")
    y = next(r for r in table if r["team"] == "Y")

    assert w["points"] == x["points"] == y["points"] == 6
    assert w["position"] < x["position"] < y["position"] # because within the group (W, X, Y), W = 6, X = 3, Y = 0.
