"""Deterministic independent Poisson scoreline model and market probability helpers."""
from math import exp, factorial

def poisson_pmf(k: int, lam: float) -> float:
    if lam < 0: raise ValueError("lambda cannot be negative")
    return exp(-lam) * lam**k / factorial(k)

def score_matrix(home_xg: float, away_xg: float, max_goals: int = 10):
    if home_xg <= 0 or away_xg <= 0 or max_goals < 1:
        raise ValueError("Expected goals must be positive and max_goals >= 1")
    hp = [poisson_pmf(i, home_xg) for i in range(max_goals + 1)]
    ap = [poisson_pmf(i, away_xg) for i in range(max_goals + 1)]
    matrix = [[h * a for a in ap] for h in hp]
    total = sum(map(sum, matrix))
    return [[v / total for v in row] for row in matrix]

def fair_market_probabilities(home_xg: float, away_xg: float, max_goals: int = 10):
    m = score_matrix(home_xg, away_xg, max_goals)
    home = draw = away = over25 = btts = 0.0
    for h, row in enumerate(m):
        for a, p in enumerate(row):
            if h > a: home += p
            elif h == a: draw += p
            else: away += p
            if h + a >= 3: over25 += p
            if h > 0 and a > 0: btts += p
    return {"1X2_HOME": home, "1X2_DRAW": draw, "1X2_AWAY": away,
            "OU_2.5_OVER": over25, "OU_2.5_UNDER": 1-over25,
            "BTTS_YES": btts, "BTTS_NO": 1-btts}

def remove_vig(decimal_odds: dict[str, float]) -> dict[str, float]:
    if not decimal_odds or any(o <= 1 for o in decimal_odds.values()):
        raise ValueError("Decimal odds must all be greater than 1")
    raw = {k: 1.0 / v for k, v in decimal_odds.items()}
    total = sum(raw.values())
    return {k: v / total for k, v in raw.items()}

def expected_value(probability: float, decimal_odds: float) -> float:
    if not 0 <= probability <= 1 or decimal_odds <= 1:
        raise ValueError("Invalid probability or decimal odds")
    return probability * decimal_odds - 1
