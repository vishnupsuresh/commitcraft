"""Property-based tests (spec-v2 section 8).

R (counted matches) and F (future matches) are both generated. F draws team names from
the same pool as R plus a team that only ever plays in the future, so it covers both
"future match changes an existing team" and "future match adds a new team".
"""
from hypothesis import given, strategies as st
from standings import standings

AS_OF = "2067-06-07"
TEAMS = ["A", "B", "C", "D", "E"]
FUTURE_ONLY_TEAM = "NewTeam"


@st.composite
def match(draw, days, teams):
    home, away = draw(st.lists(st.sampled_from(teams), min_size=2, max_size=2, unique=True))
    day = draw(days)
    if draw(st.booleans()) and draw(st.booleans()):  # about 1 in 4 matches is a forfeit
        return {"date": f"2067-06-{day:02d}", "home": home, "away": away,
                "home_goals": None, "away_goals": None,
                "forfeit_by": draw(st.sampled_from(["home", "away"]))}
    return {"date": f"2067-06-{day:02d}", "home": home, "away": away,
            "home_goals": draw(st.integers(0, 6)), "away_goals": draw(st.integers(0, 6)),
            "forfeit_by": None}


# Days 1-7 are on or before AS_OF (day 7 is the as-of date itself); days 8-30 are after it.
past_matches = st.lists(match(st.integers(1, 7), TEAMS), max_size=12)
future_matches = st.lists(match(st.integers(8, 30), TEAMS + [FUTURE_ONLY_TEAM]), max_size=8)


@given(past_matches, future_matches)
def test_future_matches_do_not_change_earlier_standings(past, future):
    # Whole-list equality: stats, positions, row order and the set of teams must all match.
    assert standings(past + future, AS_OF) == standings(past, AS_OF)


@given(past_matches, st.randoms())
def test_input_order_does_not_change_standings(past, rnd):
    # Output depends only on which matches exist, never on the order of the lines.
    shuffled = list(past)
    rnd.shuffle(shuffled)
    assert standings(shuffled, AS_OF) == standings(past, AS_OF)
