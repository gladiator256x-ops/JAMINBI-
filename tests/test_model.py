import pytest
from model import remove_vig, expected_value, fair_market_probabilities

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
