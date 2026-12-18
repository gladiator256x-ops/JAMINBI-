"""OddsRelay Uganda raw-odds client and conservative normalizer.

The adapter never guesses team identity or market outcomes. It quotes token cost
before paid requests and requires explicit opt-in to spend tokens.
"""
from __future__ import annotations
import math
import os
import re
from typing import Any
from urllib.parse import urlencode
import requests

BASE_URL = "https://api.oddsrelay.io"
MARKET_ALIASES = {
    "h2h": "1X2",
    "h2h_3way": "1X2",
    "over_under": "OU_2.5",
    "btts": "BTTS",
    "both_teams_to_score": "BTTS",
}

class OddsRelayError(RuntimeError):
    pass

class OddsRelayClient:
    def __init__(self, api_key: str | None = None, region: str = "ug", timeout: int = 20, session=None):
        self.api_key = api_key or os.getenv("ODDSRELAY_KEY", "")
        self.region = region.lower()
        self.timeout = timeout
        self.session = session or requests.Session()
        if self.region != "ug":
            raise ValueError("This BEN'S AI adapter is configured for OddsRelay Uganda (ug)")
        if not self.api_key:
            raise ValueError("Set ODDSRELAY_KEY in the environment; never commit the key")

    def _get(self, path: str, params: dict | None = None, authenticated: bool = True):
        headers = {"Accept": "application/json", "Accept-Encoding": "gzip"}
        if authenticated:
            headers["Authorization"] = f"Bearer {self.api_key}"
        response = self.session.get(
            f"{BASE_URL}{path}", params=params or {}, headers=headers, timeout=self.timeout
        )
        if response.status_code >= 400:
            raise OddsRelayError(f"OddsRelay HTTP {response.status_code}: {response.text[:300]}")
        return response.json()

    def coverage(self) -> dict:
        return self._get("/v2/coverage", {"region": self.region}, authenticated=False)

    def available_market_keys(self) -> set[str]:
        data = self.coverage()
        markets = data.get("markets", {}).get("raw", [])
        if isinstance(markets, dict):
            return set(markets.keys())
        return {item if isinstance(item, str) else item.get("key") for item in markets if item}

    @staticmethod
    def _csv_filter(values: list[str] | None, label: str) -> str | None:
        if values is None:
            return None
        cleaned = list(dict.fromkeys(str(value).strip() for value in values if str(value).strip()))
        if not cleaned:
            raise ValueError(f"{label} must contain at least one non-empty key")
        return ",".join(cleaned)

    def _odds_params(
        self, markets: list[str] | None = None, bookmakers: list[str] | None = None,
        *, quote: bool = False,
    ) -> dict:
        params = {"region": self.region, "sports": "soccer"}
        market_filter = self._csv_filter(markets, "markets")
        bookmaker_filter = self._csv_filter(bookmakers, "bookmakers")
        if market_filter:
            params["markets"] = market_filter
        if bookmaker_filter:
            params["bookmakers"] = bookmaker_filter
        if quote:
            params["quote"] = "true"
        return params

    def quote_cost(
        self, markets: list[str] | None = None, bookmakers: list[str] | None = None
    ) -> dict:
        """Get a quote for exactly the requested markets/bookmakers; fetch no odds."""
        return self._get(
            "/v2/odds/raw", self._odds_params(markets, bookmakers, quote=True)
        )

    def fetch_raw(
        self, markets: list[str] | None = None, *,
        bookmakers: list[str] | None = None, allow_token_spend: bool = False
    ) -> list[dict]:
        if not allow_token_spend:
            raise PermissionError("Paid OddsRelay fetch blocked. Review quote_cost() for the same markets/bookmakers, then explicitly set allow_token_spend=True.")
        params = self._odds_params(markets, bookmakers)
        events, cursor = {}, None
        while True:
            page_params = dict(params)
            if cursor:
                page_params["cursor"] = cursor
            payload = self._get("/v2/odds/raw", page_params)
            for event in payload.get("data", []):
                event_id = event.get("id")
                if event_id:
                    events[event_id] = event
            cursor = payload.get("meta", {}).get("next_cursor")
            if not cursor:
                break
        return list(events.values())

def _selection_for(market_key: str, outcome: dict, home: str, away: str):
    market = MARKET_ALIASES.get(market_key)
    if not market:
        return None
    name = str(outcome.get("name", "")).strip()
    low = name.casefold()
    if market == "1X2":
        if low == home.casefold(): selection = "HOME"
        elif low == away.casefold(): selection = "AWAY"
        elif low in {"draw", "the draw", "tie"}: selection = "DRAW"
        else: return None
    elif market == "OU_2.5":
        point = outcome.get("point")
        if point is None:
            match = re.search(r"(?:over|under)\s+(\d+(?:\.\d+)?)", low)
            point = float(match.group(1)) if match else None
        if point is None or not math.isclose(float(point), 2.5): return None
        if low.startswith("over"): selection = "OVER"
        elif low.startswith("under"): selection = "UNDER"
        else: return None
    else:
        if low in {"yes", "both teams to score - yes"}: selection = "YES"
        elif low in {"no", "both teams to score - no"}: selection = "NO"
        else: return None
    try:
        price = float(outcome["price"])
    except (KeyError, TypeError, ValueError):
        return None
    if not math.isfinite(price) or price <= 1.0:
        return None
    return {"market": market, "selection": selection, "odds": price}

def normalize_raw_events(events: list[dict]) -> dict[str, list[dict]]:
    """Convert raw event/bookmaker rows to BEN'S AI's normalized odds contract."""
    normalized = {}
    for event in events:
        event_id = event.get("id")
        if not event_id:
            continue
        home, away = event.get("home_team", ""), event.get("away_team", "")
        rows = []
        for bookmaker in event.get("bookmakers", []):
            book_key = bookmaker.get("key")
            for market in bookmaker.get("markets", []):
                market_key = market.get("key")
                for outcome in market.get("outcomes", []):
                    item = _selection_for(market_key, outcome, home, away)
                    if item:
                        item.update({"bookmaker": book_key, "last_update": market.get("last_update")})
                        rows.append(item)
        normalized[str(event_id)] = rows
    return normalized
