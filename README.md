# BEN'S AI

Independent modular sports betting research bot. Current defaults: football, 1X2, Over/Under 2.5, BTTS, decimal odds. All provider data must be real and supplied by a configured provider adapter.

## Odds provider: OddsRelay
- Configured for the Uganda region (`ug`) and the raw odds endpoint.
- Uses `ODDSRELAY_KEY` as a server-side secret; never commit API keys.
- Uganda receives raw bookmaker odds; OddsRelay's matched bookmaker/exchange products are UK & Ireland only. BEN'S AI therefore performs its own price comparison.
- The adapter reads the public market coverage, quotes token cost first, and blocks paid data calls unless explicitly enabled in code.
- Raw bookmaker outcome names are not silently guessed. The current normalizer supports exact team-name 1X2 outcomes, 2.5 totals and common BTTS labels where OddsRelay exposes those market keys.
- Fixture and team-statistics/xG data are separate from odds and still need a verified source.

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
# Add ODDSRELAY_KEY to your local .env or GitHub Actions secret.
pytest -q
python bot.py
```

## Normalized input contract
Fixture: `id`, `home_xg`, `away_xg` where xG values come from verified historical/team data.
Odds quote: `market` (1X2, OU_2.5, BTTS), `selection` (HOME/DRAW/AWAY, OVER/UNDER, YES/NO), `odds` (decimal > 1).

## Model
A deterministic independent Poisson scoreline matrix generates fair probabilities. It is not yet calibrated or validated and must not be treated as a proven edge. Vig removal is available for complete bookmaker outcome sets. EV is probability × decimal odds − 1.

## Logging
SQLite stores odds snapshots, bet records, closing odds, and settled P&L; CLV can be calculated from stored opening and closing prices. Automated closing-price collection and settlement are not configured yet.

## Remaining integration work
- Add the OddsRelay API key as a GitHub Actions secret named `ODDSRELAY_KEY` (do not paste it into chat or commit it).
- Confirm actual Uganda bookmaker and market coverage using the key's `/v2/regions` and `/v2/coverage?region=ug` responses.
- Add a separate verified fixtures/xG provider and connect normalized events to the model.
- Run paper-only prospective validation before considering any other mode.
