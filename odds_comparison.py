"""Bookmaker-by-bookmaker comparison for fresh, normalized odds rows."""
from __future__ import annotations


def compare_bookmaker_prices(rows: list[dict]) -> list[dict]:
    """Return one row per bookmaker/market/selection, marking the best valid price.

    Invalid prices and missing bookmaker names are ignored. If a bookmaker sends
    duplicate prices for the same selection, only its highest valid price is kept.
    This is comparison only; it does not imply a model edge or a bet.
    """
    grouped: dict[tuple[str, str], dict[str, float]] = {}
    for row in rows:
        market = str(row.get("market") or "").strip()
        selection = str(row.get("selection") or "").strip()
        bookmaker = str(row.get("bookmaker") or "").strip()
        try:
            odds = float(row.get("odds"))
        except (TypeError, ValueError):
            continue
        if not market or not selection or not bookmaker:
            continue
        if odds <= 1 or odds != odds or odds == float("inf") or odds == float("-inf"):
            continue
        prices = grouped.setdefault((market, selection), {})
        prices[bookmaker] = max(odds, prices.get(bookmaker, 0.0))

    result = []
    for (market, selection), prices in sorted(grouped.items()):
        best = max(prices.values())
        for bookmaker, odds in sorted(prices.items()):
            result.append({
                "market": market,
                "selection": selection,
                "bookmaker": bookmaker,
                "odds": odds,
                "best_price": odds == best,
                "bookmakers_compared": len(prices),
            })
    return result
