"""Sync verified SportMonks V3 fixtures; retain IDs for team-statistics enrichment."""
from __future__ import annotations

import csv
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

API_ROOT = "https://api.sportmonks.com/v3/football"
EAT = ZoneInfo("Africa/Kampala")
OUTPUT = Path("data/fixtures.csv")
FIELDS = [
    "fixture_id", "season_id", "competition", "competition_country",
    "date", "kickoff_eat", "home_team_id", "home_team", "away_team_id",
    "away_team", "status", "source",
]
EXCLUDED_COMPETITION_COUNTRIES = {"uganda"}


def participant_details(fixture: dict) -> tuple[str, str, str, str]:
    participants = fixture.get("participants") or []
    found = {"home": ("", ""), "away": ("", "")}
    for participant in participants:
        meta = participant.get("meta") or {}
        side = str(meta.get("location") or participant.get("location") or "").lower()
        name = str(participant.get("name") or "").strip()
        team_id = str(participant.get("id") or "").strip()
        if side in found and name and team_id:
            found[side] = (team_id, name)
    return found["home"][0], found["home"][1], found["away"][0], found["away"][1]


def kickoff_values(fixture: dict) -> tuple[str, str]:
    stamp = fixture.get("starting_at_timestamp")
    if stamp is not None:
        instant = datetime.fromtimestamp(int(stamp), tz=timezone.utc)
    else:
        raw = fixture.get("starting_at")
        if not raw:
            raise ValueError("Fixture has no verified starting_at timestamp")
        instant = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if instant.tzinfo is None:
            raise ValueError("Fixture starting_at has no timezone and no UTC timestamp")
        instant = instant.astimezone(timezone.utc)
    return instant.isoformat(), instant.astimezone(EAT).isoformat()


def normalize(fixture: dict) -> dict | None:
    league = fixture.get("league") or {}
    country = league.get("country") or {}
    country_name = str(country.get("name") or league.get("country_name") or "").strip()
    if not country_name or country_name.casefold() in EXCLUDED_COMPETITION_COUNTRIES:
        return None

    home_id, home, away_id, away = participant_details(fixture)
    if not fixture.get("id") or not all((home_id, home, away_id, away)):
        raise ValueError(f"Fixture {fixture.get('id', 'unknown')} lacks an ID or verified participant IDs")
    season_id = fixture.get("season_id")
    if not season_id:
        raise ValueError(f"Fixture {fixture.get('id')} lacks a season ID required for statistics linkage")
    state = fixture.get("state") or {}
    date_utc, kickoff_eat = kickoff_values(fixture)
    return {
        "fixture_id": str(fixture["id"]),
        "season_id": str(season_id),
        "competition": str(league.get("name") or "Competition not supplied"),
        "competition_country": country_name,
        "date": date_utc,
        "kickoff_eat": kickoff_eat,
        "home_team_id": home_id,
        "home_team": home,
        "away_team_id": away_id,
        "away_team": away,
        "status": str(state.get("short_name") or state.get("name") or "Unknown"),
        "source": "SportMonks V3",
    }


def fetch_fixtures(token: str, start: str, end: str) -> list[dict]:
    url = f"{API_ROOT}/fixtures/between/{start}/{end}"
    params = {
        "api_token": token,
        "include": "participants;league.country;state",
        "per_page": 50,
        "page": 1,
    }
    session = requests.Session()
    all_rows: list[dict] = []
    while True:
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            raise RuntimeError("SportMonks returned an API error; fixture file was not changed")
        page_rows = payload.get("data")
        if not isinstance(page_rows, list):
            raise RuntimeError("SportMonks response did not contain a fixture data list")
        all_rows.extend(page_rows)
        pagination = payload.get("pagination") or {}
        if not pagination.get("has_more"):
            break
        params["page"] += 1
        if params["page"] > 20:
            raise RuntimeError("Pagination safety limit reached; fixture file was not changed")
    return all_rows


def write_csv(rows: list[dict]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", newline="", encoding="utf-8", dir=OUTPUT.parent, delete=False) as tmp:
        writer = csv.DictWriter(tmp, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
        temp_name = tmp.name
    os.replace(temp_name, OUTPUT)


def main() -> int:
    token = os.getenv("SPORTMONKS_API_KEY", "").strip()
    if not token:
        print("Missing SPORTMONKS_API_KEY GitHub Actions secret.", file=sys.stderr)
        return 2
    now = datetime.now(EAT).date()
    start = (now - timedelta(days=2)).isoformat()
    end = (now + timedelta(days=14)).isoformat()
    raw = fetch_fixtures(token, start, end)
    if not raw:
        raise RuntimeError("SportMonks returned zero fixtures; existing CSV preserved.")
    normalized = [normalize(item) for item in raw]
    rows = [row for row in normalized if row is not None]
    excluded = len(normalized) - len(rows)
    if not rows:
        raise RuntimeError("No eligible non-Uganda fixtures remained; existing CSV preserved.")
    unique = {row["fixture_id"]: row for row in rows}
    rows = sorted(unique.values(), key=lambda row: row["date"])
    write_csv(rows)
    print(f"Saved {len(rows)} verified non-Uganda fixtures to {OUTPUT}.")
    print(f"Excluded {excluded} fixtures from Uganda domestic competitions.")
    print("Team and season IDs retained for subsequent statistics enrichment.")
    print("Bookmaker region configuration is unchanged; Uganda bookmakers remain permitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
