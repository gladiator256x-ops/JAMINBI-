"""Strict fixture-to-OddsRelay event matching.

Only exact normalized team names and a close, timezone-aware kickoff match are
accepted. No fuzzy aliases or fixture-ID assumptions are used.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone


def _team_key(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def match_event_to_fixture(fixture: dict, events: list[dict], tolerance_minutes: int = 90) -> dict | None:
    """Return one uniquely matched odds event, otherwise None (fail closed).

    Fixture kickoff must be a timezone-aware kickoff_eat value. OddsRelay event
    kickoff must be a timezone-aware commence_time. Both team names must match
    exactly after Unicode/accent/punctuation normalization.
    """
    if tolerance_minutes < 0:
        raise ValueError("tolerance_minutes must be non-negative")

    home = _team_key(fixture.get("home_team", ""))
    away = _team_key(fixture.get("away_team", ""))
    kickoff = _parse_time(fixture.get("kickoff_eat"))
    if not home or not away or not kickoff:
        return None

    matches = []
    for event in events:
        event_home = _team_key(event.get("home_team", ""))
        event_away = _team_key(event.get("away_team", ""))
        event_time = _parse_time(event.get("commence_time"))
        if not event_time or event_home != home or event_away != away:
            continue
        delta_minutes = abs((event_time - kickoff).total_seconds()) / 60
        if delta_minutes <= tolerance_minutes:
            matches.append(event)

    return matches[0] if len(matches) == 1 else None
