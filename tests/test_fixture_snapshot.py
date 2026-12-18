"""Integrity checks for the committed SportMonks fixture snapshot."""
import csv
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_FILE = ROOT / "data" / "fixtures.csv"
REQUIRED = {
    "fixture_id",
    "competition",
    "competition_country",
    "date",
    "kickoff_eat",
    "home_team",
    "away_team",
    "status",
    "source",
}


def load_rows():
    with FIXTURE_FILE.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames is not None
        assert REQUIRED.issubset(reader.fieldnames)
        return list(reader)


def test_fixture_snapshot_is_nonempty_and_has_unique_ids():
    rows = load_rows()
    assert rows, "Fixture sync must not replace the snapshot with an empty file."
    ids = [row["fixture_id"].strip() for row in rows]
    assert all(ids)
    assert len(ids) == len(set(ids)), "Duplicate fixture IDs found."


def test_fixture_identity_and_source_fields_are_present():
    for row in load_rows():
        assert row["home_team"].strip()
        assert row["away_team"].strip()
        assert row["home_team"].strip() != row["away_team"].strip()
        assert row["competition"].strip()
        assert row["competition_country"].strip()
        assert row["source"].strip()


def test_fixture_timestamps_are_timezone_aware_and_consistent():
    for row in load_rows():
        source_time = datetime.fromisoformat(row["date"].replace("Z", "+00:00"))
        eat_time = datetime.fromisoformat(row["kickoff_eat"].replace("Z", "+00:00"))
        assert source_time.tzinfo is not None
        assert eat_time.tzinfo is not None
        assert source_time.utcoffset() is not None
        assert eat_time.utcoffset() is not None
        assert source_time.timestamp() == eat_time.timestamp()


def test_uganda_domestic_fixtures_are_excluded():
    for row in load_rows():
        assert row["competition_country"].strip().casefold() != "uganda"
