"""Sync verified SportMonks V3 fixtures into the JAMINBI dashboard CSV."""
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
FIELDS = ["fixture_id", "competition", "date", "kickoff_eat", "home_team", "away_team", "status", "source"]


def participant_names(fixture: dict) -> tuple[str, str]:
    participants = fixture.get("participants") or []
    names = {"home": "", "away": ""}
    for participant in participants:
        meta = participant.get("meta") or {}
        side = str(meta.get("location") or participant.get("location") or "").lower()
        name = participant.get("name")
        if side in names and name:
            names[side] = str(name).strip()
    return names["home"], names["away"]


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


def normalize(fixture: dict) -> dict:
    home, away = participant_names(fixture)
    if not fixture.get("id") or not home or not away:
        raise ValueError(f"Fixture {fixture.get('id', 'unknown')} lacks an ID or both named participants")
    league = fixture.get("league") or {}
    state = fixture.get("state") or {}
    date_utc, kickoff_eat = kickoff_values(fixture)
    status = state.get("short_name") or state.get("name") or "Unknown"
    return {
        "fixture_id": str(fixture["id"]),
        "competition": str(league.get("name") or "Competition not supplied"),
        "date": date_utc,
        "kickoff_eat": kickoff_eat,
        "home_team": home,
        "away_team": away,
        "status": str(status),
        "source": "SportMonks V3",
    }


def fetch_fixtures(token: str, start: str, end: str) -> list[dict]:
    url = f"{API_ROOT}/fixtures/between/{start}/{end}"
    params = {
        "api_token": token,
        "include": "participants;league;state",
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
    rows = [normalize(item) for item in raw]
    # Deduplicate by provider fixture ID and sort chronologically.
    unique = {row["fixture_id"]: row for row in rows}
    rows = sorted(unique.values(), key=lambda row: row["date"])
    write_csv(rows)
    print(f"Saved {len(rows)} verified SportMonks fixtures to {OUTPUT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
