from sportmonks_sync import normalize


def fixture(country_name):
    return {
        "id": 123,
        "league": {
            "name": "Test League",
            "country": {"name": country_name} if country_name is not None else {},
        },
        "participants": [
            {"name": "Home FC", "meta": {"location": "home"}},
            {"name": "Away FC", "meta": {"location": "away"}},
        ],
        "starting_at": "2026-12-20T15:00:00Z",
        "state": {"short_name": "NS"},
    }


def test_uganda_domestic_competition_is_excluded():
    assert normalize(fixture("Uganda")) is None


def test_non_uganda_competition_is_kept_with_country():
    row = normalize(fixture("Germany"))
    assert row is not None
    assert row["competition_country"] == "Germany"
    assert row["home_team"] == "Home FC"


def test_missing_competition_country_fails_closed():
    assert normalize(fixture(None)) is None
