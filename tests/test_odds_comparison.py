import pytest

from odds_comparison import compare_bookmaker_prices


def test_marks_best_price_for_each_market_selection():
    rows = [
        {"market": "1X2", "selection": "HOME", "bookmaker": "book_a", "odds": 2.1},
        {"market": "1X2", "selection": "HOME", "bookmaker": "book_b", "odds": 2.3},
        {"market": "1X2", "selection": "AWAY", "bookmaker": "book_a", "odds": 3.4},
    ]
    result = compare_bookmaker_prices(rows)
    home = [row for row in result if row["selection"] == "HOME"]
    assert len(home) == 2
    assert [row["bookmaker"] for row in home if row["best_price"]] == ["book_b"]


def test_uses_highest_duplicate_price_from_same_bookmaker():
    result = compare_bookmaker_prices([
        {"market": "BTTS", "selection": "YES", "bookmaker": "book_a", "odds": 1.8},
        {"market": "BTTS", "selection": "YES", "bookmaker": "book_a", "odds": 1.9},
    ])
    assert len(result) == 1
    assert result[0]["odds"] == pytest.approx(1.9)
    assert result[0]["best_price"] is True


def test_ignores_invalid_prices_and_missing_bookmakers():
    result = compare_bookmaker_prices([
        {"market": "1X2", "selection": "HOME", "bookmaker": "bad", "odds": 1},
        {"market": "1X2", "selection": "HOME", "bookmaker": "", "odds": 2.5},
        {"market": "1X2", "selection": "HOME", "bookmaker": "nan", "odds": float("nan")},
    ])
    assert result == []
