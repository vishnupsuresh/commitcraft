from standings import standings


def test_no_results_returns_empty_table():
    assert standings([], "2067-01-01") == []
