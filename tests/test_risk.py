import pytest
from risk import kelly_stake, apply_gatekeeper, daily_stop_triggered

def test_kelly_is_capped():
    assert kelly_stake(0.9, 2.0, 1000, 0.25, 0.02) == pytest.approx(20.0)

def test_kelly_never_negative():
    assert kelly_stake(0.2, 2.0, 1000) == 0

def test_gatekeeper_only_reduces():
    stake, flags = apply_gatekeeper(10, '{"approve":true,"flags":[],"max_stake_multiplier":0.5}')
    assert stake == 5 and flags == []

def test_gatekeeper_vetoes():
    stake, _ = apply_gatekeeper(10, '{"approve":false,"flags":["bad data"],"max_stake_multiplier":1}')
    assert stake == 0

def test_daily_stop_loss():
    assert daily_stop_triggered(-50, 1000, 0.05)
