from sportmonks_sync import normalize


def fixture(country_name):
    return {
        "id": 123,
        "season_id": 456,
        "league": {
            "name": "Test League",
            "country": {"name": country_name} if country_name is not None else {},
        },
        "participants": [
            {"id": 10, "name": "Home FC", "meta": {"location": "home"}},
            {"id": 20, "name": "Away FC", "meta": {"location": "away"}},
        ],
        "starting_at": "2026-12-20T15:00:00Z",
        "state": {"short_name": "NS"},
    }


def test_uganda_domestic_competition_is_excluded():
    assert normalize(fixture("Uganda")) is None


def test_non_uganda_fixture_retains_team_and_season_ids():
    row = normalize(fixture("Germany"))
    assert row is not None
    assert row["competition_country"] == "Germany"
    assert row["home_team"] == "Home FC"
    assert row["home_team_id"] == "10"
    assert row["away_team_id"] == "20"
    assert row["season_id"] == "456"


def test_missing_competition_country_fails_closed():
    assert normalize(fixture(None)) is None


def test_missing_season_or_participant_id_fails_closed():
    item = fixture("Germany")
    item.pop("season_id")
    try:
        normalize(item)
    except ValueError:
        pass
    else:
        raise AssertionError("Missing season ID must be rejected")
