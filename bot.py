"""BEN'S AI decision loop. Provider normalization is explicit; execution is paper-only."""
from datetime import datetime, timezone
from config import Config
from model import fair_market_probabilities, expected_value
from risk import kelly_stake, daily_stop_triggered, apply_gatekeeper
from storage import Store

def analyse_fixture(fixture: dict, odds_rows: list[dict], cfg: Config, store: Store,
                    daily_realized_pnl: float = 0.0, gatekeeper=None):
    # Required normalized fixture contract: id, home_xg, away_xg.
    required = ("id", "home_xg", "away_xg")
    missing = [k for k in required if fixture.get(k) is None]
    if missing: raise ValueError(f"Fixture missing real model inputs: {missing}")
    probs = fair_market_probabilities(float(fixture["home_xg"]), float(fixture["away_xg"]))
    now = datetime.now(timezone.utc).isoformat()
    candidates = []
    for quote in odds_rows:
        market, selection, price = quote.get("market"), quote.get("selection"), quote.get("odds")
        key = f"{market}_{selection}" if market in ("1X2", "OU_2.5", "BTTS") else f"{market}_{selection}"
        # Provider adapter maps market/selection to model keys, e.g. 1X2_HOME.
        key = {"1X2_HOME":"1X2_HOME","1X2_DRAW":"1X2_DRAW","1X2_AWAY":"1X2_AWAY",
               "OU_2.5_OVER":"OU_2.5_OVER","OU_2.5_UNDER":"OU_2.5_UNDER",
               "BTTS_YES":"BTTS_YES","BTTS_NO":"BTTS_NO"}.get(key)
        if key not in probs or price is None: continue
        store.snapshot(str(fixture["id"]), market, selection, float(price), now)
        ev = expected_value(probs[key], float(price))
        if ev < cfg.min_ev: continue
        stake = 0.0 if daily_stop_triggered(daily_realized_pnl, cfg.bankroll, cfg.daily_stop_loss_fraction) else kelly_stake(probs[key], float(price), cfg.bankroll, cfg.kelly_fraction, cfg.max_bet_fraction)
        flags = []
        if gatekeeper:
            stake, flags = apply_gatekeeper(stake, gatekeeper(fixture, quote, ev, stake))
        candidates.append({"fixture_id":str(fixture["id"]), "market":market, "selection":selection,
                           "odds":float(price), "probability":probs[key], "ev":ev,
                           "stake":stake, "flags":flags, "mode":"PAPER" if cfg.paper_mode else "NON_EXECUTING"})
    return sorted(candidates, key=lambda x:x["ev"], reverse=True)[:cfg.max_bets]

def run_once(fixtures: list[dict], odds_by_fixture: dict, cfg=None, store=None):
    cfg = (cfg or Config()).validate()
    store = store or Store()
    results = []
    for fixture in fixtures:
        results.extend(analyse_fixture(fixture, odds_by_fixture.get(str(fixture.get("id")), []), cfg, store))
    return sorted(results, key=lambda x:x["ev"], reverse=True)[:cfg.max_bets]

if __name__ == "__main__":
    print("BEN'S AI scaffold ready. Configure a provider adapter and supply verified, normalized data.")
