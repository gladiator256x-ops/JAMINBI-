import pytest
from model import remove_vig, expected_value, fair_market_probabilities
from bot import analyse_fixture
from config import Config

class MemoryStore:
    def __init__(self): self.rows = []
    def snapshot(self, *args): self.rows.append(args)

def fixture():
    return {"id": "fx-1", "home_xg": 1.8, "away_xg": 0.8}

def test_vig_removal_normalizes():
    probs = remove_vig({"home":2.0,"draw":3.5,"away":4.0})
    assert sum(probs.values()) == pytest.approx(1.0)

def test_vig_removal_rejects_invalid_odds():
    with pytest.raises(ValueError): remove_vig({"home":1.0})

def test_ev_math():
    assert expected_value(0.5, 2.2) == pytest.approx(0.1)

def test_market_probabilities_sum_to_one():
    p = fair_market_probabilities(1.4, 1.1)
    assert sum(p[k] for k in ("1X2_HOME","1X2_DRAW","1X2_AWAY")) == pytest.approx(1.0)

def test_configured_markets_are_enforced():
    store = MemoryStore()
    cfg = Config(markets=("1X2",), min_ev=0.0)
    rows = [
        {"market":"OU_2.5","selection":"OVER","odds":10.0},
        {"market":"1X2","selection":"HOME","odds":10.0},
    ]
    result = analyse_fixture(fixture(), rows, cfg, store)
    assert all(x["market"] == "1X2" for x in result)
    assert all(row[1] == "1X2" for row in store.rows)

def test_invalid_odds_are_ignored():
    store = MemoryStore()
    cfg = Config(min_ev=0.0)
    rows = [{"market":"1X2","selection":"HOME","odds":1.0},
            {"market":"1X2","selection":"DRAW","odds":"not-a-price"},
            {"market":"1X2","selection":"AWAY","odds":float("nan")}]
    assert analyse_fixture(fixture(), rows, cfg, store) == []
    assert store.rows == []

def test_negative_expected_goals_rejected():
    with pytest.raises(ValueError):
        analyse_fixture({"id":"fx-2","home_xg":-0.1,"away_xg":1.0}, [], Config(), MemoryStore())
