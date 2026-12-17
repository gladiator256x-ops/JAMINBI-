"""BEN'S AI decision loop. Provider normalization is explicit; no bet placement."""
from datetime import datetime, timezone
import math
from config import Config
from model import fair_market_probabilities, expected_value
from risk import kelly_stake, daily_stop_triggered, apply_gatekeeper
from storage import Store

SELECTION_KEYS = {
    ("1X2", "HOME"): "1X2_HOME", ("1X2", "DRAW"): "1X2_DRAW", ("1X2", "AWAY"): "1X2_AWAY",
    ("OU_2.5", "OVER"): "OU_2.5_OVER", ("OU_2.5", "UNDER"): "OU_2.5_UNDER",
    ("BTTS", "YES"): "BTTS_YES", ("BTTS", "NO"): "BTTS_NO",
}

def analyse_fixture(fixture: dict, odds_rows: list[dict], cfg: Config, store: Store,
                    daily_realized_pnl: float = 0.0, gatekeeper=None):
    required = ("id", "home_xg", "away_xg")
    missing = [k for k in required if fixture.get(k) is None]
    if missing:
        raise ValueError(f"Fixture missing real model inputs: {missing}")
    home_xg, away_xg = float(fixture["home_xg"]), float(fixture["away_xg"])
    if not (math.isfinite(home_xg) and math.isfinite(away_xg)) or home_xg < 0 or away_xg < 0:
        raise ValueError("Expected goals must be finite, non-negative numbers")
    probs = fair_market_probabilities(home_xg, away_xg)
    now = datetime.now(timezone.utc).isoformat()
    candidates = []
    stop_hit = daily_stop_triggered(daily_realized_pnl, cfg.bankroll, cfg.daily_stop_loss_fraction)
    allowed_markets = set(cfg.markets)
    for quote in odds_rows:
        market, selection, price = quote.get("market"), quote.get("selection"), quote.get("odds")
        if market not in allowed_markets:
            continue
        key = SELECTION_KEYS.get((market, selection))
        if key is None or price is None:
            continue
        try:
            price = float(price)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(price) or price <= 1.0:
            continue
        store.snapshot(str(fixture["id"]), market, selection, price, now)
        probability = probs[key]
        ev = expected_value(probability, price)
        edge = probability - (1.0 / price)
        if edge < cfg.min_edge or ev < cfg.min_ev:
            continue
        stake = 0.0 if stop_hit else kelly_stake(
            probability, price, cfg.bankroll, cfg.kelly_fraction, cfg.max_bet_fraction
        )
        flags = []
        if gatekeeper is not None:
            stake, flags = apply_gatekeeper(stake, gatekeeper(fixture, quote, ev, stake))
        candidates.append({
            "fixture_id": str(fixture["id"]), "market": market, "selection": selection,
            "odds": price, "implied_probability": 1.0 / price,
            "probability": probability, "edge": edge, "ev": ev, "stake": stake,
            "flags": flags, "mode": "PAPER" if cfg.paper_mode else "NON_EXECUTING",
            "daily_stop_loss_hit": stop_hit,
        })
    return sorted(candidates, key=lambda x: x["ev"], reverse=True)[:cfg.max_bets]

def run_once(fixtures: list[dict], odds_by_fixture: dict, cfg=None, store=None):
    cfg = (cfg or Config()).validate()
    store = store or Store()
    results = []
    for fixture in fixtures:
        results.extend(analyse_fixture(
            fixture, odds_by_fixture.get(str(fixture.get("id")), []), cfg, store
        ))
    return sorted(results, key=lambda x: x["ev"], reverse=True)[:cfg.max_bets]

if __name__ == "__main__":
    print("BEN'S AI scaffold ready. Configure a provider adapter and supply verified, normalized data.")
