"""Validate and install a manually supplied OddsRelay raw snapshot.

This module performs no network requests and cannot spend OddsRelay tokens.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_OUTPUT = Path("oddsrelay/international_soccer_odds.json")


def prepare_snapshot(payload: Any, *, processed_at: str | None = None) -> dict:
    """Validate a raw provider response and return the dashboard cache shape."""
    if not isinstance(payload, dict):
        raise ValueError("Snapshot must be a JSON object.")
    events = payload.get("data")
    if not isinstance(events, list):
        raise ValueError("Snapshot must contain a data array.")
    meta = payload.get("meta", {})
    if not isinstance(meta, dict):
        raise ValueError("Snapshot meta must be an object.")

    valid = []
    seen = set()
    for event in events:
        if not isinstance(event, dict):
            continue
        event_id = str(event.get("id") or "").strip()
        home = str(event.get("home_team") or "").strip()
        away = str(event.get("away_team") or "").strip()
        kickoff = str(event.get("commence_time") or "").strip()
        bookmakers = event.get("bookmakers")
        if not event_id or not home or not away or not kickoff or not isinstance(bookmakers, list):
            continue
        if event_id in seen:
            continue
        seen.add(event_id)
        valid.append(event)

    if not valid:
        raise ValueError("No valid events found; existing odds cache was not changed.")

    stamp = processed_at or datetime.now(timezone.utc).isoformat()
    if not isinstance(stamp, str) or not stamp.endswith(("+00:00", "Z")):
        raise ValueError("processed_at must be an explicit UTC timestamp.")

    clean_meta = dict(meta)
    clean_meta["imported_event_count"] = len(valid)
    clean_meta["processed_at"] = stamp
    result = {"meta": clean_meta, "data": valid}
    return result


def install_snapshot(input_path: str | Path, output_path: str | Path = DEFAULT_OUTPUT) -> dict:
    """Read, validate, and atomically install a provider JSON response."""
    source = Path(input_path)
    destination = Path(output_path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read valid JSON from {source}: {exc}") from exc

    snapshot = prepare_snapshot(payload)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    try:
        temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return snapshot


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Install a validated local OddsRelay snapshot (no API calls).")
    parser.add_argument("input", help="Path to a saved OddsRelay raw JSON response")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Destination dashboard cache path")
    args = parser.parse_args()
    installed = install_snapshot(args.input, args.output)
    print(f"Installed {installed['meta']['imported_event_count']} validated odds events at {args.output}")
    print("No network request was made and no OddsRelay tokens were spent.")
