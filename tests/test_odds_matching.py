from odds_matching import match_event_to_fixture


def fixture():
    return {
        "home_team": "Bayern München",
        "away_team": "Werder Bremen",
        "kickoff_eat": "2026-12-18T22:30:00+03:00",
    }


def event(**overrides):
    row = {
        "id": "odds-event-1",
        "home_team": "Bayern Munchen",
        "away_team": "Werder Bremen",
        "commence_time": "2026-12-18T19:30:00Z",
    }
    row.update(overrides)
    return row


def test_matches_exact_teams_and_timezone_equivalent_kickoff():
    candidate = event()
    assert match_event_to_fixture(fixture(), [candidate]) is candidate


def test_rejects_wrong_team_even_when_kickoff_matches():
    assert match_event_to_fixture(fixture(), [event(home_team="Bayern II")]) is None


def test_rejects_kickoff_outside_tolerance():
    assert match_event_to_fixture(
        fixture(), [event(commence_time="2026-12-18T22:00:00Z")]
    ) is None


def test_rejects_ambiguous_duplicate_matches():
    assert match_event_to_fixture(fixture(), [event(), event(id="duplicate")]) is None


def test_rejects_missing_or_timezone_naive_kickoff():
    bad_fixture = {**fixture(), "kickoff_eat": "2026-12-18T22:30:00"}
    assert match_event_to_fixture(bad_fixture, [event()]) is None
    assert match_event_to_fixture(fixture(), [event(commence_time="")]) is None
