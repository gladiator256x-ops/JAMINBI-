"""Strict API adapter. Configure an actual provider endpoint; no synthetic data is generated."""
from dataclasses import dataclass
from typing import Any
import requests

@dataclass
class SportsAPI:
    base_url: str
    api_key: str
    timeout: int = 20

    def _get(self, path: str, params: dict | None = None) -> Any:
        if not self.base_url or not self.api_key:
            raise RuntimeError("Set SPORTS_API_BASE_URL and SPORTS_API_KEY before fetching live data")
        url = f"{self.base_url}/{path.lstrip('/')}"
        response = requests.get(url, params=params or {}, headers={"Authorization": f"Bearer {self.api_key}", "X-Api-Key": self.api_key}, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def fixtures(self, **params):
        return self._get("fixtures", params)

    def team_stats(self, team_id: str, **params):
        return self._get(f"teams/{team_id}/statistics", params)

    def player_stats(self, player_id: str, **params):
        return self._get(f"players/{player_id}/statistics", params)

    def odds(self, fixture_id: str, **params):
        data = self._get(f"fixtures/{fixture_id}/odds", params)
        # Provider response must be normalized by the provider-specific adapter.
        return data

    @staticmethod
    def require_fields(record: dict, fields: tuple[str, ...], label: str):
        missing = [field for field in fields if record.get(field) is None]
        if missing:
            raise ValueError(f"{label} missing required fields: {', '.join(missing)}")
        return record
