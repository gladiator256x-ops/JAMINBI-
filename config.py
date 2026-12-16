"""Environment-backed configuration for BEN'S AI. Real-money execution is intentionally absent."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Config:
    sport: str = os.getenv("SPORT", "football")
    markets: tuple = tuple(x.strip() for x in os.getenv("MARKETS", "1X2,OU_2.5,BTTS").split(",") if x.strip())
    api_base_url: str = os.getenv("SPORTS_API_BASE_URL", "").rstrip("/")
    api_key: str = os.getenv("SPORTS_API_KEY", "")
    min_ev: float = float(os.getenv("MIN_EV", "0.04"))
    max_bets: int = int(os.getenv("MAX_BETS", "3"))
    bankroll: float = float(os.getenv("BANKROLL", "1000"))
    kelly_fraction: float = float(os.getenv("KELLY_FRACTION", "0.25"))
    max_bet_fraction: float = float(os.getenv("MAX_BET_FRACTION", "0.02"))
    daily_stop_loss_fraction: float = float(os.getenv("DAILY_STOP_LOSS_FRACTION", "0.05"))
    paper_mode: bool = os.getenv("PAPER_MODE", "true").lower() == "true"
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "20"))

    def validate(self):
        if not 0 <= self.min_ev < 1: raise ValueError("MIN_EV must be in [0, 1)")
        if self.max_bets < 1 or self.bankroll <= 0: raise ValueError("MAX_BETS and BANKROLL must be positive")
        if not 0 < self.kelly_fraction <= 1: raise ValueError("KELLY_FRACTION must be in (0, 1]")
        if not 0 < self.max_bet_fraction <= 0.02: raise ValueError("MAX_BET_FRACTION cannot exceed 2%")
        if not 0 < self.daily_stop_loss_fraction < 1: raise ValueError("Invalid daily stop loss")
        return self
