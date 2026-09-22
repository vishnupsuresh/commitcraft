"""Section 7: slightly more advanced test of test_match_after_as_of_date_is_excluded; this one tests if a future match can affect earlier standings (it shouldn't)"""
from standings import standings
def test_future_match_does_not_affect_earlier_standings(make_match):
    results = [
        make_match("2067-01-01", "Team1", "Team2", 2, 0),
    ]
    future_results = results + [
        # if counted, this would flip the standings of course
        make_match("2067-01-08", "Team2", "Team1", 5123189731298, 0),
        make_match("2067-01-08", "Team2", "Team1", 512323428, 0),
        make_match("2067-01-08", "Team2", "Team1", 5121341349731298, 0),
        make_match("2067-01-08", "Team2", "Team1", 512318973129823423, 0),
        make_match("2067-01-08", "Team2", "Team1", 5123189731156523298, 0),
        make_match("2067-01-08", "Team2", "Team1", 5123184324341319731298, 0),        
    ]

    before = standings(results, "2067-01-02")
    after = standings(future_results, "2067-01-02")

    assert before == after
