# JAMINBI

JAMINBI is a quantitative football research dashboard and paper-trading system. It evaluates evidence and price value; it does not guess winners or place bets.

## Dashboard
Run locally:
```bash
pip install -r requirements.txt
streamlit run app.py
```

The mobile-friendly dashboard includes Fixtures, Played Matches, Upcoming Matches, Live Matches, and Popular Matches / Predictions. Fixtures are read from `data/fixtures.csv`. Until a verified fixture provider is connected, the dashboard explicitly shows that the feed is unavailable rather than fabricating matches. Kickoff display uses East Africa Time when the source timestamp includes a timezone.

## Current data status
- Odds adapter: OddsRelay Uganda raw-odds client exists; token spending is blocked unless explicitly opted in.
- Fixtures and team statistics/xG: no verified live provider is connected yet.
- Predictions: independent Poisson model exists, but it is not calibrated or independently validated.
- Bookmaker price comparison and value screening: foundational functions exist; full dashboard integration remains incomplete.
- Paper-trading is the default. No bet-placement integration or live execution exists.

## Analysis requirements
Use verified fixture identity, current decimal odds, and reliable team inputs. Remove bookmaker overround for complete outcome sets. A candidate must clear the minimum probability-edge threshold before it can be considered. Missing or stale inputs mean NO BET / NO PREDICTION.

## Safety
- Paper mode by default; no real-money execution.
- No parlays.
- No invented fixtures, odds, xG, injuries, or results.
- Maximum stake remains capped at 2% of bankroll; fractional Kelly defaults to 0.25x.
- Independent chronological backtesting and prospective validation are required before any activation is considered.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest -q
streamlit run app.py
```

Never commit API keys. Configure provider credentials as environment variables or GitHub Actions secrets.
