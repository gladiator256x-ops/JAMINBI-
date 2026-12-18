"""Conservative validation and filtering for imported OddsRelay soccer feeds."""
from __future__ import annotations

import math
import re
from typing import Any

SIMULATED_TERMS = {"srl", "simulated", "simulation", "virtual"}
UGANDA_NAMES = {"uganda", "ugandan"}
COUNTRY_CODE_FIELDS = {"country_code", "country_iso", "code", "iso2", "iso3"}


def _tokens(value: Any) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(value or "").casefold()))


def _country_values(event: dict) -> list[tuple[str, Any]]:
    """Read only competition/event country metadata, never bookmaker metadata."""
    values: list[tuple[str, Any]] = []
    for key in ("country", "country_name", "competition_country", "competition_country_name",
                "league_country", "league_country_name"):
        if key in event:
            values.append((key, event[key]))

    for parent_key in ("competition", "league", "sport"):
        parent = event.get(parent_key)
        if isinstance(parent, dict):
            for key in ("country", "country_name", "name"):
                if key in parent and key != "name":
                    values.append((f"{parent_key}.{key}", parent[key]))
            country = parent.get("country")
            if isinstance(country, dict):
                for key in ("name", "code", "iso2", "iso3"):
                    if key in country:
                        values.append((f"{parent_key}.country.{key}", country[key]))

    for key in ("country_code", "country_iso", "iso2", "iso3"):
        if key in event:
            values.append((key, event[key]))
    return values


def is_uganda_domestic(event: dict) -> bool:
    """Identify Uganda competitions from explicit country fields or competition labels."""
    for field, value in _country_values(event):
        if isinstance(value, dict):
            value = value.get("name") or value.get("code") or value.get("iso2") or value.get("iso3")
        normalized = str(value or "").strip().casefold()
        if normalized in UGANDA_NAMES or (field.rsplit(".", 1)[-1] in COUNTRY_CODE_FIELDS and normalized in {"ug", "uga"}):
            return True

    # OddsRelay v2 events may omit country objects; inspect competition identifiers
    # and titles as a fallback. Do not inspect bookmaker keys, titles, or regions.
    labels = ("sport_key", "sport_title", "competition_key", "competition_name",
              "league_key", "league_name", "competition")
    for key in labels:
        value = event.get(key)
        if isinstance(value, dict):
            value = value.get("name") or value.get("key")
        if _tokens(value) & UGANDA_NAMES:
            return True
    return False


def is_simulated(event: dict) -> bool:
    labels = " ".join(str(event.get(key, "")) for key in
                      ("sport_key", "sport_title", "competition_key", "competition_name")).casefold()
    return bool(_tokens(labels) & SIMULATED_TERMS)


def filter_eligible_events(events: list[dict]) -> tuple[list[dict], dict[str, int]]:
    kept: list[dict] = []
    removed = {"simulated": 0, "uganda_domestic": 0}
    for event in events:
        if is_simulated(event):
            removed["simulated"] += 1
        elif is_uganda_domestic(event):
            removed["uganda_domestic"] += 1
        else:
            kept.append(event)
    return kept, removed


def validate_complete_feed(payload: dict, ceiling: int = 422) -> None:
    """Reject partial, unaccounted, over-budget, or internally inconsistent fetch artifacts."""
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("Odds artifact has an unexpected structure.")
    meta = payload.get("meta")
    if not isinstance(meta, dict):
        raise ValueError("Odds artifact is missing completeness metadata.")

    total = meta.get("total")
    pages = meta.get("pages_fetched")
    count = meta.get("imported_event_count")
    if isinstance(total, bool) or not isinstance(total, int) or total < 1:
        raise ValueError("Artifact is missing a valid provider total.")
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 1:
        raise ValueError("Artifact is missing a valid fetched-page count.")
    if meta.get("next_cursor") not in (None, ""):
        raise ValueError("Artifact still has a pagination cursor; refusing partial import.")
    if isinstance(count, bool) or not isinstance(count, int) or count != len(payload["data"]):
        raise ValueError("Artifact event count does not match its data array.")
    if len(payload["data"]) != total:
        raise ValueError(f"Artifact is incomplete: {len(payload['data'])} events versus provider total {total}.")

    ids = [event.get("id") for event in payload["data"] if isinstance(event, dict)]
    if len(ids) != len(payload["data"]) or any(not event_id for event_id in ids):
        raise ValueError("Artifact contains an event without a valid ID.")
    if len({str(event_id) for event_id in ids}) != len(ids):
        raise ValueError("Artifact contains duplicate event IDs.")

    if meta.get("token_cost_ceiling") != ceiling:
        raise ValueError("Artifact does not record the authorized token-cost ceiling.")
    try:
        observed_cost = float(meta.get("observed_token_cost_total"))
    except (TypeError, ValueError):
        raise ValueError("Artifact is missing valid cumulative token-cost accounting.")
    if not math.isfinite(observed_cost) or observed_cost < 0 or observed_cost > ceiling:
        raise ValueError("Artifact cumulative token cost is invalid or exceeds the authorized ceiling.")
