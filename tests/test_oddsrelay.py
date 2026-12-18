import pytest
from oddsrelay import OddsRelayClient, normalize_raw_events


def sample_event():
    return {
        "id": "or_evt_test",
        "home_team": "Home FC",
        "away_team": "Away FC",
        "bookmakers": [{
            "key": "test_book",
            "markets": [
                {"key": "h2h_3way", "last_update": "2026-12-16T08:00:00Z",
                 "outcomes": [
                     {"name": "Home FC", "price": 2.2},
                     {"name": "Draw", "price": 3.1},
                     {"name": "Away FC", "price": 3.4},
                     {"name": "Unknown FC", "price": 9.0}]},
                {"key": "over_under", "outcomes": [
                    {"name": "Over 2.5 Goals", "point": 2.5, "price": 1.9},
                    {"name": "Under 2.5 Goals", "point": 2.5, "price": 2.0},
                    {"name": "Over 3.5 Goals", "point": 3.5, "price": 2.5}]},
                {"key": "btts", "outcomes": [
                    {"name": "Yes", "price": 1.8}, {"name": "No", "price": 2.0}]}
            ]
        }]
    }


def test_raw_event_normalizes_supported_markets_without_guessing():
    result = normalize_raw_events([sample_event()])
    rows = result["or_evt_test"]
    assert {(r["market"], r["selection"]) for r in rows} == {
        ("1X2", "HOME"), ("1X2", "DRAW"), ("1X2", "AWAY"),
        ("OU_2.5", "OVER"), ("OU_2.5", "UNDER"),
        ("BTTS", "YES"), ("BTTS", "NO")
    }
    assert all(r["bookmaker"] == "test_book" for r in rows)


def test_unmatched_team_names_are_not_guessed_but_other_markets_survive():
    event = sample_event()
    event["bookmakers"][0]["markets"][0]["outcomes"] = [
        {"name": "A different label", "price": 2.0}
    ]
    rows = normalize_raw_events([event])["or_evt_test"]
    assert not [r for r in rows if r["market"] == "1X2"]
    assert {(r["market"], r["selection"]) for r in rows} == {
        ("OU_2.5", "OVER"), ("OU_2.5", "UNDER"),
        ("BTTS", "YES"), ("BTTS", "NO")
    }


def test_paid_odds_fetch_requires_explicit_permission():
    client = OddsRelayClient(api_key="test-key")
    with pytest.raises(PermissionError):
        client.fetch_raw()


class FakeResponse:
    status_code = 200
    text = ""

    def json(self):
        return {"data": [], "meta": {}}


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params, "headers": headers, "timeout": timeout})
        return FakeResponse()


def test_quote_cost_passes_exact_bookmaker_and_market_filters():
    session = FakeSession()
    client = OddsRelayClient(api_key="test-key", session=session)
    client.quote_cost(
        markets=["h2h", "h2h"],
        bookmakers=["bangbet_ug", "betpawa_ug", "bangbet_ug"],
    )
    assert session.calls[0]["params"] == {
        "region": "ug",
        "sports": "soccer",
        "markets": "h2h",
        "bookmakers": "bangbet_ug,betpawa_ug",
        "quote": "true",
    }


def test_paid_fetch_uses_same_bookmaker_filter_after_explicit_permission():
    session = FakeSession()
    client = OddsRelayClient(api_key="test-key", session=session)
    assert client.fetch_raw(
        markets=["h2h"],
        bookmakers=["bangbet_ug", "kbet_ug"],
        allow_token_spend=True,
    ) == []
    assert session.calls[0]["params"] == {
        "region": "ug",
        "sports": "soccer",
        "markets": "h2h",
        "bookmakers": "bangbet_ug,kbet_ug",
    }


@pytest.mark.parametrize("markets,bookmakers", [([], ["bangbet_ug"]), (["h2h"], [])])
def test_empty_explicit_filters_are_rejected(markets, bookmakers):
    client = OddsRelayClient(api_key="test-key", session=FakeSession())
    with pytest.raises(ValueError):
        client.quote_cost(markets=markets, bookmakers=bookmakers)
