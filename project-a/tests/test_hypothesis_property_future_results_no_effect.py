"""Section 8 requires a property-based test: standings(R, d) == standings(R + F, d) for any valid results R and F"""

from standings import standings

AS_OF = "2067-06-07"
def test_future_matches_never_change_standings_as_of_earlier_date():
    # i guess a good way to test this is to just loop it?
    past = [
        {
            "date": "2067-06-01",
            "home": "A",
            "away": "B",
            "home_goals": 2,
            "away_goals": 1,
            "forfeit_by": None,
        }
    ]

    future = [
        {
            "date": f"2067-06-{day:02d}",
            "home": "C",
            "away": "D",
            "home_goals": day*67,
            "away_goals": 0,
            "forfeit_by": None,
        }
        for day in range(8, 28)
    ]

    expected = standings(past, AS_OF)

    for i in range(len(future) + 1):
        assert standings(past + future[:i], AS_OF) == expected