# BEN'S AI

Independent modular sports betting research bot. Current defaults: football, 1X2, Over/Under 2.5, BTTS, decimal odds. All provider data must be real and supplied by a configured provider adapter.

## Safety
- Paper mode is enabled by default.
- No bookmaker bet-placement integration exists.
- No live bet execution is implemented.
- Missing fixtures, odds, stats, or model inputs are errors/omissions, never invented.
- Maximum stake is capped at 2% of bankroll; fractional Kelly defaults to 0.25x.
- Daily stop-loss defaults to 5% of bankroll.
- Optional risk gate can veto or reduce stake only.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest -q
python bot.py
```

Configure `SPORTS_API_BASE_URL` and `SPORTS_API_KEY` only after selecting a provider. The included API class is a generic adapter contract, not a claim that every provider uses these endpoint paths or response shapes. Implement and test a provider-specific normalizer before enabling data collection.

## Normalized input contract
Fixture: `id`, `home_xg`, `away_xg` where xG values come from verified historical/team data.
Odds quote: `market` (1X2, OU_2.5, BTTS), `selection` (HOME/DRAW/AWAY, OVER/UNDER, YES/NO), `odds` (decimal > 1).

## Model
A deterministic independent Poisson scoreline matrix generates fair probabilities. It is not yet calibrated or validated and must not be treated as a proven edge. Vig removal is available for complete bookmaker outcome sets. EV is probability × decimal odds − 1.

## Logging
SQLite stores odds snapshots, bet records, closing odds, and settled P&L. CLV can be calculated from stored opening and closing prices; no automatic settlement/closing-price provider is configured yet.
