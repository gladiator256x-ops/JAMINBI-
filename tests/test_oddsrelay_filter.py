from oddsrelay_filter import filter_eligible_events, is_uganda_domestic


def event(**overrides):
    value = {
        "id": "event-1",
        "sport_key": "soccer_costa_rica_primera",
        "sport_title": "Costa Rica Primera",
        "competition_key": "soccer_costa_rica_primera",
        "home_team": "Home FC",
        "away_team": "Away FC",
        "bookmakers": [{"key": "bangbet_ug", "title": "Bangbet UG", "region": "ug"}],
    }
    value.update(overrides)
    return value


def test_uganda_domestic_competition_is_excluded_by_competition_metadata():
    assert is_uganda_domestic(event(competition={"country": {"name": "Uganda"}}))


def test_uganda_country_code_is_excluded():
    assert is_uganda_domestic(event(country_code="UGA"))


def test_uganda_domestic_competition_is_excluded_by_competition_identifier():
    assert is_uganda_domestic(event(competition_key="soccer_uganda_premier_league"))


def test_uganda_bookmaker_does_not_cause_international_event_to_be_excluded():
    kept, removed = filter_eligible_events([event()])
    assert len(kept) == 1
    assert kept[0]["bookmakers"][0]["key"] == "bangbet_ug"
    assert removed == {"simulated": 0, "uganda_domestic": 0}


def test_uganda_domestic_is_excluded_even_when_uganda_bookmakers_are_present():
    local = event(sport_title="Uganda Premier League")
    kept, removed = filter_eligible_events([local])
    assert kept == []
    assert removed["uganda_domestic"] == 1


def test_simulated_events_are_excluded():
    kept, removed = filter_eligible_events([event(sport_title="Virtual Soccer League")])
    assert kept == []
    assert removed["simulated"] == 1


def test_unknown_country_is_not_inferred_from_bookmaker_region():
    assert not is_uganda_domestic(event())


def test_nested_league_country_iso_code_excludes_uganda_domestic_event():
    assert is_uganda_domestic(event(league={"country": {"iso2": "UG"}}))


def test_top_level_country_name_excludes_uganda_domestic_event():
    assert is_uganda_domestic(event(country_name="Uganda"))


def test_all_bookmaker_quotes_are_preserved_for_international_event():
    quotes = [
        {"key": "bangbet_ug", "title": "BangBet Uganda", "region": "ug", "markets": [{"key": "h2h"}]},
        {"key": "betika_ug", "title": "Betika Uganda", "region": "ug", "markets": [{"key": "h2h"}]},
        {"key": "global_book", "title": "Global Book", "region": "eu", "markets": [{"key": "h2h"}]},
    ]
    original = event(bookmakers=quotes)
    kept, removed = filter_eligible_events([original])
    assert len(kept) == 1
    assert kept[0]["bookmakers"] == quotes
    assert removed == {"simulated": 0, "uganda_domestic": 0}
