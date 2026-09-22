import pytest
@pytest.fixture
def make_match():
    """Build a match record dict in order to use it for tests
    Usage:
        make_match("2067-01-01", "Team1", "Team2", 2, 1)
        make_match("2067-01-01", "Team1", "Team2", forfeit_by="away")
    """
    def _make(date, home, away, home_goals=None, away_goals=None, forfeit_by=None):
        return {
            "date": date,
            "home": home,
            "away": away,
            "home_goals": home_goals,
            "away_goals": away_goals,
            "forfeit_by": forfeit_by,
        }
    return _make