# JAMINBI

JAMINBI is a quantitative football research and value-opportunity screening dashboard. It evaluates verified evidence and bookmaker prices; it does not guess winners or place bets.

## Dashboard
Run locally:
```bash
pip install -r requirements.txt
streamlit run app.py
```

The mobile-friendly dashboard includes Fixtures, Played Matches, Upcoming Matches, Live Matches, and a value-opportunity screening area. Missing xG, odds, or validation inputs result in NO BET. Fixtures are read from `data/fixtures.csv`. Fixtures are currently synchronized from SportMonks V3 into `data/fixtures.csv`. The dashboard displays East Africa Time when a source timestamp includes a timezone. Kickoff display uses East Africa Time when the source timestamp includes a timezone.

## Current data status
- Odds adapter: OddsRelay Uganda raw-odds client exists; token spending is blocked unless explicitly opted in.
- Fixtures: SportMonks V3 synchronization is connected. Team statistics/xG: no verified input feed is currently integrated.
- Predictions: independent Poisson model exists, but it is not calibrated or independently validated.
- Bookmaker price comparison and value screening: foundational functions exist; full dashboard integration remains incomplete.
- Bookmaker odds: OddsRelay Uganda adapter exists, but live quotes are not yet integrated into the dashboard. No bet-placement integration or execution exists.

## Analysis requirements
Use verified fixture identity, current decimal odds, and reliable team inputs. Remove bookmaker overround for complete outcome sets. A candidate must clear the minimum probability-edge threshold before it can be considered. Missing or stale inputs mean NO BET / NO PREDICTION.

## Safety
- Analytical screening only; no real-money execution or bet placement.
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
