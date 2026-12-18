import pytest

from odds_snapshot import prepare_snapshot


def event(event_id="evt-1"):
    return {
        "id": event_id,
        "home_team": "Home FC",
        "away_team": "Away FC",
        "commence_time": "2026-12-20T15:00:00Z",
        "bookmakers": [],
    }


def test_snapshot_keeps_valid_events_and_records_import_metadata():
    result = prepare_snapshot(
        {"data": [event(), event(), {"id": "bad"}], "meta": {"total": 2}},
        processed_at="2026-12-18T00:00:00+00:00",
    )
    assert result["meta"]["imported_event_count"] == 1
    assert result["meta"]["total"] == 2
    assert result["meta"]["processed_at"] == "2026-12-18T00:00:00+00:00"
    assert result["data"] == [event()]


@pytest.mark.parametrize("payload", [None, [], {}, {"data": "not-an-array"}, {"data": [], "meta": []}])
def test_invalid_or_empty_payload_is_rejected(payload):
    with pytest.raises(ValueError):
        prepare_snapshot(payload)


def test_timestamp_must_explicitly_be_utc():
    with pytest.raises(ValueError):
        prepare_snapshot({"data": [event()]}, processed_at="2026-12-18T03:00:00")
