"""Conservative stake sizing and optional veto-only risk gate."""
import json

def kelly_stake(probability: float, decimal_odds: float, bankroll: float,
                fraction: float = 0.25, cap_fraction: float = 0.02,
                multiplier: float = 1.0) -> float:
    if not 0 <= probability <= 1 or decimal_odds <= 1 or bankroll < 0:
        raise ValueError("Invalid Kelly inputs")
    b = decimal_odds - 1
    raw = (probability * decimal_odds - 1) / b
    stake_fraction = max(0.0, raw) * fraction
    stake_fraction = min(stake_fraction, cap_fraction)
    return bankroll * stake_fraction * max(0.0, min(1.0, multiplier))

def validate_gatekeeper_json(payload: str) -> dict:
    try: result = json.loads(payload)
    except json.JSONDecodeError as exc: raise ValueError("Risk gatekeeper must return valid JSON") from exc
    if set(result) != {"approve", "flags", "max_stake_multiplier"}:
        raise ValueError("Risk gatekeeper JSON has an invalid schema")
    if not isinstance(result["approve"], bool) or not isinstance(result["flags"], list):
        raise ValueError("Invalid risk gatekeeper field types")
    mult = result["max_stake_multiplier"]
    if not isinstance(mult, (int, float)) or not 0 <= mult <= 1:
        raise ValueError("Gatekeeper multiplier must be between 0 and 1")
    return result

def apply_gatekeeper(stake: float, payload: str | None) -> tuple[float, list[str]]:
    if payload is None: return stake, []
    gate = validate_gatekeeper_json(payload)
    if not gate["approve"]: return 0.0, list(gate["flags"])
    return stake * gate["max_stake_multiplier"], list(gate["flags"])

def daily_stop_triggered(realized_pnl: float, bankroll: float, stop_fraction: float = 0.05) -> bool:
    return realized_pnl <= -(bankroll * stop_fraction)
